#!/usr/bin/env python3
"""One-shot independent R8 Study2 Extension B matched-coverage comparison.
MUST have externally frozen all method/source hashes before any R8 EEG extraction.
DO NOT rerun and DO NOT fit any model or threshold on R8.
"""
import argparse,ast,json,hashlib,datetime
from pathlib import Path
import numpy as np
import pandas as pd
import mne
from scipy.special import expit
from scipy.stats import beta
P=Path("hbn_study2")
R10=Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
S1="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
S2="788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
ap=argparse.ArgumentParser();ap.add_argument("--extension-sha",required=True);a=ap.parse_args()
assert hashlib.sha256(R10.read_bytes()).hexdigest()==S1
F=P/"STUDY2_FROZEN_BEFORE_R9.json";assert hashlib.sha256(F.read_bytes()).hexdigest()==S2
f=json.loads(F.read_text())
EF=P/"EXTENSION_B_FROZEN_BEFORE_R8.json"
assert hashlib.sha256(EF.read_bytes()).hexdigest()==a.extension_sha
ext=json.loads(EF.read_text())
assert ext["stage"]=="EXTENSION_B_FROZEN_BEFORE_ANY_R8_EEG" and ext["r8_eeg_untouched_at_freeze"]
assert ext["study1_sha256"]==S1 and ext["study2_sha256"]==S2
assert ext["test_dataset"]=="on005512 v1.0.0 R8"
assert hashlib.sha256((P/"extension_b_evaluate_r8.py").read_bytes()).hexdigest()==ext["evaluation_source_sha256"]
assert hashlib.sha256((P/"extension_b_extract_r8.py").read_bytes()).hexdigest()==ext["extractor_source_sha256"]
assert hashlib.sha256((P/"extension_b_r10_comparator_development_v2.py").read_bytes()).hexdigest()==ext["development_source_sha256"]
protocol=P/"EXTENSION_B_PROSPECTIVE_PROTOCOL_DRAFT.md"
assert hashlib.sha256(protocol.read_bytes()).hexdigest()==ext["protocol_sha256"]
manifest_file=P/"r8_holdout_manifest.json"
assert hashlib.sha256(manifest_file.read_bytes()).hexdigest()==ext["r8_manifest_file_sha256"]
manifest=json.loads(manifest_file.read_text())
assert manifest["index_sha256"]==ext["r8_index_sha256"]
assert manifest["manifest_sha256"]==ext["r8_manifest_sha256"]
assert manifest["n_resting_subjects"]==223 and manifest["no_EEG_events_or_features_accessed"]
data_paths=sorted((P/"r8_participants").glob("sub-*.json"))
err_paths=sorted((P/"r8_failures").glob("sub-*.json"))
names=[x.stem for x in data_paths]+[x.stem for x in err_paths]
assert len(names)==223 and len(set(names))==223
assert set(names)==set(manifest["subjects"])
ids=[];eo=[];ec=[];ineligible=[]
for path in data_paths:
    d=json.loads(path.read_text())
    assert d["subject"]==path.stem and d["source_dataset"]=="on005512 v1.0.0"
    assert d["source_path"]==manifest["subjects"][path.stem]
    assert d["extension_b_frozen_sha256"]==a.extension_sha
    assert d["study1_sha256"]==S1 and d["study2_sha256"]==S2
    if d["n_valid_both"]<4:
        ineligible.append(path.stem);continue
    ids.append(path.stem)
    eo.append([np.nan if z is None else z for z in d["feature"]["open"]])
    ec.append([np.nan if z is None else z for z in d["feature"]["closed"]])
assert len(ids)>=120,"Too few available R8 subjects; report acquisition shortfall rather than recalibrate"
sel=np.asarray(f["selected_pair_ids"],int)
with np.errstate(divide="ignore",invalid="ignore"):
    zo=(np.asarray(eo,float)-np.asarray(f["mu"]))/np.asarray(f["sd"])
    zc=(np.asarray(ec,float)-np.asarray(f["mu"]))/np.asarray(f["sd"])
source=P/"study2_crossfit_v02.py"
assert hashlib.sha256(source.read_bytes()).hexdigest()==f["study2_source_sha256"]
tree=ast.parse(source.read_text())
need={"shash","masks","load_rows","xcols","add_risk","action","metrics"}
funcs=[t for t in tree.body if isinstance(t,ast.FunctionDef) and t.name in need]
assert set(t.name for t in funcs)==need
pairs=np.asarray(json.loads(Path("hbn_r10_stream/atlas.json").read_text())["pair_indices"],int)
mont=mne.channels.make_standard_montage("GSN-HydroCel-129").get_positions()["ch_pos"]
coords=np.asarray([mont["E"+str(i)] for i in range(1,129)])
coords/=np.linalg.norm(coords,axis=1,keepdims=True)
mid=coords[pairs].mean(axis=1);mid/=np.linalg.norm(mid,axis=1,keepdims=True)
exec(compile(ast.Module(body=funcs,type_ignores=[]),str(source),"exec"),globals(),globals())
class FrozenRisk:
    def predict_proba(self,X):
        z=X@np.asarray(f["risk_coefficients"],float)+float(f["risk_intercept"])
        r=expit(z)
        return np.column_stack((1-r,r))
data=add_risk(load_rows(np.arange(len(ids)),zo,zc,sel,float(f["EO_threshold"]),
                        int(ext["test_mask_seed"]),int(ext["test_repeats"])),FrozenRisk())
assert len(data)==len(ids)*2*(1+3*2*int(ext["test_repeats"]))
good=np.asarray(data["available"]&data["reference_ok"])
pos=np.asarray(data["alarm"])
noloss=np.asarray(data["lost_erased_pairs"]==0)
mandatory=good&(pos|noloss)
assert not np.asarray(data.loc[mandatory,"mismatch"]).any(),"Exact restored-positive invariant failed"
full_action=action(data,float(f["report_hybrid_tau"]))
assert not np.asarray(data.loc[np.asarray(full_action=="REPORT")&~good,"reference_ok"]).any()
score_rng=np.random.default_rng(int(ext["random_score_test_seed"]))
jitter=score_rng.random(len(data))
X=xcols(data)
score={
  "random":jitter,
  "missing_fraction":data["frac_lost"].to_numpy(float)+1e-5*jitter,
  "margin_only":-data["margin"].to_numpy(float)+1e-7*jitter,
  "nonspatial_risk":expit(X[:,[0,1,2,4]]@np.asarray(ext["nonspatial_coefficients"],float)+float(ext["nonspatial_intercept"])),
  "frozen_spatial_risk":expit(X@np.asarray(f["risk_coefficients"],float)+float(f["risk_intercept"]))
}
actions={"frozen_spatial_hybrid":full_action}
thresholds=ext["comparator_thresholds_at_R10_calibration"]
for name,values in score.items():
    cutoff=np.full(len(data),float("nan"))
    for mech in ("random","spatial_cap"):
        # Same 30%-trained cutoffs at secondary 15/45%; coverage is NOT matched there.
        loc=data["mechanism"]==mech
        cutoff[loc]=thresholds[mech][name]
    # No-loss negatives mandatory, so finite cutoff not needed for no-deletion rows.
    report=mandatory|(good&~mandatory&(values<=cutoff))
    actions[name]=np.where(report,"REPORT",np.where(good,"QUALIFY","ABSTAIN"))
actions["all_eligible"]=np.where(good,"REPORT","ABSTAIN")
actions["exact_only"]=np.where(mandatory,"REPORT",np.where(good,"QUALIFY","ABSTAIN"))
out_groups=[]
for (rate,mechanism),group in data.groupby(["rate","mechanism"],sort=True):
    ix=group.index.to_numpy(int)
    strategies={}
    for name,aa in actions.items():
        strategies[name]=metrics(group,aa[ix])
    out_groups.append({"deletion_rate":float(rate),"mechanism":str(mechanism),
        "n_subjects":int(group.loc[group["reference_ok"],"subject_idx"].nunique()),
        "strategies":strategies})
# Binning is locked, calibration outcome diagnostic; no post-hoc model updating.
def cal_diag(group):
    valid=np.asarray(group["reference_ok"]&group["available"]&~group["alarm"])
    g=group.loc[valid]
    prob=g["miss_risk"].to_numpy(float)
    y=g["mismatch"].to_numpy(float)
    bins=np.linspace(0,1,11)
    bidx=np.minimum(np.searchsorted(bins,prob,side="right")-1,9)
    bybin=[];ece=0.
    for i in range(10):
        m=bidx==i;n=int(m.sum())
        if n:
            pred=float(prob[m].mean());obs=float(y[m].mean());ece+=n*abs(pred-obs)
        else:pred=obs=None
        bybin.append({"low":float(bins[i]),"high":float(bins[i+1]),"n":n,
                      "mean_predicted":pred,"observed_mismatch":obs})
    return {"n_eligible_negatives":len(g),"predicted":float(prob.mean()) if len(g) else None,
            "observed":float(y.mean()) if len(g) else None,
            "Brier":float(np.mean((prob-y)**2)) if len(g) else None,
            "ECE_10_bins":float(ece/max(len(g),1)),"bins":bybin}
calibration={}
for mech in ("random","spatial_cap"):
    g=data[(data["rate"]==.30)&(data["mechanism"]==mech)]
    calibration[mech]=cal_diag(g)
# Spatial heterogeneity across the 100 prespecified angular-cap masks,
# evaluated without looking at mask outcomes to select operating thresholds.
data["mask_ordinal"]=np.arange(len(data),dtype=int)//(2*len(ids))
spatial_heterogeneity={}
for rate in (.30,.45):
    g=data[(data["rate"]==rate)&(data["mechanism"]=="spatial_cap")]
    vals=[]
    for mask_id,part in g.groupby("mask_ordinal",sort=True):
        ix=part.index.to_numpy(int)
        met=metrics(part,actions["frozen_spatial_hybrid"][ix])
        vals.append({"mask_ordinal":int(mask_id),"n_lost_selected_pairs":int(part["lost_erased_pairs"].iloc[0]),
            "report_coverage":met["report_coverage"],"report_discordance":met["selective_reference_discordance"],
            "report_n":met["report_n"]})
    assert len(vals)==int(ext["test_repeats"])
    rr=[x["report_discordance"] for x in vals if x["report_discordance"] is not None]
    cc=[x["report_coverage"] for x in vals]
    spatial_heterogeneity[str(rate)]={"n_fixed_spatial_masks":len(vals),
         "minimum_report_coverage":float(min(cc)),
         "median_report_coverage":float(np.median(cc)),
         "maximum_report_discordance":float(max(rr)) if rr else None,
         "median_report_discordance":float(np.median(rr)) if rr else None,
         "by_mask":vals}

no=data[(data["rate"]==0)&(data["state"]=="EO")&data["reference_ok"]]
x=int(no["alarm"].sum());n=len(no)
ci=[float(beta.ppf(.025,x,n-x+1)) if x>0 else 0.0,
    float(beta.ppf(.975,x+1,n-x)) if x<n else 1.0]
# A single shared person bootstrap draw per context preserves pairing and dependencies.
def paired_ci(group,original_name,other_name,seed):
    eligible=np.asarray(group["reference_ok"])
    g=group.loc[eligible]
    ix=g.index.to_numpy(int)
    sub=g["subject_idx"].to_numpy(int)
    ns=len(ids)
    o=np.asarray(actions[original_name][ix]=="REPORT")
    c=np.asarray(actions[other_name][ix]=="REPORT")
    err=g["mismatch"].to_numpy(float)
    totals=np.column_stack((
        np.bincount(sub,weights=o*err,minlength=ns),
        np.bincount(sub,weights=o,minlength=ns),
        np.bincount(sub,weights=c*err,minlength=ns),
        np.bincount(sub,weights=c,minlength=ns),
        np.bincount(sub,minlength=ns)
    ))
    rng=np.random.default_rng(seed)
    dr=rng.integers(0,ns,size=(2000,ns))
    vv=totals[dr].sum(axis=1)
    risks=vv[:,0]/np.maximum(vv[:,1],1)-vv[:,2]/np.maximum(vv[:,3],1)
    covs=(vv[:,1]-vv[:,3])/np.maximum(vv[:,4],1)
    obs=totals.sum(axis=0)
    risk_delta=float(obs[0]/obs[1]-obs[2]/obs[3])
    cov_delta=float((obs[1]-obs[3])/obs[4])
    bounds=lambda a,lo,hi:[round(float(z),7) for z in np.quantile(a,[lo,hi])]
    return {"n_subjects":ns,"risk_delta_spatial_hybrid_minus_comparator":risk_delta,
            "risk_delta_97point5CI":bounds(risks,.0125,.9875),
            "coverage_delta_spatial_hybrid_minus_comparator":cov_delta,
            "coverage_delta_97point5CI":bounds(covs,.0125,.9875),
            "observed_coverage_within_1pp":abs(cov_delta)<=.01,
            "CI_below_zero":float(np.quantile(risks,.9875))<0,
            "risk_superiority_eligible_at_matched_coverage":abs(cov_delta)<=.01 and float(np.quantile(risks,.9875))<0}
primary={}
for mech,j in (("random",0),("spatial_cap",1)):
    group=data[(data["rate"]==.30)&(data["mechanism"]==mech)]
    primary[mech]={}
    for k,name in enumerate(("nonspatial_risk","margin_only","missing_fraction","random","frozen_spatial_risk")):
        primary[mech][name]=paired_ci(group,"frozen_spatial_hybrid",name,int(ext["bootstrap_seed"])+20*j+k)
# Freeze lineage and one-shot write: never rerun independent evaluation as an exploratory optimizer.
assert hashlib.sha256(EF.read_bytes()).hexdigest()==a.extension_sha
assert hashlib.sha256(R10.read_bytes()).hexdigest()==S1
assert hashlib.sha256(F.read_bytes()).hexdigest()==S2
result={"stage":"INDEPENDENT_R8_EXTENSION_B_POST_FREEZE_ONE_SHOT",
        "utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "dataset":"on005512 v1.0.0 R8","n_manifest":223,
        "n_saved_records":len(data_paths),"n_recorded_exclusions":len(err_paths),
        "n_native_insufficient":len(ineligible),"n_analyzed_subjects":len(ids),
        "study1_sha256":S1,"study2_sha256":S2,"extension_b_freeze_sha256":a.extension_sha,
        "source_protocol_sha256":ext["protocol_sha256"],
        "r8_no_fit_no_calibration_no_threshold_updates":True,
        "primary_comparisons_30pct":primary,
        "by_rate_mechanism":out_groups,
        "EO_no_loss_alert":{"n":n,"alerts":x,"fraction":float(x/n),
            "exact_binomial_95CI":ci,"met_nominal_5pct_goal":(x/n)<=.05},
        "frozen_negative_risk_calibration_30pct":calibration,
        "spatial_mask_heterogeneity":spatial_heterogeneity,
        "original_30pct_report_risk_goal_4pct":{row["mechanism"]:(row["strategies"]["frozen_spatial_hybrid"]["selective_reference_discordance"] is not None and row["strategies"]["frozen_spatial_hybrid"]["selective_reference_discordance"]<=.04) for row in out_groups if row["deletion_rate"]==.3},
        "primary_matched_coverage_criteria":"If abs coverage gap >1pp, withhold matched-coverage superiority. Two scenarios use two-sided 97.5% subject bootstrap CIs.",
        "caveats":["Full-information selected-12-pair decision is a same-recording surrogate, NOT clinical ground truth",
            "This new R8 extension was designed after observing R9; R9 is a spent holdout",
            "Both triage arms share exactly the same binary predictor; only report-subset allocation can differ",
            "A 1pp observed coverage-gap criterion is a descriptive gate, not a formal statistical equivalence test",
            "Cluster bootstrap conditional on fixed masks; masks shared across all subjects",
            "Missing electrodes simulated as random/spatial cap, not naturally measured channel failures",
            "EO is physiological not a diagnosis, and the nominal 5% EO alert goal is not guaranteed",
            "No external test-informed model refit, threshold selection or recalibration"] }
target=P/"EXTENSION_B_R8_INDEPENDENT_RESULTS.json"
assert not target.exists(),"REFUSE TO OVERWRITE R8 independent evaluation"
target.write_text(json.dumps(result,indent=2))
print("R8_EXTENSION_B_FINAL",json.dumps({"n":len(ids),"primary":primary,
    "EO_no_loss_alert":result["EO_no_loss_alert"],
    "calibration_summary":{k:{j:v[j] for j in ["n_eligible_negatives","predicted","observed","Brier","ECE_10_bins"]} for k,v in calibration.items()},
    "result_file":str(target)},indent=2),flush=True)
