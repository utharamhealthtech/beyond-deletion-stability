#!/usr/bin/env python3
"""Select both policies using only HBN Release 10; freeze before R11 access."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from hbn_core import ROOT,CFG,atlas,stable_split,standardized,zscore,policy_scores,tolerance_threshold,random_masks


def training_objectives(z_ec,pres_ec,chosen,mask_avail,q_proxy,b=3):
    """Same frozen feature dictionary for both alternatives.

    `mask_avail` shape (random masks, candidate edges), applied to every person.
    Certificate objective is the sufficient/exact margin for disjoint pairs;
    capped witness count gives a non-flat optimization surrogate.
    """
    a=np.asarray(chosen,int)
    vals=z_ec[:,a]
    ok=pres_ec[:,a]&np.isfinite(vals)
    pos=ok&(vals>q_proxy)
    count=pos.sum(axis=1)
    robust=float(np.mean(np.minimum(count,b+1)/(b+1)))
    # N_subject x Nmask x Nselected, vectorized averaging per subject then mask.
    remains=ok[:,None,:]&mask_avail[None,:,a]
    maxval=np.max(np.where(remains,vals[:,None,:],-np.inf),axis=2)
    rand=float((maxval>q_proxy).mean())
    return rand,robust


def select_edges(z_ec,p_ec,mask_avail,q,K,mode):
    chosen=[];trace=[]
    valid=np.isfinite(z_ec).sum(axis=0)>=max(15,int(.10*len(z_ec)))
    choices=np.flatnonzero(valid)
    if len(choices)<K:raise ValueError(f'Only {len(choices)} candidate features; need {K}')
    for step in range(K):
        scores=[]
        for j in choices:
            if int(j) in chosen:continue
            rand,robust=training_objectives(z_ec,p_ec,chosen+[int(j)],mask_avail,q)
            value=(rand if mode=='random' else .75*robust+.25*rand)
            scores.append((value,-int(j),int(j),rand,robust))
        best=max(scores)
        chosen.append(best[2]);trace.append({'step':step+1,'pair_id':best[2],
            'objective':best[0],'random_detection_proxy':best[3],
            'robust_coverage_proxy':best[4]})
    return chosen,trace


def fit(path:Path):
    data=np.load(path,allow_pickle=False)
    if str(data['dataset'])!='on005515':raise ValueError('Development must use HBN release 10 (on005515)')
    names,xyz,pairs=atlas()
    assert np.array_equal(data['pair_indices'],np.asarray(pairs))
    ids=list(map(str,data['ids']));train,cal=stable_split(ids,CFG['participant_split_seed'],CFG['development_train_fraction'])
    ti=np.asarray([i in train for i in ids]);ci=np.asarray([i in cal for i in ids])
    if ti.sum()<50 or ci.sum()<120:raise ValueError(f'Insufficient participants: train={ti.sum()}, cal={ci.sum()}')
    eo=data['eye_open'];ec=data['eye_closed']
    mu,sd=standardized(eo[ti]);zop=zscore(eo,mu,sd);zcl=zscore(ec,mu,sd)
    # Provisional threshold for *selection only* from training reference EO.
    nvalid=np.isfinite(zop[ti]).sum(axis=1)
    rawtrainmax=np.max(np.where(np.isfinite(zop[ti]),zop[ti],-np.inf),axis=1)
    usable=rawtrainmax[nvalid>=CFG['minimum_observed_pairs']]
    if len(usable)<50:raise ValueError('No sufficiently numerous training reference reports')
    q_proxy=float(np.quantile(usable,.95,method='higher'))
    mlist=random_masks(k=int(round(128*CFG['random_erasure_fraction'])),replicates=CFG['random_mask_replicates'])
    mask_avail=np.asarray([[int(a) not in set(m) and int(b) not in set(m) for a,b in pairs] for m in mlist],bool)
    p_ec=np.isfinite(zcl[ti])
    chosen={};traces={}
    for mode in ('random','certificate'):
        chosen[mode],traces[mode]=select_edges(zcl[ti],p_ec,mask_avail,q_proxy,CFG['selected_pairs'],mode)
    calibration={}
    for mode in ('random','certificate'):
        cut,k=tolerance_threshold(policy_scores(zop[ci],np.isfinite(zop[ci]),chosen[mode],CFG['minimum_observed_pairs'])[0],
                                  alpha=CFG['calibration']['alpha'],delta=CFG['calibration']['delta'])
        calibration[mode]={'threshold':float(cut),'rank':int(k),'n':int(ci.sum())}
    res={'protocol_sha256':hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),
         'development_source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
         'cohort':'on005515','development_train_n':int(ti.sum()),'development_cal_n':int(ci.sum()),
         'split_train_ids':sorted(train),'split_cal_ids':sorted(cal),
         'mu':mu.tolist(),'sd':sd.tolist(),'selected':chosen,'traces':traces,
         'q_proxy_training_only':q_proxy,'calibration':calibration,
         'frozen_before_external_evaluation':True,
         'note':'No release 11 signal or labels accessed during model selection and calibration'}
    p=ROOT/'results'/'frozen_policies.json'
    if p.exists():raise FileExistsError('Frozen policies already exist; refusing silent overwrite. Archive them explicitly first.')
    p.write_text(json.dumps(res,indent=2,allow_nan=True))
    print(f'Frozen {p}\nTrain n={ti.sum()} cal n={ci.sum()}\nSelected pairs={chosen}\nCutoffs={calibration}')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--r10-features',required=True,type=Path)
    a=ap.parse_args();fit(a.r10_features)
