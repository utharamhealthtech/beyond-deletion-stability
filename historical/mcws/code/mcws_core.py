"""Mask-Closed Witness Scoring (MCWS) for incomplete EEG reference reports.

Mathematical property: every witness is a *fixed* function of a fixed support G;
only supports fully observed under the current mask are eligible. Hence
S_{O'} <= S_O whenever O' subset O and retained measurements unchanged.
A report-level minimum-channel gate can only remove alerts.

This property DOES NOT cover re-referencing, feature re-estimation, imputation,
changed thresholds, calibration population shifts, or conditional-on-assessed risk.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy.stats import binom
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
import mne

METHODS=('global_max','alpha_max','alpha_local3','mcws_general','mcws_alpha_priority','mcws_morphology','alpha_morphology','mcws_morph_floor075','mcws_morph_floor100','mcws_multifamily','mcws_multifamily_plus')


def tolerance_threshold(scores: np.ndarray,alpha=.05,delta=.05):
    s=np.asarray(scores,float)
    assert s.ndim==1 and not np.isnan(s).any()
    n=len(s)
    kchoices=np.flatnonzero(binom.sf(np.arange(n),n,1-alpha)<=delta)
    k=int(kchoices[0]+1) if len(kchoices) else n+1
    return (float(np.sort(s)[k-1]) if k<=n else float('inf')),k


def ordinary_threshold(scores: np.ndarray,alpha=.05):
    s=np.asarray(scores,float);n=len(s)
    k=int(np.ceil((n+1)*(1-alpha)-1e-12))
    return (float(np.sort(s)[k-1]) if k<=n else float('inf')),k


def scalp_groups(channel_names,k):
    names=[str(s) for s in channel_names]
    positions=mne.channels.make_standard_montage('standard_1005').get_positions()['ch_pos']
    pos=np.asarray([positions.get(n if n!='FCZ' else 'FCz') for n in names])
    if pos.shape!=(len(names),3) or not np.isfinite(pos).all():
        raise ValueError('Unrecognized electrode name in standard_1005 montage')
    pos=pos/np.linalg.norm(pos,axis=1,keepdims=True)
    angles=np.arccos(np.clip(pos@pos.T,-1,1))
    # The atlas/geometry is fixed in advance of reference/evaluation data.
    idx=np.argsort(angles,axis=1,kind='stable')[:,:k]
    return tuple(sorted(set(tuple(sorted(int(j) for j in row)) for row in idx)))


@dataclass(frozen=True)
class MCWSModel:
    channel_names: tuple
    location: np.ndarray
    covariance: np.ndarray
    minimum_channels: int

    def __post_init__(self):
        c=len(self.channel_names)
        assert len(self.location)==3*c and self.covariance.shape==(3*c,3*c)
        object.__setattr__(self,'groups3',scalp_groups(self.channel_names,3))
        object.__setattr__(self,'groups5',scalp_groups(self.channel_names,5))
        C=self.covariance[2::3,2::3]
        pair=[]
        for i,label in enumerate(self.channel_names):
            text=str(label);num=text[-1:]
            if num.isdigit() and int(num)%2==1:
                homolog=text[:-1]+str(int(num)+1)
                if homolog in self.channel_names:pair.append((i,self.channel_names.index(homolog)))
        pairs=tuple(pair)
        object.__setattr__(self,'homolog_pairs',pairs)
        hsd=np.asarray([np.sqrt(C[i,i]+C[j,j]-2*C[i,j]) for i,j in pairs])
        if len(pairs):assert np.all(hsd>0)
        object.__setattr__(self,'homolog_std',hsd)
        for k in [3,5]:
            arr=np.asarray(getattr(self,f'groups{k}'),dtype=int)
            variances=np.asarray([float(C[np.ix_(g,g)].sum()) for g in arr])
            assert np.all(variances>0)
            object.__setattr__(self,f'indices{k}',arr)
            object.__setattr__(self,f'std{k}',np.sqrt(variances))

    @property
    def channels(self): return len(self.channel_names)

    def components(self,z,m):
        """z: (N,T,3*C) or (N,3*C); m: (N,C). Return (N,T) components."""
        zz=np.asarray(z,dtype=float)
        if zz.ndim==2:zz=zz[:,None,:]
        m=np.asarray(m,dtype=bool)
        n,t,p=zz.shape;c=self.channels
        assert p==3*c and m.shape==(n,c)
        assert np.isfinite(zz[np.broadcast_to(np.repeat(m,3,axis=1)[:,None,:],zz.shape)]).all()
        x=np.nan_to_num(zz,nan=0.0)
        out={}
        for f,name in [(0,'exponent'),(1,'offset'),(2,'alpha')]:
            out[name]=np.max(np.where(m[:,None,:],np.abs(x[:,:,f::3]),-np.inf),axis=2)
        alpha=x[:,:,2::3]-self.location[2::3][None,None,:]
        for k in [3,5]:
            indices=getattr(self,f'indices{k}');std=getattr(self,f'std{k}')
            pooled=np.abs(np.sum(alpha[:,:,indices],axis=3)/std[None,None,:])
            allowed=np.all(m[:,indices],axis=2)
            out[f'local{k}']=np.max(np.where(allowed[:,None,:],pooled,-np.inf),axis=2)
            # Parallel pooled scores for the two aperiodic families.
            for fi,fname in [(0,'exponent'),(1,'offset')]:
                cov=self.covariance[fi::3,fi::3]
                sig=np.sqrt(np.asarray([cov[np.ix_(g,g)].sum() for g in indices]))
                v=x[:,:,fi::3]-self.location[fi::3][None,None,:]
                grp=np.abs(np.sum(v[:,:,indices],axis=3)/sig[None,None,:])
                out[f'{fname}_local{k}']=np.max(np.where(allowed[:,None,:],grp,-np.inf),axis=2)
        if len(self.homolog_pairs):
            pp=np.asarray(self.homolog_pairs,int)
            left,right=pp[:,0],pp[:,1]
            contrast=(alpha[:,:,left]-alpha[:,:,right])/self.homolog_std[None,None,:]
            allowed=m[:,left]&m[:,right]
            out['contrasts']=np.max(np.where(allowed[:,None,:],np.abs(contrast),-np.inf),axis=2)
            for floor,tag in [(0.75,'contrast075'),(1.0,'contrast100')]:
                contrast=(alpha[:,:,left]-alpha[:,:,right])/np.maximum(self.homolog_std,floor)[None,None,:]
                out[tag]=np.max(np.where(allowed[:,None,:],np.abs(contrast),-np.inf),axis=2)
            for fi,fname in [(0,'exponent'),(1,'offset')]:
                cov=self.covariance[fi::3,fi::3]
                pairvar=np.asarray([cov[i,i]+cov[j,j]-2*cov[i,j] for i,j in self.homolog_pairs])
                sig=np.sqrt(np.maximum(pairvar,.75**2))
                v=x[:,:,fi::3]-self.location[fi::3][None,None,:]
                contrast=(v[:,:,left]-v[:,:,right])/sig[None,None,:]
                out[f'{fname}_contrast075']=np.max(np.where(allowed[:,None,:],np.abs(contrast),-np.inf),axis=2)
        else:
            for tag in ['contrasts','contrast075','contrast100','exponent_contrast075','offset_contrast075']:out[tag]=np.full((n,t),-np.inf)
        return out

    def scores(self,z,m):
        c=self.components(z,m)
        mx=np.maximum.reduce([c['exponent'],c['offset'],c['alpha']])
        a=np.maximum.reduce([c['alpha'],c['local3'],c['local5']])
        groups={'global_max':mx,'alpha_max':c['alpha'],'alpha_local3':c['local3'],
                'mcws_general':np.maximum(mx,np.maximum(c['local3'],c['local5'])),
                'mcws_alpha_priority':np.maximum.reduce([.5*c['exponent'],.5*c['offset'],c['alpha'],c['local3'],c['local5']]),
                'mcws_morphology':np.maximum.reduce([.5*c['exponent'],.5*c['offset'],c['alpha'],c['local3'],c['local5'],c['contrasts']]),
                'alpha_morphology':np.maximum.reduce([c['alpha'],c['local3'],c['local5'],c['contrasts']]),
                'mcws_morph_floor075':np.maximum.reduce([.5*c['exponent'],.5*c['offset'],c['alpha'],c['local3'],c['local5'],c['contrast075']]),
                'mcws_morph_floor100':np.maximum.reduce([.5*c['exponent'],.5*c['offset'],c['alpha'],c['local3'],c['local5'],c['contrast100']]),
                'mcws_multifamily':np.maximum.reduce([.5*c['exponent'],.5*c['offset'],c['alpha'],c['local3'],c['local5'],c['contrast075'],
                    c['exponent_local3'],c['exponent_local5'],c['offset_local3'],c['offset_local5']]),
                'mcws_multifamily_plus':np.maximum.reduce([.5*c['exponent'],.5*c['offset'],c['alpha'],c['local3'],c['local5'],c['contrast075'],
                    c['exponent_local3'],c['exponent_local5'],c['offset_local3'],c['offset_local5'],c['exponent_contrast075'],c['offset_contrast075']])}
        assessed=np.asarray(m,dtype=bool).sum(axis=1)>=self.minimum_channels
        # Where report cannot be assessed, no score may be flagged.
        for key in groups:groups[key]=np.where(assessed[:,None],groups[key],-np.inf)
        return groups,assessed

    def active_supports(self,z,m,q,variant='mcws_alpha_priority'):
        """Exact currently positive witness supports for a 1-person vector."""
        assert variant in ('mcws_alpha_priority','mcws_general','mcws_morphology','alpha_morphology','mcws_morph_floor075','mcws_morph_floor100','mcws_multifamily','mcws_multifamily_plus')
        z=np.asarray(z,float);m=np.asarray(m,bool);c=self.channels
        assert len(z)==3*c and len(m)==c
        if m.sum()<self.minimum_channels:return []
        base=np.nan_to_num(z,nan=0)
        headw=(0.,0.,1.) if variant=='alpha_morphology' else ((.5,.5,1.) if variant in ('mcws_alpha_priority','mcws_morphology','mcws_morph_floor075','mcws_morph_floor100','mcws_multifamily','mcws_multifamily_plus') else (1.,1.,1.))
        s=[]
        for ch in np.flatnonzero(m):
            if any(headw[f]*abs(base[3*ch+f])>q for f in range(3)):
                s.append((int(ch),))
        alpha=base[2::3]-self.location[2::3]
        for k in (3,5):
            for g,std in zip(getattr(self,f'groups{k}'),getattr(self,f'std{k}')):
                if all(m[j] for j in g) and abs(np.sum(alpha[list(g)])/std)>q:s.append(g)
        if variant in ('mcws_morphology','alpha_morphology','mcws_morph_floor075','mcws_morph_floor100','mcws_multifamily','mcws_multifamily_plus'):
            floor=0.75 if variant=='mcws_morph_floor075' else (1.0 if variant=='mcws_morph_floor100' else 0.)
            for (i,j),std in zip(self.homolog_pairs,self.homolog_std):
                if m[i] and m[j] and abs((alpha[i]-alpha[j])/max(std,floor))>q:s.append((i,j))
        if variant in ('mcws_multifamily','mcws_multifamily_plus'):
            for k in [3,5]:
                for g in getattr(self,f'groups{k}'):
                    if not all(m[j] for j in g):continue
                    for fi in (0,1):
                        c=self.covariance[fi::3,fi::3]
                        vec=base[fi::3]-self.location[fi::3]
                        sig=np.sqrt(c[np.ix_(g,g)].sum())
                        if abs(np.sum(vec[list(g)])/sig)>q:s.append(g)
            if variant=='mcws_multifamily_plus':
                for fi in (0,1):
                    vec=base[fi::3]-self.location[fi::3]
                    cov=self.covariance[fi::3,fi::3]
                    for i,j in self.homolog_pairs:
                        sig=np.sqrt(max(cov[i,i]+cov[j,j]-2*cov[i,j],.75**2))
                        if m[i] and m[j] and abs((vec[i]-vec[j])/sig)>q:s.append((i,j))
        return sorted(set(s))


def certificate_exact(supports,observed,min_observed):
    """Minimum extra electrode deletions that suppress ALL active witnesses or fail gate.

    Returns (min deletions, hitting-set count, gate count). For an unflagged
    report minimum=0. The hitting-set optimization is a 0-1 covering problem;
    exact MILP solves provide a checkable certificate, not a statistical CI.
    """
    obs=np.asarray(observed,bool)
    if not supports:return (0,0,max(0,int(obs.sum())-min_observed+1))
    active=np.flatnonzero(obs);lookup={int(ch):j for j,ch in enumerate(active)}
    A=lil_matrix((len(supports),len(active)),dtype=float)
    for i,g in enumerate(supports):
        for ch in g:A[i,lookup[int(ch)]]=1
    res=milp(np.ones(len(active)),integrality=np.ones(len(active)),bounds=Bounds(0,1),
             constraints=LinearConstraint(A.tocsr(),np.ones(len(supports)),np.full(len(supports),np.inf)),
             options={'time_limit':5.})
    if not res.success:raise RuntimeError(f'hitting set optimization failed {res.message}')
    hitting=int(round(res.fun));gate=int(obs.sum())-min_observed+1
    assert hitting>=1 and gate>=1
    return min(hitting,gate),hitting,gate
