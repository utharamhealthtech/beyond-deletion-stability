"""Execute the locally locked public-EEG analysis. No clinical outcome inference."""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
os.environ.setdefault('OMP_NUM_THREADS', '2')
from pathlib import Path
import hashlib, json, datetime, platform
import numpy as np
import pandas as pd
from scipy.stats import norm, t, beta, binom
from sklearn.covariance import LedoitWolf
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT/'results'
CONFIG = json.loads((ROOT/'protocol/config_v1.json').read_text())

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def clean(obj):
    if isinstance(obj, dict): return {str(k):clean(v) for k,v in obj.items()}
    if isinstance(obj, (list,tuple)): return [clean(v) for v in obj]
    if isinstance(obj, np.ndarray): return clean(obj.tolist())
    if isinstance(obj, (np.integer,)): return int(obj)
    if isinstance(obj, (np.floating,float)):
        return float(obj) if np.isfinite(obj) else None
    if isinstance(obj, (np.bool_,)): return bool(obj)
    return obj
def write_json(path,obj): Path(path).write_text(json.dumps(clean(obj),indent=2,allow_nan=False))
def cp_interval(k,n):
    return [0. if k==0 else float(beta.ppf(.025,k,n-k+1)),
            1. if k==n else float(beta.ppf(.975,k+1,n-k))]
def rank_threshold(s,alpha,delta=None):
    m=len(s)
    if delta is None:
        k=int(np.ceil((m+1)*(1-alpha)-1e-12))
    else:
        candidates=np.where(binom.sf(np.arange(m),m,1-alpha)<=delta)[0]
        k=int(candidates[0]+1) if len(candidates) else m+1
    return (float(np.sort(s)[k-1]) if k<=m else float('inf')), k
def summary_flags(flags):
    flags=np.asarray(flags,bool)
    if flags.ndim==2:
        feature_counts=flags.sum(axis=1)
        report=feature_counts>0
    else:
        report=flags
        feature_counts=None
    k=int(report.sum()); n=len(report)
    lo,hi=cp_interval(k,n)
    return {'n':n,'flagged':k,'rate':k/n,'ci95_low':lo,'ci95_high':hi,
            'mean_feature_flags':None if feature_counts is None else float(feature_counts.mean()),
            'median_feature_flags':None if feature_counts is None else float(np.median(feature_counts))}

class ReferenceModel:
    def fit(self, values, age, sex):
        y=values.reshape(len(values),-1)
        self.age_center=float(np.mean(age))
        self.p=y.shape[1]
        d=self.design(age,sex)
        self.coef=np.empty((self.p,4));self.scale=np.empty(self.p)
        self.inverse=np.empty((self.p,4,4));self.df=np.empty(self.p,int)
        self.nobs=np.empty(self.p,int)
        for j in range(self.p):
            valid=np.isfinite(y[:,j]); x=d[valid]; yy=y[valid,j]
            assert np.linalg.matrix_rank(x)==4, f'feature{j}:rank'
            assert len(yy)>4, f'feature{j}:n'
            b=np.linalg.lstsq(x,yy,rcond=None)[0]
            residual=yy-x@b
            self.coef[j]=b;self.nobs[j]=len(yy);self.df[j]=len(yy)-4
            self.scale[j]=np.sqrt(np.sum(residual**2)/self.df[j])
            assert np.isfinite(self.scale[j]) and self.scale[j]>0
            self.inverse[j]=np.linalg.inv(x.T@x)
        z,mask,lev=self.transform(values,age,sex)
        self.lw=LedoitWolf().fit(np.where(mask,z,0.))
        return self
    def design(self,age,sex):
        assert np.isfinite(age).all()
        sx=np.array(sex).astype(str)
        assert set(sx).issubset({'F','M'})
        a=(np.asarray(age,float)-self.age_center)/10.
        return np.column_stack([np.ones(len(a)),a,a*a,(sx=='F').astype(float)])
    def transform(self,values,age,sex):
        y=values.reshape(len(values),-1)
        d=self.design(age,sex)
        mask=np.isfinite(y)
        z=(y-d@self.coef.T)/self.scale
        z=np.where(mask,z,np.nan)
        lev=np.einsum('ni,jik,nk->nj',d,self.inverse,d,optimize=True)
        assert (lev>=-1e-10).all()
        return z,mask,np.maximum(lev,0.)
    def scores(self,z,mask):
        maximum=np.max(np.where(mask,np.abs(z),-np.inf),axis=1)
        dense=np.where(mask,z,0.)
        covariance=np.sqrt(np.maximum(self.lw.mahalanobis(dense),0.))
        return {'max':maximum,'lw':covariance}

def method_flags(model,z,mask,leverage,thresholds,alpha):
    p=model.p
    pvals=np.where(mask,2*t.sf(np.abs(z)/np.sqrt(1+leverage),model.df),1.)
    zflag=mask & (np.abs(z)>norm.ppf(1-alpha/2))
    sflag=mask & (pvals<alpha)
    bonf=mask & (pvals<alpha/p)
    order=np.argsort(pvals,axis=1)
    sortedp=np.take_along_axis(pvals,order,axis=1)
    passed=np.cumprod(sortedp < alpha/(p-np.arange(p))[None,:],axis=1).astype(bool)
    holm=np.zeros_like(mask)
    np.put_along_axis(holm,order,passed,axis=1)
    holm &= mask
    scores=model.scores(z,mask)
    out={'z_point':zflag,'student_point':sflag,'student_bonf':bonf,'student_holm':holm}
    for kind in ['cp','tol']:
        threshold=thresholds[f'max_{kind}']
        out[f'max_{kind}']=mask & (np.abs(z)>threshold)
        out[f'lw_{kind}']=scores['lw']>thresholds[f'lw_{kind}']
    assert np.array_equal(bonf.any(axis=1),holm.any(axis=1))
    return out,scores

def get_thresholds(scores,alpha,m=None):
    thresholds={};details=[]
    for score_name,s in scores.items():
        ss=s if m is None else s[:m]
        for kind in ['cp','tol']:
            threshold,k=rank_threshold(ss,alpha,None if kind=='cp' else CONFIG['delta'])
            key=f'{score_name}_{kind}'
            thresholds[key]=threshold
            details.append({'method':key,'alpha':alpha,'m':len(ss),'rank':k,
                            'threshold':threshold,'finite':bool(np.isfinite(threshold))})
    return thresholds,details
def as_report(v): return v.any(axis=1) if v.ndim==2 else v
def bootstrap_ci(values,weights,boundary_guard=False,signed_guard=False):
    values=np.asarray(values,float)
    if boundary_guard and np.all(values==0): return cp_interval(0,len(values))
    if boundary_guard and np.all(values==1): return cp_interval(len(values),len(values))
    if signed_guard and np.all(values==0):
        upper=cp_interval(0,len(values))[1]
        return [-upper,upper]
    if signed_guard and np.all(values==1):
        return [2*cp_interval(len(values),len(values))[0]-1,1.]
    if signed_guard and np.all(values==-1):
        return [-1.,1-2*cp_interval(len(values),len(values))[0]]
    estimates=weights@values/weights.shape[1]
    return np.quantile(estimates,[.025,.975]).tolist()
def first_crossing(xs,ys,target=.5):
    xs=np.asarray(xs);ys=np.asarray(ys)
    hits=np.where(ys>=target)[0]
    if not len(hits): return None
    i=int(hits[0])
    if i==0:return float(xs[0])
    return float(xs[i-1]+(target-ys[i-1])*(xs[i]-xs[i-1])/(ys[i]-ys[i-1]))

def main():
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    lock=json.loads((ROOT/'protocol/lock_v1.json').read_text())
    for name,digest in lock['files'].items(): assert sha(ROOT/name)==digest, 'Protocol changed'
    data_path=ROOT/'data/dortmund_EyesClosed_1_pre.npz'
    d=np.load(data_path,allow_pickle=False)
    ids=d['ids'].astype(str)
    eligible=np.where(d['eligible'])[0]
    eligible=np.array(sorted(eligible,key=lambda i:int(ids[i].split('-')[-1])))
    assert len(eligible)==CONFIG['expected_eligible']==561
    perm=np.random.default_rng(CONFIG['main_seed']).permutation(eligible)
    tr=perm[:180];cal=perm[180:379];test=perm[379:]
    assert len(test)==182 and len(set(ids[perm]))==561
    assert not (set(tr)&set(cal) or set(tr)&set(test) or set(cal)&set(test))
    assignments=[]
    for name,indices in [('train',tr),('calibration',cal),('test',test)]:
        for pos,i in enumerate(indices):
            assignments.append({'participant_id':ids[i],'partition':name,'order':pos,
                'source_index':int(i),'age':float(d['age'][i]),'sex':str(d['sex'][i]),
                'valid_channels':int(d['valid_mask'][i].sum())})
    assignments=pd.DataFrame(assignments)
    assignments.to_csv(RES/'participant_assignments.csv',index=False)
    sparse=np.sort(np.random.default_rng(CONFIG['sparse_pattern_seed']).choice(63,3,replace=False))
    write_json(RES/'execution_start.json',{'started_utc':started,'protocol_lock':lock,
        'analysis_code_sha256':sha(__file__),'data_sha256':sha(data_path),
        'partition_sha256':sha(RES/'participant_assignments.csv'),
        'sparse_channel_indices':sparse,'sparse_channel_names':d['channel_names'][sparse],
        'amendments':{str(p.relative_to(ROOT)):sha(p) for p in sorted((ROOT/'protocol').glob('amendment_*.txt'))},
        'note':'This record and participant assignments were saved before this execution model fitting; see preserved initial run and dated amendment.'})
    print('Protocol verified; partitions fixed:180/199/182.',flush=True)
    model=ReferenceModel().fit(d['values'][tr],d['age'][tr],d['sex'][tr])
    zcal,mcal,lcal=model.transform(d['values'][cal],d['age'][cal],d['sex'][cal])
    ztest,mtest,ltest=model.transform(d['values'][test],d['age'][test],d['sex'][test])
    cal_scores=model.scores(zcal,mcal)
    test_scores=model.scores(ztest,mtest)
    np.savez_compressed(RES/'fitted_reference.npz',coef=model.coef,scale=model.scale,
        inverse=model.inverse,df=model.df,nobs=model.nobs,age_center=model.age_center,
        covariance=model.lw.covariance_,precision=model.lw.precision_,location=model.lw.location_,
        shrinkage=model.lw.shrinkage_,zcal=zcal,ztest=ztest,maskcal=mcal,masktest=mtest,
        leveragecal=lcal,leveragetest=ltest,cal_ids=ids[cal],test_ids=ids[test],train_ids=ids[tr],
        cal_max=cal_scores['max'],cal_lw=cal_scores['lw'],test_max=test_scores['max'],test_lw=test_scores['lw'])
    modelmeta={'feature_n':189,'training_nobs_min':int(model.nobs.min()),
        'training_nobs_max':int(model.nobs.max()),'age_center':model.age_center,
        'lw_shrinkage':float(model.lw.shrinkage_), 'sex_coding':'F1 M0',
        'feature_order':'channel-major, inner family exponents/offsets/alpha_absolute',
        'train_n':180,'calibration_n':199,'test_n':182}
    write_json(RES/'model_metadata.json',modelmeta)
    pd.DataFrame([{'feature_index':j,'channel':str(d['channel_names'][j//3]),
        'family':str(d['family_names'][j%3]),'n_train_observed':int(model.nobs[j]),
        'residual_sd':float(model.scale[j]),'df':int(model.df[j])} for j in range(189)]).to_csv(RES/'feature_parameters.csv',index=False)
    threshold_rows=[];primary=[];person_rows=[];thresholds_by_alpha={};flags_by_alpha={}
    for alpha in CONFIG['alphas']:
        thresholds,rows=get_thresholds(cal_scores,alpha)
        thresholds_by_alpha[alpha]=thresholds;threshold_rows.extend(rows)
        flags,_=method_flags(model,ztest,mtest,ltest,thresholds,alpha)
        flags_by_alpha[alpha]=flags
        for method,v in flags.items():
            primary.append({'method':method,'alpha':alpha,**summary_flags(v)})
            for i,flag in enumerate(as_report(v)):
                person_rows.append({'participant_id':ids[test[i]],'alpha':alpha,'method':method,
                    'flag':int(flag),'feature_flags':int(v[i].sum()) if v.ndim==2 else None})
    pd.DataFrame(primary).to_csv(RES/'primary_results.csv',index=False)
    pd.DataFrame(person_rows).to_csv(RES/'primary_individual_flags.csv',index=False)
    pd.DataFrame(threshold_rows).to_csv(RES/'thresholds.csv',index=False)
    print(pd.DataFrame(primary).query('alpha==.05')[['method','flagged','n','rate']].to_string(index=False),flush=True)

    # The bootstrap sampling unit is the original participant, preserving both signs.
    weights=np.random.default_rng(CONFIG['bootstrap_seed']).multinomial(len(test),
        np.ones(len(test))/len(test),size=CONFIG['bootstrap_repeats'])
    patterns={'diffuse_alpha':np.arange(2,189,3),'sparse_alpha':sparse*3+2}
    utility=[];individual_utility=[]
    for alpha in CONFIG['alphas']:
        for pattern,cols in patterns.items():
            for amplitude in CONFIG['amplitudes']:
                sign_flags=[]
                for sign in [-1,1]:
                    perturbed=ztest.copy()
                    perturbed[:,cols]+=sign*amplitude
                    f,_=method_flags(model,perturbed,mtest,ltest,thresholds_by_alpha[alpha],alpha)
                    sign_flags.append(f)
                for method in sign_flags[0]:
                    person_mean=(as_report(sign_flags[0][method]).astype(float)+as_report(sign_flags[1][method]))/2
                    base=as_report(flags_by_alpha[alpha][method]).astype(float)
                    lo,hi=bootstrap_ci(person_mean,weights,boundary_guard=True)
                    dlo,dhi=([0.,0.] if amplitude==0 else bootstrap_ci(person_mean-base,weights,signed_guard=True))
                    utility.append({'alpha':alpha,'pattern':pattern,'amplitude':amplitude,
                        'method':method,'participant_n':len(test),'flag_rate':float(person_mean.mean()),
                        'cluster_ci95_low':lo,'cluster_ci95_high':hi,
                        'interval_method':'exact_person_event_bound' if np.all(person_mean==0) or np.all(person_mean==1) else 'participant_cluster_bootstrap',
                        'increase_over_baseline':float((person_mean-base).mean()),
                        'increase_interval_method':'identity_at_zero_amplitude' if amplitude==0 else ('exact_person_event_bound' if np.all(person_mean-base==0) or np.all(person_mean-base==1) or np.all(person_mean-base==-1) else 'participant_cluster_bootstrap'),
                        'increase_ci95_low':dlo,'increase_ci95_high':dhi})
                    if amplitude in [0,3]:
                        for k,val in enumerate(person_mean):
                            individual_utility.append({'participant_id':ids[test[k]],'alpha':alpha,
                                'pattern':pattern,'amplitude':amplitude,'method':method,'sign_averaged_flag':val})
    utility=pd.DataFrame(utility)
    utility.to_csv(RES/'utility_curves.csv',index=False)
    pd.DataFrame(individual_utility).to_csv(RES/'utility_individual_selected.csv',index=False)
    ed=[]
    for keys,g in utility.groupby(['alpha','pattern','method'],sort=False):
        g=g.sort_values('amplitude')
        val=first_crossing(g.amplitude,g.flag_rate)
        ed.append(dict(zip(['alpha','pattern','method'],keys),ed50=val,
            ed50_display='>6' if val is None else round(val,4),
            curve_has_decrease=bool(np.any(np.diff(g.flag_rate)<-1e-12))))
    pd.DataFrame(ed).to_csv(RES/'ed50.csv',index=False)

    # Nested calibration budgets, fixed fit and fixed evaluation people.
    budget_rows=[]
    shifted={}
    for sign in [-1,1]:
        zp=ztest.copy();zp[:,patterns['diffuse_alpha']]+=sign*3
        shifted[sign]=model.scores(zp,mtest)
    for alpha in CONFIG['alphas']:
        for m in CONFIG['budgets']:
            tt,det=get_thresholds(cal_scores,alpha,m)
            for item in det:
                method=item['method'];score_name=method.split('_')[0];threshold=tt[method]
                flags=test_scores[score_name]>threshold
                sensitivity=np.mean([(shifted[s][score_name]>threshold).mean() for s in [-1,1]])
                budget_rows.append({**item,**summary_flags(flags),'diffuse3sd_flag_rate':float(sensitivity)})
    pd.DataFrame(budget_rows).to_csv(RES/'calibration_budget_results.csv',index=False)

    # Each prespecified panel is a separately calibrated procedure.
    panel_rows=[]
    panels={'exponent':np.arange(0,189,3),
            'exponent_offset':np.array([j for j in range(189) if j%3 in [0,1]]),
            'full':np.arange(189)}
    for panel,cols in panels.items():
        sc=np.nanmax(np.abs(zcal[:,cols]),axis=1); st=np.nanmax(np.abs(ztest[:,cols]),axis=1)
        for alpha in CONFIG['alphas']:
            for kind in ['cp','tol']:
                threshold,k=rank_threshold(sc,alpha,None if kind=='cp' else CONFIG['delta'])
                panel_rows.append({'panel':panel,'features':len(cols),'method':'max_'+kind,
                    'alpha':alpha,'threshold':threshold,'rank':k,**summary_flags(st>threshold)})
    pd.DataFrame(panel_rows).to_csv(RES/'panel_results.csv',index=False)

    # Descriptive subgroup intervals; no subgroup guarantee is claimed.
    groups={'age_below45':d['age'][test]<45,'age_45plus':d['age'][test]>=45,
        'recorded_F':d['sex'][test]=='F','recorded_M':d['sex'][test]=='M',
        'all_channels_valid':d['valid_mask'][test].all(axis=1),
        'some_channels_masked':~d['valid_mask'][test].all(axis=1)}
    subgroup=[]
    for alpha in CONFIG['alphas']:
        for method in ['max_cp','max_tol','lw_cp','lw_tol']:
            f=as_report(flags_by_alpha[alpha][method])
            for group,selection in groups.items():
                if selection.any():subgroup.append({'alpha':alpha,'method':method,'group':group,
                    **summary_flags(f[selection])})
    pd.DataFrame(subgroup).to_csv(RES/'subgroup_results.csv',index=False)

    # Eyes-open state change and recalibration on disjoint corresponding calibration IDs.
    eo_path=ROOT/'data/dortmund_EyesOpen_1_pre.npz'
    eo=np.load(eo_path,allow_pickle=False)
    lookup={str(x):i for i,x in enumerate(eo['ids'])}
    eocal=np.array([lookup[x] for x in ids[cal] if x in lookup and eo['eligible'][lookup[x]]])
    eotest=np.array([lookup[x] for x in ids[test] if x in lookup and eo['eligible'][lookup[x]]])
    zc,mc,lc=model.transform(eo['values'][eocal],eo['age'][eocal],eo['sex'][eocal])
    zt,mt,lt=model.transform(eo['values'][eotest],eo['age'][eotest],eo['sex'][eotest])
    scorec=model.scores(zc,mc);scoret=model.scores(zt,mt)
    stress=[];stress_person=[]
    for alpha in CONFIG['alphas']:
        tnew,det=get_thresholds(scorec,alpha)
        for regime,thresholds in [('frozen_EC',thresholds_by_alpha[alpha]),('EO_recalibrated',tnew)]:
            for method,threshold in thresholds.items():
                s=scoret[method.split('_')[0]]
                stress.append({'alpha':alpha,'regime':regime,'method':method,
                    'calibration_n':199 if regime=='frozen_EC' else len(eocal),
                    'threshold':threshold,**summary_flags(s>threshold)})
                for i,flag in enumerate(s>threshold):stress_person.append({'participant_id':str(eo['ids'][eotest[i]]),
                    'alpha':alpha,'regime':regime,'method':method,'flag':int(flag)})
    pd.DataFrame(stress).to_csv(RES/'eyes_open_stress.csv',index=False)
    pd.DataFrame(stress_person).to_csv(RES/'eyes_open_individual_flags.csv',index=False)
    np.savez_compressed(RES/'eyes_open_scores.npz',cal_ids=eo['ids'][eocal],test_ids=eo['ids'][eotest],
        cal_max=scorec['max'],cal_lw=scorec['lw'],test_max=scoret['max'],test_lw=scoret['lw'])
    # Matched baseline denominators for interpreting state changes.
    matched=[i for i,x in enumerate(ids[test]) if x in set(eo['ids'][eotest])]
    matchedrows=[]
    for alpha in CONFIG['alphas']:
        for method in ['max_cp','max_tol','lw_cp','lw_tol']:
            matchedrows.append({'alpha':alpha,'method':method,'condition':'EC_on_EO_eligible_test_ids',
                                **summary_flags(as_report(flags_by_alpha[alpha][method])[matched])})
    pd.DataFrame(matchedrows).to_csv(RES/'matched_baseline_rates.csv',index=False)
    primary_df=pd.DataFrame(primary)
    useful=utility.query("alpha==.05 and method=='max_tol' and pattern=='diffuse_alpha' and amplitude==3").iloc[0]
    summary={'completed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'execution_started_utc':started,'protocol_lock_utc':lock['locked_at_utc'],
        'data_sha256':sha(data_path),'model':modelmeta,
        'primary_results':primary_df.query('alpha==.05').to_dict('records'),
        'primary_utility_benchmark':useful.to_dict(),
        'utility_point_estimate_at_least_half':bool(useful.flag_rate>=.5),
        'utility_cluster_lower_bound_above_half':bool(useful.cluster_ci95_low>.5),
        'sparse_channels':d['channel_names'][sparse],
        'eo_calibration_n':len(eocal),'eo_evaluation_n':len(eotest),
        'followup_inference':'Omitted per plan: actual followup age unavailable; no imputed age used.',
        'clinical_interpretation':'Reference exceedances and synthetic feature-space perturbations; no diagnosis or clinical benefit measured.',
        'runtime':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__}}
    write_json(RES/'main_summary.json',summary)
    print('Main analysis completed; all prespecified outputs written.',flush=True)
    print(json.dumps(clean({'primary_utility':useful.to_dict(),'eo_n':[len(eocal),len(eotest)]}),indent=2),flush=True)

if __name__=='__main__':
    RES.mkdir(exist_ok=True)
    with threadpool_limits(limits=2): main()
