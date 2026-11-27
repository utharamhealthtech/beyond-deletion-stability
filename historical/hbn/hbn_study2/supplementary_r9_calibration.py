#!/usr/bin/env python3
"""Descriptive, fixed-bin frozen-score calibration diagnostics. NO R9 fitting/tuning."""
import json,hashlib,ast,datetime
from pathlib import Path
import numpy as np
import mne
from scipy.special import expit
R=Path("hbn_study2")
S2="788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
R10="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
assert hashlib.sha256(Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json").read_bytes()).hexdigest()==R10
assert hashlib.sha256((R/"STUDY2_FROZEN_BEFORE_R9.json").read_bytes()).hexdigest()==S2
assert (R/"R9_INDEPENDENT_EVALUATION_RESULTS.json").exists(),"Run primary first"
assert not (R/"R9_SUPPLEMENTARY_CALIBRATION.json").exists(),"No overwrite"
freeze=json.loads((R/"STUDY2_FROZEN_BEFORE_R9.json").read_text())
primary=json.loads((R/"R9_INDEPENDENT_EVALUATION_RESULTS.json").read_text())
assert primary["stage"]=="INDEPENDENT_R9_STUDY2_FROZEN_POLICY_EVALUATION" and primary["study2_freeze_sha256"]==S2
src=R/"study2_crossfit_v02.py"
assert hashlib.sha256(src.read_bytes()).hexdigest()==freeze["study2_source_sha256"]
needed={"masks","load_rows","xcols","add_risk","action"}
tree=ast.parse(src.read_text()); defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in needed]
assert {n.name for n in defs}==needed
pairs=np.asarray(json.loads(Path("hbn_r10_stream/atlas.json").read_text())["pair_indices"],int)
coords=np.array([mne.channels.make_standard_montage("GSN-HydroCel-129").get_positions()["ch_pos"]["E"+str(i)] for i in range(1,129)])
coords/=np.linalg.norm(coords,axis=1,keepdims=True)
mid=coords[pairs].mean(axis=1);mid/=np.linalg.norm(mid,axis=1,keepdims=True)
exec(compile(ast.Module(body=defs,type_ignores=[]),str(src),"exec"),globals(),globals())
manifest=json.loads((R/"r9_holdout_manifest.json").read_text())["subjects"]
paths=sorted((R/"r9_participants").glob("sub-*.json"))
errors=list((R/"r9_failures").glob("sub-*.json"))
assert len(paths)+len(errors)==269
ids=[];eo=[];ec=[]
for path in paths:
 d=json.loads(path.read_text())
 assert d["subject"]==path.stem and path.stem in manifest
 assert d["source_dataset"]=="on005514 v1.0.0" and d["study2_frozen_sha256"]==S2
 if d["n_valid_both"]<4: continue
 ids.append(path.stem)
 eo.append([np.nan if x is None else float(x) for x in d["feature"]["open"]])
 ec.append([np.nan if x is None else float(x) for x in d["feature"]["closed"]])
assert len(ids)==primary["n_eligible_feature_subjects"]
mu=np.asarray(freeze["mu"]);sd=np.asarray(freeze["sd"])
with np.errstate(invalid="ignore",divide="ignore"):
 zo=(np.asarray(eo)-mu)/sd;zc=(np.asarray(ec)-mu)/sd
class FrozenRisk:
 def __init__(self,coef,intercept):self.coef=np.asarray(coef);self.intercept=float(intercept)
 def predict_proba(self,X):
  y=expit(np.asarray(X)@self.coef+self.intercept)
  return np.column_stack((1-y,y))
model=FrozenRisk(freeze["risk_coefficients"],freeze["risk_intercept"])
d=add_risk(load_rows(np.arange(len(ids)),zo,zc,np.asarray(freeze["selected_pair_ids"],int),float(freeze["EO_threshold"]),int(freeze["test_mask_seed"]),int(freeze["test_mask_repeats"])),model)
d["action"]=action(d,float(freeze["report_hybrid_tau"]))
d=d[(d["available"]) & (d["reference_ok"]) & (~d["alarm"])].copy()
assert len(d)>0
edges=np.linspace(0,1,11)
def summarise(group):
 p=np.asarray(group["miss_risk"],float);y=np.asarray(group["mismatch"],float)
 assert len(p)==len(y) and np.isfinite(p).all() and ((p>=0)&(p<=1)).all()
 bins=np.minimum(np.floor(p*10).astype(int),9)
 cells=[{"bin":int(k),"low":float(edges[k]),"high":float(edges[k+1]),"n":int((bins==k).sum()),
  "predicted_mean":float(p[bins==k].mean()) if (bins==k).any() else None,
  "observed_rate":float(y[bins==k].mean()) if (bins==k).any() else None} for k in range(10)]
 ece=sum(c["n"]*abs(c["predicted_mean"]-c["observed_rate"]) for c in cells if c["n"])/len(p)
 return {"n_rows":len(group),"n_subjects":int(group["subject_idx"].nunique()),"mean_estimated":float(p.mean()),
 "observed_disagreement":float(y.mean()),"absolute_gap":float(abs(p.mean()-y.mean())),
 "brier_score":float(np.mean((p-y)**2)),"ece_10_equal_width":float(ece),"bins":cells}
res={}
for (rate,mechanism),group in d.groupby(["rate","mechanism"]):
 res[str(rate)+":"+mechanism]=summarise(group)
out={"stage":"POST_PRIMARY_FROZEN_R9_CALIBRATION_DIAGNOSTICS","analysis_character":"secondary_descriptive_not_confirmatory",
 "n_eligible":len(ids),"study1_sha256":R10,"study2_sha256":S2,
 "risk_endpoint":"surrogate unmasked-vs-masked disagreement among available negative calls",
 "fixed_bin_edges":edges.tolist(),"by_rate_and_mechanism":res,
 "limitation":"No R9 refitting. Repeated masks correlate within subject. Calibration on surrogate reference, not psychiatric diagnosis. ECE is sample-size-sensitive.",
 "utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
assert hashlib.sha256((R/"STUDY2_FROZEN_BEFORE_R9.json").read_bytes()).hexdigest()==S2
(R/"R9_SUPPLEMENTARY_CALIBRATION.json").write_text(json.dumps(out,indent=2))
print(json.dumps({"n_eligible":len(ids),"metrics":{k:{z:v[z] for z in ("n_rows","n_subjects","observed_disagreement","mean_estimated","brier_score","ece_10_equal_width")} for k,v in res.items()}},indent=2))
