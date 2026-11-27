"""Fixed-model EEG missing-channel scores and calibration.

Every public method is dimension-agnostic. Missing channels are feature triples.
The rank guarantee relies on independent same-distribution people, not a correct
Gaussian covariance model. No fit or threshold selection uses evaluation data.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
os.environ.setdefault('OMP_NUM_THREADS','2')
from dataclasses import dataclass
from pathlib import Path
import math
from collections import OrderedDict
import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.special import gammaln
from scipy.stats import chi2, binom, beta

METHODS=('maximum','zero_fill','marginal','dimension_adjusted')
OUTCOMES=('reference','diffuse_minus','diffuse_plus','sparse_minus','sparse_plus')
REGIONAL_ROWS=(
 ('Fp1','Fp2'),('AFz','AF3','AF4','AF7','AF8'),
 ('Fz','F1','F2','F3','F4','F5','F6','F7','F8'),
 ('FCZ','FC1','FC2','FC3','FC4','FC5','FC6','FT7','FT8','FT9','FT10'),
 ('Cz','C1','C2','C3','C4','C5','C6','T7','T8'),
 ('CPz','CP1','CP2','CP3','CP4','CP5','CP6','TP7','TP8'),
 ('Pz','P1','P2','P3','P4','P5','P6','P7','P8'),
 ('POz','PO3','PO4','PO7','PO8','PO9','PO10'),('Oz','O1','O2'))


def rank_threshold(scores, alpha=.05, delta=None):
    s=np.asarray(scores,dtype=float)
    assert s.ndim==1 and len(s)>0 and not np.isnan(s).any()
    n=len(s)
    if delta is None:
        k=int(np.ceil((n+1)*(1-alpha)-1e-12))
    else:
        candidates=np.flatnonzero(binom.sf(np.arange(n),n,1-alpha)<=delta)
        k=int(candidates[0]+1) if len(candidates) else n+1
    q=float(np.sort(s)[k-1]) if k<=n else float('inf')
    return q,k


def cp_interval(k,n):
    if n==0:return [float('nan'),float('nan')]
    return [0. if k==0 else float(beta.ppf(.025,k,n-k+1)),
            1. if k==n else float(beta.ppf(.975,k+1,n-k))]


def bootstrap_interval(values,weights,signed=False):
    v=np.asarray(values,dtype=float)
    n=len(v)
    assert weights.shape[1]==n
    if np.all(v==v[0]):
        constant=float(v[0]);lower=-1. if signed else 0.;upper=1.
        assert lower<=constant<=upper
        unseen_event_upper=cp_interval(0,n)[1]
        return [constant-(constant-lower)*unseen_event_upper,
                constant+(upper-constant)*unseen_event_upper],'exact_person_event_guard'
    estimates=weights@v/n
    return np.quantile(estimates,[.025,.975]).tolist(),'participant_bootstrap'


def conditional_interval(numerator,denominator,weights):
    a=np.asarray(numerator,dtype=float);b=np.asarray(denominator,dtype=float)
    assert np.all((b==0)|(b==1))
    selected=b.astype(bool)
    if not selected.any():return [float('nan'),float('nan')],'no_assessed_reports'
    if np.all(a[selected]==a[selected][0]):
        constant=float(a[selected][0]);u=cp_interval(0,int(selected.sum()))[1]
        return [constant-constant*u,constant+(1-constant)*u],'exact_person_event_guard'
    numer=weights@a; denom=weights@b
    e=np.divide(numer,denom,out=np.full(len(denom),np.nan),where=denom>0)
    return np.nanquantile(e,[.025,.975]).tolist(),'participant_ratio_bootstrap'


def _log_gamma_upper_tail(a,x):
    """Log Q(a,x) by Lentz continued fraction for far upper tails.

    Only called when scipy.stats.chi2.logsf underflows. In that region x>a+1,
    so the standard incomplete-gamma continued fraction converges rapidly.
    """
    if not (x>a+1 and a>0 and np.isfinite(x)):
        raise ArithmeticError(f'Unsupported gamma-tail fallback: a={a},x={x}')
    tiny=1e-300;b=x+1-a;c=1/tiny;d=1/b;h=d
    for i in range(1,10001):
        an=-i*(i-a);b+=2
        d=an*d+b
        if abs(d)<tiny:d=tiny
        c=b+an/c
        if abs(c)<tiny:c=tiny
        d=1/d;change=d*c;h*=change
        if abs(change-1)<1e-14:
            if h<=0:raise ArithmeticError('Nonpositive gamma-tail fraction')
            return -x+a*math.log(x)-float(gammaln(a))+math.log(h)
    raise ArithmeticError('Gamma-tail continued fraction did not converge')


def dimension_adjust(q,df):
    q=np.maximum(np.asarray(q,dtype=float),0.)
    s=-chi2.logsf(q,df)
    bad=~np.isfinite(s)
    count=int(bad.sum())
    if count:
        s=s.copy()
        for j in np.flatnonzero(bad):s[j]=-_log_gamma_upper_tail(df/2,float(q[j])/2)
    if not np.isfinite(s).all():raise ArithmeticError('Nonfinite adjusted score')
    return s,count


@dataclass
class ScorePack:
    scores:np.ndarray
    observed_channels:np.ndarray
    assessed:np.ndarray
    q_zero:np.ndarray
    q_marginal:np.ndarray
    penalty:np.ndarray


class ScoreEngine:
    """Caches the observed-subvector covariance precision for each mask."""
    def __init__(self,covariance,precision,location,min_observed_channels):
        self.cov=np.asarray(covariance,dtype=float)
        self.prec=np.asarray(precision,dtype=float)
        self.mu=np.asarray(location,dtype=float)
        self.p=len(self.mu);self.c=self.p//3;self.minimum=int(min_observed_channels)
        assert self.p==3*self.c and self.cov.shape==(self.p,self.p) and self.prec.shape==self.cov.shape
        assert np.isfinite(self.cov).all() and np.isfinite(self.prec).all()
        np.testing.assert_allclose(self.cov,self.cov.T,rtol=1e-10,atol=1e-12)
        np.testing.assert_allclose(self.prec@self.cov,np.eye(self.p),rtol=1e-7,atol=1e-7)
        self.cache=OrderedDict();self.seen_masks=set();self.cache_limit=512
        self.audit={'unique_masks':0,'tail_fallback_count':0,'conditional_imputation_checks':0,
                    'conditional_imputation_max_abs_error':0.,'schur_penalty_max_abs_error':0.,
                    'direct_covariance_inverse_checks':0,'direct_inverse_max_abs_error':0.,
                    'minimum_penalty':0.,'max_dimension_order_violation':0.}

    def _parts(self,mask):
        key=np.packbits(mask).tobytes()
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        obs=np.flatnonzero(mask);mis=np.flatnonzero(~mask)
        if len(obs)==0:raise ValueError('At least one feature must remain for raw diagnostics')
        # Use the covariance submatrix directly; this is distinct from slicing
        # the full precision matrix, which would be the zero-fill error.
        oo=self.cov[np.ix_(obs,obs)]
        factor=cho_factor(oo,lower=True,check_finite=False)
        inv=cho_solve(factor,np.eye(len(obs)),check_finite=False)
        inv=(inv+inv.T)/2
        if len(mis):
            regression=self.cov[np.ix_(mis,obs)]@inv
            # Inverse conditional covariance is the missing block of full precision.
            conditional_precision=self.prec[np.ix_(mis,mis)]
        else:
            regression=np.zeros((0,len(obs)));conditional_precision=np.zeros((0,0))
        result=(obs,mis,inv,regression,conditional_precision)
        self.cache[key]=result
        if len(self.cache)>self.cache_limit:self.cache.popitem(last=False)
        self.seen_masks.add(key);self.audit['unique_masks']=len(self.seen_masks)
        # A direct reference check, independent of the optimized formula.
        if self.audit['direct_covariance_inverse_checks']<12:
            check=np.linalg.solve(oo,np.eye(len(obs)))
            error=float(np.max(np.abs(inv-check)))
            self.audit['direct_inverse_max_abs_error']=max(error,self.audit['direct_inverse_max_abs_error'])
            np.testing.assert_allclose(inv,check,rtol=1e-8,atol=1e-9)
            self.audit['direct_covariance_inverse_checks']+=1
        return result

    def score(self,z,mask,shifts=None):
        z=np.asarray(z,dtype=float);mask=np.asarray(mask,dtype=bool)
        assert z.ndim==2 and z.shape==mask.shape and z.shape[1]==self.p
        cmask=mask.reshape(len(z),self.c,3)
        assert np.all(cmask==cmask[:,:,:1])
        assert np.isfinite(z[mask]).all()
        shifts=np.zeros((1,self.p)) if shifts is None else np.asarray(shifts,dtype=float)
        assert shifts.ndim==2 and shifts.shape[1]==self.p
        n,t=len(z),len(shifts)
        zz=z[:,None,:]+shifts[None,:,:]
        mm=np.broadcast_to(mask[:,None,:],zz.shape)
        maximum=np.max(np.where(mm,np.abs(zz),-np.inf),axis=2)
        dense=np.where(mm,zz,0.)-self.mu
        flat=dense.reshape(-1,self.p)
        qzero=np.maximum(np.einsum('ij,ij->i',flat@self.prec,flat),0.).reshape(n,t)
        qmarg=np.empty((n,t));adjusted=np.empty((n,t))
        keys=np.packbits(mask,axis=1)
        _,inverse=np.unique(keys,axis=0,return_inverse=True)
        for group in range(int(inverse.max())+1):
            indices=np.flatnonzero(inverse==group)
            obs,mis,inv,regression,conditional_precision=self._parts(mask[indices[0]])
            x=(zz[indices][:,:,obs]-self.mu[obs]).reshape(-1,len(obs))
            q=np.maximum(np.einsum('ij,ij->i',x@inv,x),0.)
            qmarg[indices]=q.reshape(len(indices),t)
            adj,count=dimension_adjust(q,len(obs))
            adjusted[indices]=adj.reshape(len(indices),t)
            self.audit['tail_fallback_count']+=count
            # Every unique call checks the standard conditional-imputation and
            # Schur penalty identities on all rows and perturbation signs.
            imputed=np.zeros((len(x),self.p));imputed[:,obs]=x
            if len(mis):imputed[:,mis]=x@regression.T
            qi=np.einsum('ij,ij->i',imputed@self.prec,imputed)
            error=float(np.max(np.abs(qi-q)))
            self.audit['conditional_imputation_max_abs_error']=max(error,self.audit['conditional_imputation_max_abs_error'])
            np.testing.assert_allclose(qi,q,rtol=2e-8,atol=2e-7)
            self.audit['conditional_imputation_checks']+=len(x)
            if len(mis):
                mismatch=-self.mu[mis][None,:]-x@regression.T
                penalty=np.einsum('ij,ij->i',mismatch@conditional_precision,mismatch)
            else:penalty=np.zeros(len(x))
            difference=qzero[indices].reshape(-1)-q
            perr=float(np.max(np.abs(penalty-difference)))
            self.audit['schur_penalty_max_abs_error']=max(perr,self.audit['schur_penalty_max_abs_error'])
            np.testing.assert_allclose(penalty,difference,rtol=2e-8,atol=2e-7)
            self.audit['minimum_penalty']=min(self.audit['minimum_penalty'],float(difference.min()))
            qorder=np.argsort(q,kind='stable')
            violation=float(max(0.,-np.min(np.diff(adj[qorder])))) if len(q)>1 else 0.
            self.audit['max_dimension_order_violation']=max(violation,self.audit['max_dimension_order_violation'])
            assert violation<1e-10
        observed=cmask[:,:,0].sum(axis=1)
        assessed=observed>=self.minimum
        scores=np.stack([maximum,np.sqrt(qzero),np.sqrt(qmarg),adjusted],axis=2)
        scores[~assessed,:,:]=-np.inf
        assert not np.isnan(scores).any()
        assert np.isfinite(scores[assessed]).all()
        return ScorePack(scores,observed,assessed,qzero,qmarg,qzero-qmarg)


def regional_orders(channel_names):
    channels=list(map(str,channel_names));normalized=[c.upper() for c in channels]
    assert len(set(normalized))==len(channels)
    result={}
    for name,rows in [('anterior',REGIONAL_ROWS),('posterior',REGIONAL_ROWS[::-1])]:
        ordered=[normalized.index(c.upper()) for row in rows for c in row if c.upper() in normalized]
        extras=[j for j in range(len(channels)) if j not in ordered]
        result[name]=np.asarray(ordered+extras,dtype=int)
        assert len(set(result[name]))==len(channels)
    return result


def make_shifts(channel_names,sparse_names,amplitude=3.):
    channels=list(map(str,channel_names));normalized=[c.upper() for c in channels]
    sparse=np.array([normalized.index(str(c).upper()) for c in sparse_names],dtype=int)
    assert len(sparse)==3 and len(set(sparse))==3
    shifts=np.zeros((5,len(channels)*3))
    shifts[1,2::3]=-amplitude;shifts[2,2::3]=amplitude
    shifts[3,sparse*3+2]=-amplitude;shifts[4,sparse*3+2]=amplitude
    return shifts,sparse


def mechanism_orders(channel_names,quality,config):
    c=len(channel_names);n=len(quality)
    rng=np.random.default_rng(config['mask_seed'])
    result=[]
    for replicate in range(config['random_replicates']):
        result.append(('random',replicate,np.broadcast_to(rng.permutation(c),(n,c))))
    regional=regional_orders(channel_names)
    if config.get('regional_orders') is not None:
        for name in ['anterior','posterior']:
            np.testing.assert_array_equal(regional[name],config['regional_orders'][name])
    for name in ['anterior','posterior']:
        result.append((name,0,np.broadcast_to(regional[name],(n,c))))
    quality=np.asarray(quality,dtype=float)
    assert quality.shape==(n,c)
    # Invalid channels are later skipped; assigning nonfinite quality last
    # prevents them affecting the order of valid finite channels.
    q=np.where(np.isfinite(quality),quality,np.inf)
    result.append(('low_fit_quality',0,np.argsort(q,axis=1,kind='stable')))
    return result


def erase_channels(natural_mask,orders,removed):
    natural=np.asarray(natural_mask,dtype=bool)
    assert natural.ndim==2 and orders.shape==natural.shape
    out=natural.copy()
    for i in range(len(natural)):
        candidates=orders[i][natural[i,orders[i]]]
        if removed>=len(candidates):raise ValueError('Requested deletion leaves no observed channels')
        out[i,candidates[:removed]]=False
    assert np.all(out<=natural)
    np.testing.assert_array_equal(natural.sum(axis=1)-out.sum(axis=1),removed)
    return out
