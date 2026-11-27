#!/usr/bin/env python3
"""Independent R11 held-out assessment under immutable R10 policy.
No model fitting, threshold selection, changes, or cross-cohort pooling.
R11 release 11 is used only after R10 frozen file exists.
"""
import json,hashlib,datetime
from pathlib import Path
import numpy as np
R10=Path("hbn_r10_stream");R11=Path("hbn_r11_stream")
F=R10/"FROZEN_BEFORE_RELEASE11.json"
F_SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
assert F.exists() and hashlib.sha256(F.read_bytes()).hexdigest()==F_SHA
f=json.loads(F.read_text())
assert f["stage"]=="FROZEN BEFORE RELEASE 11"
assert f["reference_protocol_id"]=="HBN-MCWS-R10R11-v1-2026-11-12"
m=json.loads((R11/"r11_manifest.json").read_text())
cp=json.loads((R11/"last_batch.json").read_text())
assert m["freeze_sha256"]==F_SHA and m["dataset"]=="on005516"
assert cp["frozen_sha256"]==F_SHA
assert cp["n_processed_this_run"]==m["n_recordings"],"R11 extraction incomplete"
assert not(set(m["subjects"])&set(json.loads((R10/"r10_manifest.json").read_text())["subjects"]))
fail={q.stem for q in (R11/"failures").glob("sub-*.json")}
files=sorted((R11/"participants").glob("sub-*.json"))
assert len(files)+len(fail)==m["n_recordings"],"Unreconciled R11 records"
assert not ({q.stem for q in files}&fail)
assert len(files)>=100,"Insufficient independent validation records"
ids=[];eo=[];ec=[];valids=[]
for path in files:
    d=json.loads(path.read_text())
    assert path.stem in m["subjects"] and d["subject"]==path.stem
    assert d["source_dataset"]=="on005516 v1.0.0" and d["source_path"]==m["subjects"][path.stem]
    assert d["R10_frozen_model_sha256"]==F_SHA
    assert len(d["feature"]["open"])==64 and len(d["feature"]["closed"])==64
    ids.append(path.stem)
    a=[np.nan if v is None else v for v in d["feature"]["open"]]
    b=[np.nan if v is None else v for v in d["feature"]["closed"]]
    eo.append(a);ec.append(b)
    valids.append(d["n_valid_both"])
mu=np.asarray(f["mu"],float);sd=np.asarray(f["sd"],float)
with np.errstate(divide="ignore",invalid="ignore"):
    zo=(np.asarray(eo,float)-mu)/sd
    zc=(np.asarray(ec,float)-mu)/sd
pairs=np.asarray(f["atlas"]["pair_indices"],int)
assert pairs.shape==(64,2) and len(np.unique(pairs))==128
r10diag=json.loads((R10/"r10_development_diagnostics.json").read_text())
assert r10diag["freeze_sha256"]==F_SHA,"R10 diagnostic/frozen-model mismatch"
rng=np.random.default_rng(261114);rb=np.random.default_rng(261115)
rates=[0.0,0.15,0.30,0.45]
output={"stage":"independent R11 validation, immutable R10 policy",
 "cohort":"on005516 v1.0.0","n_manifest":m["n_recordings"],
 "n_feature_records":len(ids),"n_excluded":len(fail),
 "n_with_min_4_pairs":int(np.sum(np.asarray(valids)>=4)),
 "median_valid_pairs":float(np.median(valids)),
 "no_subject_id_overlap_with_R10":True,
 "r10_frozen_sha256":F_SHA,
 "calibration_cohort":"on005515 v1.0.0",
 "evaluation_seed":261114,"bootstrap_seed":261115,
 "rates":{},"primary_erasure_rate":0.30}
def metrics(z,chosen,threshold,erased):
    available=~np.isin(pairs[chosen,0],erased)&~np.isin(pairs[chosen,1],erased)
    a=z[:,chosen]
    ok=np.isfinite(a)&available[None,:]
    coverage=ok.sum(axis=1)>=4
    scores=np.max(np.where(ok,a,-np.inf),axis=1)
    return (coverage&(scores>threshold)).astype(float),coverage.astype(float)
def ci(values):
    n=len(values)
    idx=rb.integers(0,n,size=(2000,n))
    x=np.asarray(values,float)
    return [round(float(y)*100,3) for y in np.quantile(np.mean(x[idx],axis=1),[.025,.975])]
for rate in rates:
    k=round(128*rate)
    masks=[[]] if rate==0 else [sorted(rng.choice(128,k,replace=False).tolist()) for _ in range(100)]
    hash_masks=hashlib.sha256(json.dumps(masks).encode()).hexdigest()
    assert hash_masks==r10diag["rates"][str(rate)]["diagnostic_mask_sha256"],"Different masks from frozen R10 diagnostic"
    row={"n_mask_repeats":len(masks),"n_erased_electrodes":k,"mask_sha256":hash_masks,"methods":{}}
    paired={}
    for mode in ("random","certificate"):
        chosen=np.asarray(f["selected"][mode],int)
        assert len(chosen)==12 and len(set(chosen))==12
        q=float(f["calibration"][mode]["threshold"])
        ep=[];op=[];cv=[]
        for mask in masks:
            a,ava=metrics(zc,chosen,q,mask)
            b,_=metrics(zo,chosen,q,mask)
            ep.append(a);op.append(b);cv.append(ava)
        ep=np.asarray(ep,float);op=np.asarray(op,float);cv=np.asarray(cv,float)
        ec_subj=ep.mean(axis=0);eo_subj=op.mean(axis=0);cv_subj=cv.mean(axis=0)
        paired[mode]=ec_subj
        row["methods"][mode]={
           "n_R11_subjects":len(ids),"threshold_frozen":q,
           "EC_positive_detection_percent":round(100*float(ec_subj.mean()),3),
           "EC_positive_detection_subject_bootstrap_95CI_percent":ci(ec_subj),
           "EO_false_alert_percent":round(100*float(eo_subj.mean()),3),
           "EO_false_alert_subject_bootstrap_95CI_percent":ci(eo_subj),
           "EC_assessment_coverage_percent":round(100*float(cv_subj.mean()),3),
           "EC_detection_conditional_on_coverage_percent":round(100*float(ep.sum())/max(float(cv.sum()),1),3)}
    delta=paired["certificate"]-paired["random"]
    row["certificate_minus_random_detection_percentage_points"]=round(100*float(delta.mean()),3)
    row["paired_subject_bootstrap_95CI_percentage_points"]=ci(delta)
    output["rates"][str(rate)]=row
output["limitations"]=[
 "Eyes-open versus eyes-closed physiological response is a surrogate, not a psychiatric diagnosis endpoint",
 "Independent R11 validates the fixed Release10 rule, not clinical utility",
 "Subject bootstrap resamples participants, not dependent mask repetitions",
 "Random 30% erasure is not adversarial worst-case 30% deletion certification",
 "R11 features failing the unchanged source/event/QC pipeline are excluded with documented reasons"]
output["timestamp_utc"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
target=R11/"independent_validation_results.json"
assert hashlib.sha256(F.read_bytes()).hexdigest()==F_SHA
target.write_text(json.dumps(output,indent=2))
print(json.dumps({"status":"INDEPENDENT_R11_VALIDATION_COMPLETE","n_manifest":output["n_manifest"],
 "n_analyzed":len(ids),"n_excluded":len(fail),"primary_30pct":output["rates"]["0.3"],
 "frozen_sha":F_SHA},indent=2))
