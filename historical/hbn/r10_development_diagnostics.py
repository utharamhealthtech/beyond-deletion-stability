#!/usr/bin/env python3
"""Development-only, post-freeze diagnostics. No Release 11 access and no re-fitting."""
from pathlib import Path
import json,hashlib,datetime
import numpy as np
R=Path("hbn_r10_stream")
F=R/"FROZEN_BEFORE_RELEASE11.json"
assert F.exists(),"STOP: R10 model not frozen"
f=json.loads(F.read_text())
assert f["stage"]=="FROZEN BEFORE RELEASE 11" and f["no_release11_access"] is True
assert f["reference_protocol_id"]=="HBN-MCWS-R10R11-v1-2026-11-12"
manifest=json.loads((R/"r10_manifest.json").read_text())
all_ids=list(manifest["subjects"])
assert hashlib.sha256((R/"r10_manifest.json").read_bytes()).hexdigest()==f["r10_manifest_sha256"]
ids=[s for s in all_ids if (R/"participants"/(s+".json")).exists()]
assert len(ids)==f["n_feature_records"]
assert hashlib.sha256("".join(hashlib.sha256((R/"participants"/(s+".json")).read_bytes()).hexdigest() for s in ids).encode()).hexdigest()==f["r10_feature_concat_sha256"],"Feature artifacts changed after freeze"
refids=f["cal_ids"]; assert len(refids)==f["n_calibration"]
eo=[];ec=[]
for s in refids:
    d=json.loads((R/"participants"/(s+".json")).read_text())
    assert d["subject"]==s
    eo.append([np.nan if a is None else a for a in d["feature"]["open"]])
    ec.append([np.nan if a is None else a for a in d["feature"]["closed"]])
mu=np.asarray(f["mu"],float);sd=np.asarray(f["sd"],float)
with np.errstate(invalid="ignore",divide="ignore"):
    zo=(np.asarray(eo,float)-mu)/sd
    zc=(np.asarray(ec,float)-mu)/sd
pairs=np.asarray(f["atlas"]["pair_indices"],int)
assert len(pairs)==64 and len(set(pairs.ravel()))==128
cfg=f["config"];g=cfg["min_pairs"]
rng=np.random.default_rng(261114)
rngboot=np.random.default_rng(261115)
rates=[0.0,0.15,0.30,0.45]
res={"stage":"R10 post-freeze INTERNAL descriptive diagnostic, not independent validation",
     "protocol":f["reference_protocol_id"],"freeze_sha256":hashlib.sha256(F.read_bytes()).hexdigest(),
     "cohort":"on005515 v1.0.0 only","n_calibration":len(refids),
     "seed_mask_diagnostic":261114,"seed_bootstrap":261115,
     "calibration_reused_for_descriptive_diagnostics":True,
     "n_bootstrap":2000,"rates":{}}
def estimate(z,sel,q,erased):
    available=~np.isin(pairs[sel,0],erased)&~np.isin(pairs[sel,1],erased)
    v=z[:,sel]
    present=np.isfinite(v)&available[None,:]
    eligible=(present.sum(axis=1)>=g)
    score=np.max(np.where(present,v,-np.inf),axis=1)
    return (eligible&(score>q)).astype(float),eligible.astype(float)
def pctci(x):
    idx=rngboot.integers(0,len(x),size=(2000,len(x)))
    boot=np.mean(x[idx],axis=1)
    return [round(float(q)*100,3) for q in np.quantile(boot,[.025,.975])]
for rate in rates:
    count=round(128*rate)
    masks=[[]] if rate==0 else [sorted(rng.choice(128,size=count,replace=False).tolist()) for _ in range(100)]
    method_vectors={}
    row={"erased_electrodes":count,"n_masks":len(masks),"methods":{}}
    for mode in ("random","certificate"):
        sel=np.asarray(f["selected"][mode],int)
        assert len(sel)==12 and len(set(sel))==12
        q=float(f["calibration"][mode]["threshold"])
        ec_trials=[];eo_trials=[];coverage=[]
        for mask in masks:
            a,v=estimate(zc,sel,q,mask)
            b,w=estimate(zo,sel,q,mask)
            ec_trials.append(a);eo_trials.append(b);coverage.append(v)
        ec_rate=np.mean(ec_trials,axis=0)
        eo_rate=np.mean(eo_trials,axis=0)
        cv_rate=np.mean(coverage,axis=0)
        method_vectors[mode]=ec_rate
        row["methods"][mode]={
            "selected_pair_ids":sel.tolist(),"threshold":q,
            "EC_positive_detection_percent":round(float(np.mean(ec_rate))*100,3),
            "EO_false_alert_percent":round(float(np.mean(eo_rate))*100,3),
            "EC_assessment_coverage_percent":round(float(np.mean(cv_rate))*100,3),
            "EC_detection_given_coverage_percent":round(100*float(np.sum(ec_trials))/max(1,float(np.sum(coverage))),3),
            "subject_mean_EC_detection_bootstrap_CI_percent":pctci(ec_rate)}
    delta=method_vectors["certificate"]-method_vectors["random"]
    row["certificate_minus_random_EC_detection_percentage_points"]=round(float(np.mean(delta))*100,3)
    row["difference_subject_bootstrap_95CI_percentage_points"]=pctci(delta)
    row["diagnostic_mask_sha256"]=hashlib.sha256(json.dumps(masks).encode()).hexdigest()
    res["rates"][str(rate)]=row
# A TRUE conservative per-subject certificate is possible only for up to 3 missing
# individual electrodes when >=4 distinct selected pairs exceed threshold AND
# >=7 distinct pairs were initially observable. This is not a 30% adversarial guarantee.
cert3={}
for mode in ("random","certificate"):
    sel=np.asarray(f["selected"][mode],int)
    q=float(f["calibration"][mode]["threshold"])
    v=zc[:,sel];present=np.isfinite(v)
    hits=(present&(v>q)).sum(axis=1)
    elig=present.sum(axis=1)
    cert3[mode]={"n_certified_EC_subjects":int(((hits>=4)&(elig>=7)).sum()),
                 "percent_EC_subjects_certified_for_3_electrode_deletions":round(100*float(np.mean((hits>=4)&(elig>=7))),3)}
res["adversarial_3_electrode_deletion_certificate_diagnostic"]=cert3
res["adversarial_30percent_guarantee_possible_for_12_disjoint_pairs"]=False
res["limitations"]=[
 "Within-Release-10 descriptive check on eyes-closed versus eyes-open, not clinical disease detection",
 "Release-10 EO calibration set used to choose thresholds, so diagnostic alert rates are not independent validation",
 "The 30% random-erasure analysis is empirical, not a worst-case 30% deletion certificate",
 "Independent Release 11 validation not accessed or performed"]
res["timestamp_utc"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
target=R/"r10_development_diagnostics.json"
target.write_text(json.dumps(res,indent=2))
print(json.dumps({"status":"R10_DIAGNOSTICS_COMPLETED","n_calibration":len(refids),
 "rates":res["rates"],"adversarial_3_electrode":cert3,
 "freeze_sha256":res["freeze_sha256"]},indent=2))
