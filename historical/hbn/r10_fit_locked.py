#!/usr/bin/env python3
"""Fixed R10-only fit: one-sided alpha, exact 95/95 rank, 12 disjoint pairs.
Must run only after ALL R10 records attempted. NEVER access Release 11 in this program.
Implemented against the already fixed 2026-11-12 HBN-MCWS-R10R11-v1 protocol.
"""
import json,hashlib,math,argparse,os
from pathlib import Path
import numpy as np
from scipy.stats import binom
from stream_extract_r10 import atlas, OUT, RES
CFG={
"seed_split":261112,"train_fraction":0.60,"min_pairs":4,
"n_select":12,"erasure_fraction":0.30,"random_seed":261113,"random_masks":20,
"target_alpha":0.05,"confidence_delta":0.05
}
def stable_split(ids):
    keys=[(int.from_bytes(hashlib.sha256(("HBN|261112|"+s).encode()).digest()[:8],"big"),s) for s in ids]
    ordered=[s for _,s in sorted(keys)]
    cut=round(len(ordered)*CFG["train_fraction"])
    return set(ordered[:cut]),set(ordered[cut:])
def standardize(ref):
    with np.errstate(invalid="ignore",divide="ignore"):
        mu=np.nanmean(ref,axis=0)
        sd=np.nanstd(ref,axis=0,ddof=1)
        bad=~np.isfinite(mu)|~np.isfinite(sd)|(sd<.01)
        mu[bad]=np.nan;sd[bad]=np.nan
    return mu,sd
def score(z,present,selected,g=4):
    allowed=present[...,selected]&np.isfinite(z[...,selected])
    cnt=allowed.sum(axis=-1)
    s=np.max(np.where(allowed,z[...,selected],-np.inf),axis=-1)
    return np.where(cnt>=g,s,-np.inf),cnt>=g
def tol_rank(scores):
    n=len(scores)
    scores=np.asarray(scores,float)
    if scores.ndim!=1 or np.isnan(scores).any():raise ValueError("Invalid scores")
    ranks=np.flatnonzero(binom.sf(np.arange(n),n,1-CFG["target_alpha"])<=CFG["confidence_delta"])
    k=int(ranks[0]+1) if len(ranks) else n+1
    return float(np.sort(scores)[k-1]) if k<=n else float("inf"),k
def train_objective(z,p,chosen,availability,q):
    sel=np.asarray(chosen,int)
    vals=z[:,sel]
    ok=p[:,sel]&np.isfinite(vals)
    hits=ok&(vals>q)
    robust=float(np.mean(np.minimum(hits.sum(axis=1),4)/4))
    remain=ok[:,None,:]&availability[None,:,sel]
    good=np.max(np.where(remain,vals[:,None,:],-np.inf),axis=2)>q
    rand=float(np.mean(good))
    return rand,robust
def greedy(z,p,avail,q,mode):
    chosen=[];history=[]
    possible=np.flatnonzero(np.isfinite(z).sum(axis=0)>=max(15,int(.10*len(z))))
    if len(possible)<12:raise RuntimeError("Insufficient fit features")
    for step in range(12):
        results=[]
        for j in possible:
            if int(j) in chosen:continue
            rnd,rob=train_objective(z,p,chosen+[int(j)],avail,q)
            objective=rnd if mode=="random" else .75*rob+.25*rnd
            results.append((objective,-int(j),int(j),rnd,rob))
        v=max(results)
        chosen.append(v[2])
        history.append({"step":step+1,"pair_id":v[2],"objective":v[0],
                        "random_detection_proxy":v[3],"robust_coverage_proxy":v[4]})
    return chosen,history
def fit():
    frozen=OUT/"FROZEN_BEFORE_RELEASE11.json"
    if frozen.exists():raise FileExistsError("Policy already frozen")
    man=json.loads((OUT/"r10_manifest.json").read_text())
    ids_all=list(man["subjects"])
    saved=[s for s in ids_all if (RES/(s+".json")).exists()]
    minimum=max(300,int(np.ceil(.90*len(ids_all))))
    if len(saved)<minimum:
        raise RuntimeError("Insufficient R10 processed: "+str(len(saved))+"/"+str(len(ids_all))+"; require "+str(minimum))
    names,pairs=atlas()
    atlas_saved=json.loads((OUT/"atlas.json").read_text())
    assert atlas_saved["pair_indices"]==[list(x) for x in pairs]
    ids=[];eo=[];ec=[];qual=[]
    for s in ids_all:
        f=RES/(s+".json")
        if not f.exists():continue
        obj=json.loads(f.read_text())
        if obj["subject"]!=s or obj["source_dataset"]!="on005515 v1.0.0":
            raise RuntimeError("Provenance mismatch")
        ids.append(s)
        eo.append([np.nan if v is None else v for v in obj["feature"]["open"]])
        ec.append([np.nan if v is None else v for v in obj["feature"]["closed"]])
        qual.append(obj["n_valid_both"])
    eo=np.asarray(eo,float);ec=np.asarray(ec,float)
    train,cal=stable_split(ids)
    ti=np.asarray([s in train for s in ids]);ci=np.asarray([s in cal for s in ids])
    if ti.sum()<50 or ci.sum()<120:raise RuntimeError("Cal split insufficient")
    mu,sd=standardize(eo[ti])
    zop=(eo-mu)/sd;zcl=(ec-mu)/sd
    nvalid=np.isfinite(zop[ti]).sum(axis=1)
    rawmax=np.max(np.where(np.isfinite(zop[ti]),zop[ti],-np.inf),axis=1)
    usable=rawmax[nvalid>=4]
    if len(usable)<50:raise RuntimeError("Too few sufficiently observed R10 training reports")
    qproxy=float(np.quantile(usable,.95,method="higher"))
    rng=np.random.default_rng(CFG["random_seed"])
    masks=[rng.choice(128,size=round(128*CFG["erasure_fraction"]),replace=False).tolist() for _ in range(20)]
    availability=np.asarray([[a not in set(d) and b not in set(d) for a,b in pairs] for d in masks],bool)
    selected={};hist={};calib={}
    for mode in ("random","certificate"):
        selected[mode],hist[mode]=greedy(zcl[ti],np.isfinite(zcl[ti]),availability,qproxy,mode)
        all_cal_scores=score(zop[ci],np.isfinite(zop[ci]),selected[mode])[0]
        cutoff,rank=tol_rank(all_cal_scores)
        calib[mode]={"threshold":cutoff,"rank":rank,"n":int(ci.sum())}
    manifest_hash=hashlib.sha256((OUT/"r10_manifest.json").read_bytes()).hexdigest()
    data_hash=hashlib.sha256("".join(
        hashlib.sha256((RES/(s+".json")).read_bytes()).hexdigest() for s in ids).encode()).hexdigest()
    output={"cohort":"on005515","validation_cohort":"on005516","stage":"FROZEN BEFORE RELEASE 11",
            "config":CFG,"reference_protocol_id":"HBN-MCWS-R10R11-v1-2026-11-12",
            "r10_manifest_sha256":manifest_hash,"r10_feature_concat_sha256":data_hash,
            "n_manifest":len(ids_all),"n_feature_records":len(ids),"n_train":int(ti.sum()),
            "n_calibration":int(ci.sum()),"mean_paired_valid_edges":float(np.mean(qual)),
            "excluded_manifest_ids":[s for s in ids_all if s not in set(ids)],
            "train_ids":sorted(train),"cal_ids":sorted(cal),"atlas":atlas_saved,"mu":mu.tolist(),
            "sd":sd.tolist(),"selected":selected,"traces":hist,"q_proxy_training_only":qproxy,
            "calibration":calib,"no_release11_access":True}
    tmp=frozen.with_suffix(".part")
    tmp.write_text(json.dumps(output,indent=2,allow_nan=True))
    os.replace(tmp,frozen)
    print(json.dumps({"state":"FROZEN","n":len(ids),"train":int(ti.sum()),"calibration":int(ci.sum()),
          "selected":selected,"cutoffs":calib,"n_missing_files":len(ids_all)-len(ids)},indent=2))
if __name__=="__main__":fit()
