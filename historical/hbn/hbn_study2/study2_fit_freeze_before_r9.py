#!/usr/bin/env python3
"""Fit and irreversibly freeze Study2 on R10 only. Must run before R9 EEG/event access."""
from pathlib import Path
import json,hashlib,datetime,os,ast
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
import mne
R=Path("hbn_r10_stream"); OUT=Path("hbn_study2")
R10_SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
F=R/"FROZEN_BEFORE_RELEASE11.json"
assert hashlib.sha256(F.read_bytes()).hexdigest()==R10_SHA
target=OUT/"STUDY2_FROZEN_BEFORE_R9.json"
if target.exists():raise FileExistsError("Study2 already frozen; refuse re-fit")
assert not (OUT/"r9_participants").exists(), "R9 subject data must not be accessed before freeze"
readiness=json.loads((OUT/"r9_holdout_manifest.json").read_text())["study2_status"]
assert readiness["n_resting_subjects"]==269 and readiness["n_overlap_R10"]==0 and readiness["n_overlap_R11"]==0 and readiness["no_R9_raw_data_read"]
helper=OUT/"study2_crossfit_v02.py"
helper_sha=hashlib.sha256(helper.read_bytes()).hexdigest()
# Reuse exact helper definitions from the exploratory implementation, not its trial loop.
tree=ast.parse(helper.read_text())
needed={"shash","masks","load_rows","xcols","add_risk","action","metrics","cal_profile"}
defs=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in needed]
assert {x.name for x in defs}==needed
pairs=np.asarray(json.loads((R/"atlas.json").read_text())["pair_indices"],int)
assert pairs.shape==(64,2)
mont=mne.channels.make_standard_montage("GSN-HydroCel-129").get_positions()["ch_pos"]
coords=np.array([mont["E"+str(j)] for j in range(1,129)])
coords/=np.linalg.norm(coords,axis=1,keepdims=True)
mid=coords[pairs].mean(axis=1)
mid/=np.linalg.norm(mid,axis=1,keepdims=True)
scope=globals()
exec(compile(ast.Module(body=defs,type_ignores=[]),str(helper),"exec"),scope,scope)
files=sorted((R/"participants").glob("sub-*.json"))
assert len(files)==474
ids=[];eo=[];ec=[]
for path in files:
    o=json.loads(path.read_text())
    assert o["subject"]==path.stem and o["source_dataset"]=="on005515 v1.0.0"
    ids.append(path.stem)
    eo.append([np.nan if x is None else x for x in o["feature"]["open"]])
    ec.append([np.nan if x is None else x for x in o["feature"]["closed"]])
eo=np.asarray(eo,float);ec=np.asarray(ec,float)
train=np.array([j for j,s in enumerate(ids) if shash(s,"S2-FINAL-TRAIN-CAL")%100<70],int)
cal=np.array([j for j,s in enumerate(ids) if shash(s,"S2-FINAL-TRAIN-CAL")%100>=70],int)
assert len(train)>=300 and len(cal)>=110
mu=np.nanmean(eo[train],axis=0);sd=np.nanstd(eo[train],axis=0,ddof=1)
bad=~np.isfinite(mu)|~np.isfinite(sd)|(sd<.01);mu[bad]=np.nan;sd[bad]=np.nan
with np.errstate(divide="ignore",invalid="ignore"):
    zo=(eo-mu)/sd;zc=(ec-mu)/sd
diff=zc[train]-zo[train]
sal=np.nanmean(diff,axis=0)
complete=np.mean(np.isfinite(zc[train])&np.isfinite(zo[train]),axis=0)
utility=np.where((complete>=.65)&np.isfinite(sal),sal+.25*complete,-np.inf)
sel=np.argsort(-utility,kind="stable")[:12]
assert np.isfinite(utility[sel]).all()
a=zo[train][:,sel]
full=np.max(np.where(np.isfinite(a),a,-np.inf),axis=1)
q=float(np.quantile(full[np.isfinite(full)],.975,method="higher"))
traindf=load_rows(train,zo,zc,sel,q,261401,7)
mask=(traindf["reference_ok"]&traindf["available"]&~traindf["alarm"])
X=xcols(traindf.loc[mask]);y=traindf.loc[mask,"mismatch"].astype(int).to_numpy()
assert len(np.unique(y))==2
model=LogisticRegression(C=1.0,solver="lbfgs",max_iter=300)
model.fit(X,y)
caldf=add_risk(load_rows(cal,zo,zc,sel,q,261402,11),model)
grid=[-1.0,.01,.025,.05,.075,.1,.15,.2,.3]
candidates=[]
for tau in grid:
    a=action(caldf,tau)
    m=metrics(caldf,a)
    groups={}
    for (rate,mech),part in caldf.groupby(["rate","mechanism"]):
        if rate==0:continue
        gm=metrics(part,a[part.index.to_numpy()])
        groups[f"{rate}:{mech}"]=gm["selective_reference_discordance"]
    candidates.append({"tau":tau,"calibration_risk":m["selective_reference_discordance"],
        "calibration_report_coverage":m["report_coverage"],
        "max_group_risk":max(v for v in groups.values() if v is not None),
        "group_risks":groups})
eligible=[x for x in candidates if x["calibration_risk"] is not None and
          x["calibration_risk"]<=.04 and x["max_group_risk"]<=.04]
best=max(eligible,key=lambda x:(x["calibration_report_coverage"],-x["tau"])) if eligible else candidates[0]
policy={
    "stage":"STUDY2_FROZEN_BEFORE_ANY_R9_SUBJECT_DATA",
    "date_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "source":"R10 on005515 v1.0.0", "n_R10":len(ids),
    "n_R10_fit":len(train),"n_R10_internal_cal":len(cal),
    "train_subject_sha256":hashlib.sha256("|".join(ids[i] for i in train).encode()).hexdigest(),
    "cal_subject_sha256":hashlib.sha256("|".join(ids[i] for i in cal).encode()).hexdigest(),
    "original_Study1_R10_SHA256":R10_SHA,
    "study2_source_sha256":helper_sha,
    "study2_theory_sha256":hashlib.sha256((OUT/"RELIABILITY_CERTIFICATE_THEORY.md").read_bytes()).hexdigest(),
    "study2_protocol_sha256":hashlib.sha256((OUT/"STUDY2_EXPLORATORY_PROTOCOL.md").read_bytes()).hexdigest(),
    "R9_holdout_metadata_index_sha256":readiness["index_sha256"],
    "R9_holdout_manifest_sha256":readiness["subject_manifest_sha256"],
    "R9_subjects_still_untouched":True,
    "selected_pair_ids":sel.tolist(),"mu":mu.tolist(),"sd":sd.tolist(),
    "EO_threshold":q,
    "risk_features":["fraction_lost","q_minus_observed_max_clipped","interaction","spatial_concentration","fraction_lost_squared"],
    "risk_coefficients":model.coef_[0].tolist(),"risk_intercept":float(model.intercept_[0]),
    "risk_model":"sklearn LogisticRegression(C=1.0)",
    "report_hybrid_tau":best["tau"],
    "qualify_tau":.80,
    "reference":"full native-QC-valid selected-12-pair fixed-threshold call before simulated deletion",
    "policy_algorithm":"Report eligible positive, eligible no-deletion negative, or eligible negative with risk <= frozen threshold; qualify remaining eligible negative if risk <= 0.8; abstain otherwise",
    "exact_certified_variant":"REPORT only positive alerts or unchanged native-QC-selected-feature set",
    "calibration_grid":candidates,"calibration_choice":best,
    "operating_rule_empirical_only":True,"PAC_selective_risk_certificate":False,
    "deletion_rates":[0,.15,.3,.45],"mask_mechanisms":["random","spatial_cap"],
    "primary_deletion":.3,"test_mask_seed":261501,"test_mask_repeats":100,"bootstrap_seed":261502,
    "test_dataset":"on005514 v1.0.0 R9",
    "no_R9_subject_data_used_for_model_selection":True,
    "limitations":["Same-12-pair unmasked reference is a surrogate, not clinical truth",
    "Risk threshold selected by empirical subject-group means; 4% calibration condition is NOT an external guarantee",
    "Generalization to R9 to be measured without refitting; R9 platform and cohort shifts possible",
    "EO/EC alert is physiological, not psychiatric disease detection"]
}
tmp=target.with_suffix(".part")
tmp.write_text(json.dumps(policy,indent=2,allow_nan=True))
os.replace(tmp,target)
sha=hashlib.sha256(target.read_bytes()).hexdigest()
assert hashlib.sha256(F.read_bytes()).hexdigest()==R10_SHA
print(json.dumps({"stage":"STUDY2_FROZEN","file":str(target),
 "sha256":sha,"n_train":len(train),"n_cal":len(cal),"selected":sel.tolist(),
 "EO_threshold":q,"hybrid_tau":best["tau"],"calibration_choice":best,
 "R9_subject_data_read":False},indent=2))
