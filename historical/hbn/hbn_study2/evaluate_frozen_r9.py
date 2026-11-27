#!/usr/bin/env python3
"""Evaluate EXACTLY frozen Study2 policy on independent R9, no re-fitting or optimization."""
import argparse,ast,json,hashlib,datetime
from pathlib import Path
import numpy as np
import pandas as pd
import mne
from scipy.special import expit
R=Path("hbn_study2")
R10=Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
R10SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
ap=argparse.ArgumentParser();ap.add_argument("--study2-sha",required=True);args=ap.parse_args()
assert hashlib.sha256(R10.read_bytes()).hexdigest()==R10SHA
F=R/"STUDY2_FROZEN_BEFORE_R9.json"
assert hashlib.sha256(F.read_bytes()).hexdigest()==args.study2_sha
f=json.loads(F.read_text())
assert f["stage"]=="STUDY2_FROZEN_BEFORE_ANY_R9_SUBJECT_DATA"
assert f["R9_subjects_still_untouched"] and f["test_dataset"]=="on005514 v1.0.0 R9"
source=R/"study2_crossfit_v02.py"
assert hashlib.sha256(source.read_bytes()).hexdigest()==f["study2_source_sha256"]
tree=ast.parse(source.read_text())
needed={"masks","load_rows","xcols","add_risk","action","metrics"}
defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in needed]
assert set(n.name for n in defs)==needed
pairs=np.asarray(json.loads(Path("hbn_r10_stream/atlas.json").read_text())["pair_indices"],int)
mne_mont=mne.channels.make_standard_montage("GSN-HydroCel-129").get_positions()["ch_pos"]
coords=np.array([mne_mont["E"+str(i)] for i in range(1,129)])
coords/=np.linalg.norm(coords,axis=1,keepdims=True)
mid=coords[pairs].mean(axis=1)
mid/=np.linalg.norm(mid,axis=1,keepdims=True)
scope=globals()
exec(compile(ast.Module(body=defs,type_ignores=[]),str(source),"exec"),scope,scope)
manifest=json.loads((R/"r9_holdout_manifest.json").read_text())
assert manifest["study2_status"]["subject_manifest_sha256"]==f["R9_holdout_manifest_sha256"]
assert manifest["study2_status"]["index_sha256"]==f["R9_holdout_metadata_index_sha256"]
validpaths=sorted((R/"r9_participants").glob("sub-*.json"))
failpaths=sorted((R/"r9_failures").glob("sub-*.json"))
assert len(validpaths)+len(failpaths)==len(manifest["subjects"])==269
assert not(set(x.stem for x in validpaths)&set(x.stem for x in failpaths))
ids=[];eo=[];ec=[];ineligible=[]
for path in validpaths:
    obj=json.loads(path.read_text())
    assert obj["subject"]==path.stem and path.stem in manifest["subjects"]
    assert obj["source_dataset"]=="on005514 v1.0.0"
    assert obj["source_path"]==manifest["subjects"][path.stem]
    assert obj["study2_frozen_sha256"]==args.study2_sha
    assert obj["study1_original_r10_frozen_sha256"]==R10SHA
    if obj["n_valid_both"]<4:
        ineligible.append(path.stem);continue
    ids.append(path.stem)
    eo.append([np.nan if x is None else x for x in obj["feature"]["open"]])
    ec.append([np.nan if x is None else x for x in obj["feature"]["closed"]])
assert len(ids)>=150,"Insufficient usable R9 subjects; report rather than adapt methods"
mu=np.asarray(f["mu"],float);sd=np.asarray(f["sd"],float)
with np.errstate(divide="ignore",invalid="ignore"):
    zo=(np.asarray(eo,float)-mu)/sd
    zc=(np.asarray(ec,float)-mu)/sd
sel=np.asarray(f["selected_pair_ids"],int);q=float(f["EO_threshold"])
assert len(sel)==12 and len(set(sel))==12
tau=float(f["report_hybrid_tau"])
assert f["qualify_tau"]==.80
class FrozenRisk:
    def __init__(self,coef,intercept):
        self.coef=np.asarray(coef,float);self.intercept=float(intercept)
    def predict_proba(self,X):
        r=expit(np.asarray(X,float)@self.coef+self.intercept)
        return np.column_stack((1-r,r))
risk=FrozenRisk(f["risk_coefficients"],f["risk_intercept"])
indices=np.arange(len(ids),dtype=int)
data=add_risk(load_rows(indices,zo,zc,sel,q,int(f["test_mask_seed"]),int(f["test_mask_repeats"])),risk)
data["action"]=action(data,tau)
good=np.asarray(data["available"]&data["reference_ok"])
exact=good&(np.asarray(data["alarm"]) | (data["lost_erased_pairs"].to_numpy()==0))
exact_action=np.where(exact,"REPORT",np.where(good,"QUALIFY","ABSTAIN"))
assert not np.asarray(data.loc[exact,"mismatch"]).any(),"Exact certificate failed"
data["exact_action"]=exact_action
summary=[]
for (rate,mechanism),group in data.groupby(["rate","mechanism"],sort=True):
    a=metrics(group,group["action"].to_numpy())
    b=metrics(group,group["exact_action"].to_numpy())
    summary.append({"deletion_rate":float(rate),"mechanism":mechanism,"hybrid":a,"exact":b})
def clustered_ci(df,seed):
    d=df[df["reference_ok"]].copy()
    d["report_e"]=(d["mismatch"]&(d["action"]=="REPORT")).astype(float)
    d["report_n"]=(d["action"]=="REPORT").astype(float)
    d["baseline_e"]=(d["mismatch"]&d["available"]).astype(float)
    d["baseline_n"]=d["available"].astype(float)
    tab=d.groupby("subject_idx")[["report_e","report_n","baseline_e","baseline_n"]].sum().to_numpy(float)
    rng=np.random.default_rng(seed)
    idx=rng.integers(0,len(tab),size=(2000,len(tab)))
    counts=tab[idx].sum(axis=1)
    r=counts[:,0]/np.maximum(counts[:,1],1)
    b=counts[:,2]/np.maximum(counts[:,3],1)
    bounds=lambda x:[round(float(v),6) for v in np.quantile(x,[.025,.975])]
    return {"n_subjects":len(tab),"hybrid_report_discordance":float(tab[:,0].sum()/tab[:,1].sum()),
            "baseline_discordance":float(tab[:,2].sum()/tab[:,3].sum()),
            "difference":float(tab[:,0].sum()/tab[:,1].sum()-tab[:,2].sum()/tab[:,3].sum()),
            "hybrid_subject_bootstrap_95CI":bounds(r),
            "baseline_subject_bootstrap_95CI":bounds(b),
            "paired_difference_subject_bootstrap_95CI":bounds(r-b)}
primary={}
for mode in ("random","spatial_cap"):
    group=data[(data["rate"]==.3)&(data["mechanism"]==mode)]
    primary[mode]=clustered_ci(group,int(f["bootstrap_seed"])+(0 if mode=="random" else 1))
assert hashlib.sha256(F.read_bytes()).hexdigest()==args.study2_sha
assert hashlib.sha256(R10.read_bytes()).hexdigest()==R10SHA
out={"stage":"INDEPENDENT_R9_STUDY2_FROZEN_POLICY_EVALUATION",
    "cohort":"HBN on005514 v1.0.0 R9","n_manifest":269,"n_extracted":len(validpaths),
    "n_explicit_failure_records":len(failpaths),"n_native_insufficient":len(ineligible),
    "n_eligible_feature_subjects":len(ids),"n_reference_eligible_subjects":int(data.loc[data["reference_ok"],"subject_idx"].nunique()),
    "no_overlap_R10_R11":True,"no_R9_fit_or_recalibration":True,
    "study2_freeze_sha256":args.study2_sha,"study1_r10_sha256":R10SHA,
    "test_mask_seed":f["test_mask_seed"],"test_mask_repeats":f["test_mask_repeats"],
    "primary_30pct":primary,"by_rate_and_pattern":summary,
    "caveats":["Pre-erasure selected-12-pair reference is surrogate, not clinical ground truth",
    "Stable positive decision under deletion is an analytic property of the maximum and not a clinical safety certificate",
    "Hybrid reliability threshold was empirically selected on R10; no finite-sample bound for conditional risk guaranteed",
    "A prospective independent R9 test provides empirical transfer evidence, not psychiatric diagnostic validation",
    "Repeated masks are dependent; intervals resample subjects",
    "No guaranteed EO false-alert control under cross-release distribution shift",
    "Missing-marker source exclusions may differ by release"],
    "utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
target=R/"R9_INDEPENDENT_EVALUATION_RESULTS.json"
assert not target.exists(),"Refuse to overwrite independent evaluation result"
target.write_text(json.dumps(out,indent=2))
print("R9_VALIDATION_COMPLETE",json.dumps({"n":len(ids),"primary":primary,
     "primary_rate_rows":[r for r in summary if r["deletion_rate"]==.3]},indent=2))
