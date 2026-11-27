"""Pre-specified HBN reference-invariant edge atlas, scores and exact certificates.

Every edge witness is computed from a fixed pairwise voltage difference, so
removing *other* electrodes before the extraction leaves the pair signal
unchanged. The property does not cover hardware reference changes, source
reconstruction, adaptive ICA, global artifact gates or arbitrary pipeline edits.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import numpy as np
from scipy.stats import binom

ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/'protocol.json').read_text())


def atlas() -> tuple[list[str],np.ndarray,list[tuple[int,int]]]:
    import mne
    montage=mne.channels.make_standard_montage('GSN-HydroCel-129')
    names=[f'E{i}' for i in range(1,129)]
    p=montage.get_positions()['ch_pos']
    xyz=np.array([p[n] for n in names]);xyz/=np.linalg.norm(xyz,axis=1,keepdims=True)
    angle=np.arccos(np.clip(xyz@xyz.T,-1,1))
    pairs=[];free=set(range(128))
    # Sort all candidate undirected edges by angular length, resolving ties lexically.
    allpairs=sorted((round(float(angle[i,j]),12),i,j) for i in range(128) for j in range(i+1,128))
    for _,i,j in allpairs:
        if i in free and j in free:
            pairs.append((i,j));free.remove(i);free.remove(j)
            if not free:break
    if free or len(pairs)!=64 or len(set(x for a,b in pairs for x in [a,b]))!=128:
        raise AssertionError('Atlas did not produce exactly 64 disjoint pairs')
    return names,xyz,pairs


def tolerance_threshold(scores, alpha=.05,delta=.05):
    scores=np.asarray(scores,float)
    if np.isnan(scores).any() or scores.ndim!=1: raise ValueError('Invalid calibration scores')
    n=len(scores)
    if n==0:raise ValueError('No calibration cases')
    ranks=np.flatnonzero(binom.sf(np.arange(n),n,1-alpha)<=delta)
    k=int(ranks[0]+1) if len(ranks) else n+1
    return (float(np.sort(scores)[k-1]) if k<=n else float('inf')), k


def stable_split(ids, seed=261112, train_fraction=.60):
    # ID-specific deterministic group split; independent of file order.
    # The split does not depend on labels, EEG content or demographics.
    ranks=[]
    for id_ in ids:
        b=hashlib.sha256(f'HBN|{seed}|{id_}'.encode()).digest()
        ranks.append((int.from_bytes(b[:8],'big'),str(id_)))
    ordered=[ident for _,ident in sorted(ranks)]
    cut=int(round(len(ordered)*train_fraction))
    return set(ordered[:cut]),set(ordered[cut:])


def standardized(train_eo):
    X=np.asarray(train_eo,float)
    mu=np.nanmean(X,axis=0)
    sd=np.nanstd(X,axis=0,ddof=1)
    bad=(~np.isfinite(mu))|(~np.isfinite(sd))|(sd<.01)
    # Unfittable feature remains unavailable for all downstream evaluation.
    mu[bad]=np.nan;sd[bad]=np.nan
    return mu,sd


def zscore(X,mu,sd):return (np.asarray(X,float)-mu)/sd


def edge_mask_after_deleted(edge_present,pairs,deleted_channels):
    present=np.asarray(edge_present,bool).copy()
    deleted=set(int(x) for x in deleted_channels)
    return present & np.asarray([i not in deleted and j not in deleted for i,j in pairs])


def policy_scores(z,edge_present,chosen,min_pairs=4):
    z=np.asarray(z,float);edge_present=np.asarray(edge_present,bool)
    ind=np.asarray(chosen,dtype=int)
    allowed=edge_present[...,ind]&np.isfinite(z[...,ind])
    count=allowed.sum(axis=-1)
    scores=np.max(np.where(allowed,z[...,ind],-np.inf),axis=-1)
    scores=np.where(count>=min_pairs,scores,-np.inf)
    return scores,count>=min_pairs


def exact_certificate(z,edge_present,chosen,q,min_pairs=4):
    """Smallest further vertex deletion that turns a positive alert off.

    Correct because chosen edges are *pairwise vertex-disjoint*. A deletion can
    suppress at most one active witness and at most one available edge. To
    suppress the alert you either hit all positive witness edges or drop below
    the minimum-pairs assessment gate. An unflagged case has radius 0.
    """
    chosen=np.asarray(chosen,dtype=int);p=np.asarray(edge_present,bool)[chosen]
    s=np.asarray(z,float)[chosen];ok=p&np.isfinite(s)
    n=int(ok.sum())
    if n<min_pairs:return 0
    active=int(np.sum(ok & (s>q)))
    if active==0:return 0
    return int(min(active,n-min_pairs+1))


def spatial_masks(xyz,k,centers=24):
    # Fixed atlas, not informed by participant or trial.
    idx=np.unique(np.round(np.linspace(0,127,centers)).astype(int))
    cosine=np.clip(xyz@xyz.T,-1,1)
    return [np.argsort(-cosine[i],kind='stable')[:k].tolist() for i in idx]


def random_masks(nch=128,k=38,replicates=20,seed=261113):
    rng=np.random.default_rng(seed)
    return [rng.choice(nch,size=k,replace=False).tolist() for _ in range(replicates)]


def assess(z,present,chosen,q,pairs,drop_masks,min_pairs=4):
    flags=[];covers=[]
    for rm in drop_masks:
        p=edge_mask_after_deleted(present,pairs,rm)
        s,a=policy_scores(z,p,chosen,min_pairs=min_pairs)
        flags.append(bool(s>q));covers.append(bool(a))
    return np.asarray(flags,bool),np.asarray(covers,bool)


def calibration_theorem_check():
    # Finite-sample tolerance rank from exact binomial tail, not asymptotic normal approximation.
    for n in [60,79,120,199,220,400]:
        q,k=tolerance_threshold(np.arange(n,dtype=float))
        if np.isfinite(q):
            assert binom.sf(k-1,n,.95)<=.05+1e-13
            if k>1:assert binom.sf(k-2,n,.95)>.05-1e-13
