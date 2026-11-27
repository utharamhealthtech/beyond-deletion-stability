#!/usr/bin/env python3
"""Study2 Extension B: R10 development-only matched-coverage comparators.
No R9/R8 EEG accesses, no modification to Study1 or frozen Study2.
This is DEVELOPMENT V2, not external validation. Ablation uses precisely original R10 training-mask seed and repeats.
"""
import json,hashlib,ast,datetime
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
import mne
S1="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
S2="788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
P=Path("hbn_study2")
assert hashlib.sha256(Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json").read_bytes()).hexdigest()==S1
assert hashlib.sha256((P/"STUDY2_FROZEN_BEFORE_R9.json").read_bytes()).hexdigest()==S2
assert not (P/"r8_participants").exists(),"STOP: R8 already accessed; no further development"
f=json.loads((P/"STUDY2_FROZEN_BEFORE_R9.json").read_text())
r8=json.loads((P/"r8_extension_metadata_readiness.json").read_text())
assert r8["no_EEG_events_or_features_accessed"] and r8["n_resting_subjects"]==223
assert all(v==0 for v in r8["overlap_counts"].values())
source=P/"study2_crossfit_v02.py"
assert hashlib.sha256(source.read_bytes()).hexdigest()==f["study2_source_sha256"]
tree=ast.parse(source.read_text())
need={"shash","masks","load_rows","xcols","add_risk","action","metrics"}
nodes=[t for t in tree.body if isinstance(t,ast.FunctionDef) and t.name in need]
assert set(t.name for t in nodes)==need
pairs=np.asarray(json.loads(Path("hbn_r10_stream/atlas.json").read_text())["pair_indices"],int)
mont=mne.channels.make_standard_montage("GSN-HydroCel-129").get_positions()["ch_pos"]
coords=np.array([mont["E"+str(i)] for i in range(1,129)])
coords/=np.linalg.norm(coords,axis=1,keepdims=True)
mid=coords[pairs].mean(axis=1);mid/=np.linalg.norm(mid,axis=1,keepdims=True)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),"exec"),globals(),globals())
paths=sorted(Path("hbn_r10_stream/participants").glob("sub-*.json"))
assert len(paths)==474
ids=[];eo=[];ec=[]
for path in paths:
    d=json.loads(path.read_text())
    assert d["subject"]==path.stem and d["source_dataset"]=="on005515 v1.0.0"
    ids.append(path.stem)
    eo.append([np.nan if z is None else z for z in d["feature"]["open"]])
    ec.append([np.nan if z is None else z for z in d["feature"]["closed"]])
eo=np.asarray(eo,float);ec=np.asarray(ec,float)
tr=np.asarray([i for i,s in enumerate(ids) if shash(s,"S2-FINAL-TRAIN-CAL")%100<70])
ca=np.asarray([i for i,s in enumerate(ids) if shash(s,"S2-FINAL-TRAIN-CAL")%100>=70])
assert len(tr)==f["n_R10_fit"] and len(ca)==f["n_R10_internal_cal"]
assert hashlib.sha256("|".join(ids[i] for i in tr).encode()).hexdigest()==f["train_subject_sha256"]
assert hashlib.sha256("|".join(ids[i] for i in ca).encode()).hexdigest()==f["cal_subject_sha256"]
with np.errstate(divide="ignore",invalid="ignore"):
    zo=(eo-np.asarray(f["mu"])) / np.asarray(f["sd"])
    zc=(ec-np.asarray(f["mu"])) / np.asarray(f["sd"])
sel=np.asarray(f["selected_pair_ids"],int);q=float(f["EO_threshold"]);tau=float(f["report_hybrid_tau"])
class FrozenRisk:
    def predict_proba(self,X):
        z=np.asarray(X,float)@np.asarray(f["risk_coefficients"],float)+float(f["risk_intercept"])
        a=expit(z)
        return np.column_stack((1-a,a))
train=load_rows(tr,zo,zc,sel,q,261401,7)
mask=np.asarray(train["reference_ok"]&train["available"]&~train["alarm"])
X=xcols(train.loc[mask]); y=train.loc[mask,"mismatch"].to_numpy(int)
assert y.sum()>0 and y.sum()<len(y)
# Verify frozen original full model is reproduced on the same training rows.
full_check=LogisticRegression(C=1.,solver="lbfgs",max_iter=300)
full_check.fit(X,y)
assert np.allclose(full_check.coef_[0],np.asarray(f["risk_coefficients"]),rtol=0,atol=1e-9),"Frozen full-model coefficients not reproducible"
assert abs(float(full_check.intercept_[0])-float(f["risk_intercept"]))<1e-9,"Frozen full-model intercept not reproducible"
# Models fit solely on R10 fitting subjects, never on R9/R8.
abl=LogisticRegression(C=1.,solver="lbfgs",max_iter=300)
abl.fit(X[:,[0,1,2,4]],y)
def scores(df,seed):
    X=xcols(df)
    rng=np.random.default_rng(seed)
    # Stable, purely prospective random and missingness tie-breakers.
    jitter=rng.random(len(df))
    full=expit(X@np.asarray(f["risk_coefficients"])+float(f["risk_intercept"]))
    return {
        "random":jitter.copy(),
        "missing_fraction":df["frac_lost"].to_numpy(float)+1e-5*jitter,
        "margin_only":-df["margin"].to_numpy(float)+1e-7*jitter,
        "nonspatial_risk":abl.predict_proba(X[:,[0,1,2,4]])[:,1],
        "frozen_spatial_risk":full
    }
def mandatory(df):
    good=np.asarray(df["reference_ok"]&df["available"])
    return good,np.asarray(good&(df["alarm"]|(df["lost_erased_pairs"]==0)))
def select_thresh(score,eligible,mand,target):
    # Number of extra reports needed to match ORIGINAL full policy REPORT coverage.
    n=len(eligible);want=int(round(target*n));extra=int(np.clip(want-int(mand.sum()),0,int(np.sum(eligible&~mand))))
    cand=np.sort(score[eligible&~mand])
    if extra<=0:return -float("inf")
    if extra>=len(cand):return float("inf")
    return float(cand[extra-1])
def apply(df,score,threshold):
    good,mand=mandatory(df)
    report=mand|(good&~mand&(score<=threshold))
    qualify=good&~report
    return np.where(report,"REPORT",np.where(qualify,"QUALIFY","ABSTAIN"))
cal=add_risk(load_rows(ca,zo,zc,sel,q,261704,35),FrozenRisk())
cal_score=scores(cal,261706)
cal["frozen_action"]=action(cal,tau)
thresholds={}
profiles={}
for mechanism in ("random","spatial_cap"):
    g=cal[(cal["rate"]==.30)&(cal["mechanism"]==mechanism)]
    ix=g.index.to_numpy(int)
    good,mand=mandatory(g)
    target=float(np.mean(cal.loc[ix,"frozen_action"]=="REPORT"))
    base_m=metrics(g,cal.loc[ix,"frozen_action"].to_numpy())
    profiles[mechanism]={"target_R10_original_report_coverage":target,"original_R10":base_m,"comparators":{}}
    thresholds[mechanism]={}
    for name,sc in cal_score.items():
        t=select_thresh(sc[ix],good,mand,target)
        ac=apply(g,sc[ix],t)
        thresholds[mechanism][name]=t
        profiles[mechanism]["comparators"][name]=metrics(g,ac)
        profiles[mechanism]["comparators"][name]["R10_coverage_minus_target_pp"]=round(100*(np.mean(ac=="REPORT")-target),4)
    print("R10_CAL",mechanism,"target",round(target,5),
        "report_risk",round(base_m["selective_reference_discordance"],5),
        "competitors",[(n,round(v["report_coverage"],5),round(v["selective_reference_discordance"],5))
            for n,v in profiles[mechanism]["comparators"].items()],flush=True)
output={
    "stage":"EXTENSION_B_R10_DEVELOPMENT_V2_MATCHED_TRAIN_MASKS_NOT_FROZEN",
    "date_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "source":"R10 on005515 v1.0.0", "n_r10":474,"n_train":len(tr),"n_cal":len(ca),
    "study1_sha256":S1,"study2_sha256":S2,
    "r8_manifest_sha256":r8["manifest_sha256"],"r8_index_sha256":r8["index_sha256"],
    "r8_eeg_accessed":False,"R9_subject_data_used":False,
    "train_mask_seed":261401,"train_repeats":7,
    "cal_mask_seed":261704,"cal_repeats":35,"comparator_random_seed_cal":261706,
    "test_mask_seed_proposed":261801,"test_repeats_proposed":100,
    "test_random_score_seed_proposed":261806,"test_bootstrap_seed_proposed":261807,
    "primary_rate":0.30,"primary_mechanisms":["random","spatial_cap"],
    "comparator_thresholds_at_R10_calibration":thresholds,
    "risk_ablation_features":["frac_lost","margin","interaction","frac_lost_sq"],
    "risk_ablation_coef":abl.coef_[0].tolist(),"risk_ablation_intercept":float(abl.intercept_[0]),
    "risk_ablation_train_n_rows":int(mask.sum()),"risk_ablation_train_n_events":int(y.sum()),
    "calibration_profiles":profiles,
    "r8_coverage_equivalence_tolerance_pp":1.0,
    "R8_must_not_refit":True,
    "interpretation":"Comparators share same base alert; any benefit is allocation of REPORT coverage, not higher accuracy for same cases. R9 previously spent holdout; R10 development exploratory."
}
target=P/"EXTENSION_B_R10_COMPARATOR_DEVELOPMENT_V2.json"
assert not target.exists(),"Development output already exists; inspect before relaunch"
target.write_text(json.dumps(output,indent=2))
assert hashlib.sha256(Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json").read_bytes()).hexdigest()==S1
assert hashlib.sha256((P/"STUDY2_FROZEN_BEFORE_R9.json").read_bytes()).hexdigest()==S2
print("R10_COMPARATOR_DEVELOPMENT_COMPLETE",json.dumps({"out":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest()}),flush=True)
