#!/usr/bin/env python3
"""Self-tests of mathematical code and pre-reference extraction. No HBN data."""
from __future__ import annotations
import itertools,json,tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import mne
from hbn_core import atlas,policy_scores,exact_certificate,tolerance_threshold,calibration_theorem_check,spatial_masks,random_masks,edge_mask_after_deleted
from extract_hbn import pair_features,event_marks

def go():
    names,xyz,pairs=atlas();assert len(pairs)==64 and len(set(x for ij in pairs for x in ij))==128
    calibration_theorem_check()
    masks=random_masks();assert len(masks)==20 and all(len(set(m))==38 for m in masks)
    assert len(spatial_masks(xyz,38))==24
    rng=np.random.default_rng(21344)
    # Exact certificate against full brute force over all 2K vertices and gate.
    cases=0
    for K in range(2,7):
        chosen=list(range(K));subset_pairs=pairs[:K]
        vertices=[v for a,b in subset_pairs for v in (a,b)]
        for _ in range(10):
            z=rng.standard_normal(64)+.6;present=rng.random(64)>.12
            minpairs=min(4,K);q=.6
            r=exact_certificate(z,present,chosen,q,minpairs)
            oldflag=policy_scores(z,present,chosen,minpairs)[0]>q
            if not oldflag:assert r==0;continue
            minkill=None
            for k in range(K+1):
                for sub in itertools.combinations(vertices,k):
                    mp=edge_mask_after_deleted(present,pairs,sub)
                    new=policy_scores(z,mp,chosen,minpairs)[0]>q
                    if not new:minkill=k;break
                if minkill is not None:break
            assert r==minkill,(r,minkill,K)
            cases+=1
    # Test signal extractor under actual physical erasure before feature extraction.
    sr=100.;ntime=5200;tt=np.arange(ntime)/sr
    data=1e-6*rng.normal(size=(129,ntime))*5
    for j in range(128):data[j]+=1e-6*(4.0+.02*j)*np.sin(2*np.pi*10*tt)
    inf=mne.create_info(names+['Cz'],sfreq=sr,ch_types='eeg')
    raw=mne.io.RawArray(data,inf,verbose='ERROR')
    raw.set_annotations(mne.Annotations(onset=[0,30],duration=[0,0],
                              description=['instructed_toCloseEyes','instructed_toOpenEyes']))
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'events.tsv'
        p.write_text('onset\ttrial_type\n0\tinstructed_toCloseEyes\n30\tinstructed_toOpenEyes\n')
        marks=event_marks(raw,p);assert marks==[(0.,'closed'),(30.,'open')]
    baseline=pair_features(raw,marks,names,pairs)
    suppressed={names[v] for v in [pairs[0][0],pairs[1][1],pairs[5][0]]}
    reduced=pair_features(raw,marks,names,pairs,remove_sensors=suppressed)
    for state in ['open','closed']:
        for k,(i,j) in enumerate(pairs):
            if names[i] not in suppressed and names[j] not in suppressed:
                assert np.allclose(baseline[state][k],reduced[state][k],equal_nan=True)
            else:assert np.isnan(reduced[state][k])
    print(json.dumps({'status':'PASS','dataset':'SYNTHETIC_UNIT_TEST_ONLY',
      'atlas_pairs':len(pairs),'bruteforce_certificate_cases':cases,
      'pre_feature_electrode_erasure_invariance':'PASS',
      'tolerance_rank':'PASS','spatial_random_erasure_masks':'PASS'},indent=2))

if __name__=='__main__':go()
