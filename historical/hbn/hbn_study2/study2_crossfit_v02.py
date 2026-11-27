#!/usr/bin/env python3
"""Study 2 exploratory subject-separated nested EEG reliability analysis.
READ-ONLY Study 1 artifacts. Never claim R11 external validation.
"""
from pathlib import Path
import json, hashlib, datetime, warnings
import numpy as np
from sklearn.linear_model import LogisticRegression
import mne
from scipy.stats import spearmanr
ROOT=Path("."); R=ROOT/"hbn_r10_stream"; OUT=ROOT/"hbn_study2"; OUT.mkdir(exist_ok=True)
F=R/"FROZEN_BEFORE_RELEASE11.json"
SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
assert hashlib.sha256(F.read_bytes()).hexdigest()==SHA
f=json.loads(F.read_text())
assert f["n_feature_records"]==474 and f["reference_protocol_id"]=="HBN-MCWS-R10R11-v1-2026-11-12"
files=sorted((R/"participants").glob("sub-*.json"))
assert len(files)==474
ids=[];eo=[];ec=[]
for path in files:
    d=json.loads(path.read_text())
    assert d["subject"]==path.stem and d["source_dataset"]=="on005515 v1.0.0"
    ids.append(path.stem)
    eo.append([np.nan if z is None else float(z) for z in d["feature"]["open"]])
    ec.append([np.nan if z is None else float(z) for z in d["feature"]["closed"]])
eo=np.asarray(eo,float);ec=np.asarray(ec,float)
assert eo.shape==ec.shape==(474,64)
pairs=np.asarray(f["atlas"]["pair_indices"],int)
assert pairs.shape==(64,2) and len(set(pairs.ravel().tolist()))==128
montage=mne.channels.make_standard_montage("GSN-HydroCel-129").get_positions()["ch_pos"]
coords=np.array([montage["E"+str(i)] for i in range(1,129)])
coords/=np.linalg.norm(coords,axis=1,keepdims=True)
mid=coords[pairs].mean(axis=1)
mid/=np.linalg.norm(mid,axis=1,keepdims=True)
def shash(s,salt):
    return int.from_bytes(hashlib.sha256((salt+"|"+s).encode()).digest()[:8],"big")
outer=np.array([shash(s,"S2-OUTER-261112")%3 for s in ids])
def masks(seed,repeats=7):
    rng=np.random.default_rng(seed)
    yield "none",0.0,np.array([],int)
    for rate in (.15,.30,.45):
        k=round(128*rate)
        for mode in ("random","spatial_cap"):
            for j in range(repeats):
                if mode=="random": erased=rng.choice(128,k,replace=False)
                else:
                    center=rng.integers(128)
                    erased=np.argsort(-coords@coords[center])[:k]
                yield mode,rate,np.asarray(erased,int)
def load_rows(indices,zopen,zclosed,sel,q,seed,repeats):
    frames=[];n=len(indices)
    for mech,rate,erased in masks(seed,repeats):
        survive=~np.isin(pairs[sel,0],erased)&~np.isin(pairs[sel,1],erased)
        for state,z in (("EO",zopen),("EC",zclosed)):
            v=z[indices][:,sel]
            base=np.isfinite(v)
            basecount=base.sum(1)
            refok=basecount>=4
            full=np.max(np.where(base,v,-np.inf),axis=1)>q
            a=base&survive[None,:]
            count=a.sum(1)
            score=np.max(np.where(a,v,-np.inf),axis=1)
            good=count>=4
            pred=good&(score>q)
            erased_pair_count=np.sum(~survive)
            lost=~a
            lost_mid=np.einsum("ij,jk->ik",lost.astype(float),mid[sel])
            concentration=np.linalg.norm(lost_mid,axis=1)/np.maximum(lost.sum(1),1)
            df={
            "subject_idx":indices.copy(),"state":np.full(n,state),
            "rate":np.full(n,rate),"mechanism":np.full(n,mech),
            "reference_ok":refok,"reference_alert":full,
            "available":good,"alarm":pred,"mismatch":np.asarray(pred!=full)&refok&good,
            "n_present":count,
            "frac_lost":(12-count)/12.0,
            "lost_erased_pairs":np.full(n,erased_pair_count),
            "margin":np.clip(q-score,-5,8),
            "spatial_concentration":concentration
            }
            import pandas as pd
            frames.append(pd.DataFrame(df))
    return pd.concat(frames,ignore_index=True)
def xcols(df):
    a=df["frac_lost"].to_numpy(float)
    b=np.clip(df["margin"].to_numpy(float),-5,5)
    c=df["spatial_concentration"].to_numpy(float)
    return np.column_stack((a,b,a*b,c,a*a))
def add_risk(df,model):
    df=df.copy()
    df["miss_risk"]=0.0
    neg=np.asarray(df["available"]&~df["alarm"]&df["reference_ok"])
    if neg.any():
        df.loc[neg,"miss_risk"]=model.predict_proba(xcols(df.loc[neg]))[:,1]
    return df
def action(df,tau):
    # Positive alerts are exact-invariant on restoration of the deleted electrodes.
    # An eligible no-loss negative is likewise invariant to deletion.
    good=np.asarray(df["available"]&df["reference_ok"])
    pos=np.asarray(df["alarm"])
    noloss=np.asarray(df["lost_erased_pairs"]==0)
    cert=good&(pos|noloss)
    extra=good&(~pos)&(~noloss)&(df["miss_risk"].to_numpy()<=tau)
    report=cert|extra
    qualify=good&(~report)&(df["miss_risk"].to_numpy()<=.80)
    return np.where(report,"REPORT",np.where(qualify,"QUALIFY","ABSTAIN"))
def metrics(df, act):
    valid=np.asarray(df["reference_ok"])
    m=df.loc[valid].copy()
    a=act[valid]
    n=len(a)
    if not n:return {}
    rep=a=="REPORT";qua=a=="QUALIFY";ab=a=="ABSTAIN"
    base=np.asarray(m["available"])
    err=np.asarray(m["mismatch"])
    eo=np.asarray(m["state"]=="EO");ec=~eo
    alarm=np.asarray(m["alarm"])
    return {"n_rows":n,"n_unique_subjects":int(m["subject_idx"].nunique()),
        "report_coverage":float(rep.mean()),"qualify_coverage":float(qua.mean()),
        "abstain_rate":float(ab.mean()),"eligible_baseline_coverage":float(base.mean()),
        "selective_reference_discordance":float(err[rep].mean()) if rep.any() else None,
        "baseline_reference_discordance":float(err[base].mean()) if base.any() else None,
        "qualified_reference_discordance":float(err[qua].mean()) if qua.any() else None,
        "report_reference_discordance_numerator":int((rep&err).sum()),
        "report_n":int(rep.sum()),
        "EO_false_alert_unconditional":float(alarm[eo].mean()) if eo.any() else None,
        "EC_detection_unconditional":float(alarm[ec].mean()) if ec.any() else None,
        "EO_alert_report_fraction":float((alarm&rep&eo).sum()/max(eo.sum(),1)),
        "EC_alert_report_fraction":float((alarm&rep&ec).sum()/max(ec.sum(),1))}
def cal_profile(df,tau):
    a=action(df,tau);m=metrics(df,a)
    return m["selective_reference_discordance"],m["report_coverage"]
run=[]
test_cache=[]
for fold in range(3):
    test=np.flatnonzero(outer==fold)
    dev=np.flatnonzero(outer!=fold)
    cal=np.array([i for i in dev if shash(ids[i], "S2-INNER-"+str(fold))%100<40],int)
    train=np.array([i for i in dev if i not in set(cal)],int)
    assert min(len(test),len(cal),len(train))>=80,(fold,len(test),len(cal),len(train))
    mu=np.nanmean(eo[train],axis=0);sd=np.nanstd(eo[train],axis=0,ddof=1)
    bad=(~np.isfinite(mu))|(~np.isfinite(sd))|(sd<.01)
    sd[bad]=np.nan;mu[bad]=np.nan
    zo=(eo-mu)/sd;zc=(ec-mu)/sd
    # Per-fold channel choice fitted on inner train ONLY.
    diff=zc[train]-zo[train]
    salience=np.nanmean(diff,axis=0)
    completeness=np.mean(np.isfinite(zc[train])&np.isfinite(zo[train]),axis=0)
    utility=np.where((completeness>=.65)&np.isfinite(salience),
                     salience+0.25*completeness,-np.inf)
    sel=np.argsort(-utility,kind="stable")[:12]
    assert np.isfinite(utility[sel]).all()
    train_scores=np.max(np.where(np.isfinite(zo[train][:,sel]),zo[train][:,sel],-np.inf),axis=1)
    q=float(np.quantile(train_scores[np.isfinite(train_scores)],.975,method="higher"))
    tr=load_rows(train,zo,zc,sel,q,261201+fold*100,4)
    mask=(tr["reference_ok"]&tr["available"]&(~tr["alarm"]))
    xs=xcols(tr.loc[mask]);ys=tr.loc[mask,"mismatch"].astype(int).to_numpy()
    assert len(np.unique(ys))==2,("degenerate train labels",int(ys.sum()))
    clf=LogisticRegression(C=1.0,max_iter=300,solver="lbfgs")
    clf.fit(xs,ys)
    caldf=add_risk(load_rows(cal,zo,zc,sel,q,261202+fold*100,7),clf)
    # Threshold selection only on inner calibration; grid fixed in advance.
    candidates=[-1.0,0.01,0.025,0.05,0.075,0.10,0.15,0.20,0.30]
    selection=[]
    for tau in candidates:
        risk,coverage=cal_profile(caldf,tau)
        group_risks={}
        ca=action(caldf,tau)
        for (gr,gm),gp in caldf.groupby(["rate","mechanism"]):
            if gr==0:continue
            mr=metrics(gp,ca[gp.index.to_numpy()])
            group_risks[str(gr)+":"+gm]=mr["selective_reference_discordance"]
        group_max=max(x for x in group_risks.values() if x is not None)
        selection.append({"tau":tau,"cal_risk":risk,"cal_report_coverage":coverage,
                          "group_max_risk":group_max,"group_risks":group_risks})
    feasible=[v for v in selection if v["cal_risk"] is not None and v["cal_risk"]<=.04 and v["group_max_risk"]<=.04]
    chosen=max(feasible,key=lambda x:(x["cal_report_coverage"],-x["tau"])) if feasible else selection[0]
    tau=chosen["tau"]
    testdf=add_risk(load_rows(test,zo,zc,sel,q,261203+fold*100,7),clf)
    acts=action(testdf,tau);testdf["action"]=acts
    for (rate,mech),part in testdf.groupby(["rate","mechanism"],sort=True):
        result=metrics(part,part["action"].to_numpy())
        run.append({"fold":fold,"rate":float(rate),"mechanism":mech,**result})
    no_gap=np.asarray(testdf["available"]&(testdf["alarm"]|
       (testdf["lost_erased_pairs"]==0)))
    assert not (testdf.loc[no_gap&testdf["reference_ok"],"mismatch"]).any(),"Exact invariant violated"
    test_cache.append(testdf)
    print("FOLD",fold,"split",len(train),len(cal),len(test),"threshold",round(q,3),
          "tau",tau,"calibration-risk",round(chosen["cal_risk"],4),
          "model AUC proxy omitted","selected",sel.tolist(),flush=True)
    (OUT/("v02_fold_%d_calibration.json"%fold)).write_text(json.dumps({
       "fold":fold,"train_n":len(train),"cal_n":len(cal),"test_n":len(test),
       "selected_pairs":sel.tolist(),"EO_quantile_threshold":q,
       "risk_model_coefficients":clf.coef_[0].tolist(),
       "risk_model_intercept":clf.intercept_[0],
       "tau_candidates":selection,"chosen_tau":tau},indent=2))
import pandas as pd
alltest=pd.concat(test_cache,ignore_index=True)
summary=[]
for (rate,mech),part in alltest.groupby(["rate","mechanism"],sort=True):
    summary.append({"rate":float(rate),"mechanism":mech,**metrics(part,part["action"].to_numpy())})
# Subject-level bootstrap at 30% erasure, across BOTH mechanisms. Group by subject.
key=alltest[(alltest["rate"]==.3)&alltest["reference_ok"]].copy()
key["report_err"]=((key["action"]=="REPORT")&key["mismatch"]).astype(float)
key["report_weight"]=(key["action"]=="REPORT").astype(float)
key["baseline_err"]=(key["available"]&key["mismatch"]).astype(float)
key["baseline_weight"]=key["available"].astype(float)
sub=key.groupby("subject_idx")[["report_err","report_weight","baseline_err","baseline_weight"]].sum()
rng=np.random.default_rng(261299)
num=sub.to_numpy(float)
draw=rng.integers(0,len(num),size=(2000,len(num)))
v=num[draw].sum(axis=1)
rr=v[:,0]/np.maximum(v[:,1],1);br=v[:,2]/np.maximum(v[:,3],1)
ci=lambda a:[round(float(x),6) for x in np.quantile(a,[.025,.975])]
riskdiff=rr-br
primary={"rate":.3,"n_subjects":len(sub),"report_risk":float(num[:,0].sum()/num[:,1].sum()),
         "baseline_risk":float(num[:,2].sum()/num[:,3].sum()),
         "report_risk_subject_bootstrap95CI":ci(rr),
         "baseline_risk_subject_bootstrap95CI":ci(br),
         "risk_difference_report_minus_baseline_bootstrap95CI":ci(riskdiff),
         "risk_difference_report_minus_baseline":float(riskdiff.mean())}
result={"status":"COMPLETED_EXPLORATORY_SUBJECT_SEPARATED_OUTER_FOLDS_V02",
"timestamp_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"source_dataset":"on005515 v1.0.0 Release 10 ONLY",
"not_independent_external_validation":True,
"R11_used":False,"R10_frozen_SHA256":SHA,
"n_subjects":len(ids),"fold_n":[int((outer==j).sum()) for j in range(3)],
"primary":primary,"summary":summary,"fold_metrics":run,
"limitations":["Full-information comparison is a pre-deletion 12-pair surrogate, not EO/EC ground truth or disease diagnosis.",
"Model selection/calibration uses distinct inner subjects within outer fold but all Release10 data have been previously investigated.","Many masks per subject are dependent; bootstrap resamples subjects only.",
"Operating threshold uses empirical inner calibration risk <=4% both pooled and each mask mechanism/rate, NOT a finite-sample selective risk guarantee.",
"Positive-invariance certificate concerns deterministic electrode deletion and fixed selected features, NOT EEG artifact or clinical truth.",
"Spatial angular cap models contiguous deletion, NOT all plausible device failures.",
"R11 was examined before Study2 and is NOT untouched future independent validation."],
"seeds":{"outer":"S2-OUTER-261112","train_masks":261201,
       "cal_masks":261202,"test_masks":261203,"bootstrap":261299}}
assert hashlib.sha256(F.read_bytes()).hexdigest()==SHA
target=OUT/"crossfit_reliability_v02.json"
target.write_text(json.dumps(result,indent=2))
print("RESULT_PRIMARY",json.dumps(primary),flush=True)
for s in summary:print("SUMMARY",json.dumps(s),flush=True)
print("OUTPUT",str(target),flush=True)
