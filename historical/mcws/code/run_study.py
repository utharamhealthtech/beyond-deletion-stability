"""Reproducible retrospective MCWS analysis of public EEG-derived reference residuals.

Run: OPENBLAS_NUM_THREADS=1 python code/run_study.py

Metrics average multiple masks and perturbation signs WITHIN subject. No single
mask/perturbation is treated as an independent participant. The alpha-priority
variant was motivated by exploratory inspection of these existing cohorts;
its reported comparison is therefore developmental, not confirmatory.
"""
from __future__ import annotations
import json,hashlib,os,sys
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import beta
from mcws_core import MCWSModel,METHODS,tolerance_threshold,ordinary_threshold,certificate_exact

ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data';OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
ALPHA=.05;DELTA=.05

def cp_interval(k,n,alpha=.05):
 return (0. if k==0 else float(beta.ppf(alpha/2,k,n-k+1)),
         1. if k==n else float(beta.ppf(1-alpha/2,k+1,n-k)))

def make_shifts(names,sparse):
 c=len(names);p=3*c;orig=[];names_out=[]
 def add(name,inds,delta):
  z=np.zeros(p);z[np.asarray(inds,dtype=int)]=delta;orig.append(z);names_out.append(name)
 add('reference',[],0)
 for feat,tag in [(2,'alpha'),(0,'exponent'),(1,'offset')]:
  for sign,name in [(-1,'minus'),(1,'plus')]:
   add(f'{tag}_diffuse_{name}',np.arange(feat,p,3),3.*sign)
   add(f'{tag}_sparse_{name}',np.asarray(sparse)*3+feat,3.*sign)
 posterior=[i for i,v in enumerate(names) if str(v).upper().startswith(('P','O'))]
 for sign,name in [(-1,'minus'),(1,'plus')]:add('alpha_posterior_'+name,np.asarray(posterior)*3+2,2.*sign)
 left=[i for i,v in enumerate(names) if str(v)[-1:].isdigit() and int(str(v)[-1])%2==1]
 right=[i for i,v in enumerate(names) if str(v)[-1:].isdigit() and int(str(v)[-1])%2==0]
 for sign,name in [(-1,'minus'),(1,'plus')]:
  z=np.zeros(p);z[np.asarray(left)*3+2]=2*sign;z[np.asarray(right)*3+2]=-2*sign
  orig.append(z);names_out.append('alpha_lateralized_'+name)
 return np.stack(orig),names_out


def run_one(cohort,save_individual=True):
 key=cohort.lower();a=np.load(DATA/(key+'_inputs.npz'),allow_pickle=False);idx=pd.read_csv(DATA/(key+'_scenarios.csv'))
 minimum=32 if cohort=='Dortmund' else 31
 score=MCWSModel(tuple(str(x) for x in a['channel_names']),a['location'],a['covariance'],minimum)
 shifts,outcomes=make_shifts(a['channel_names'],a['sparse_indices'])
 assert len(outcomes)==17
 ntest=len(a['ztest']);ncal=len(a['zcal']);methods=METHODS
 masks0=a['masktest'];masks_cal0=a['maskcal']
 cal,ca=score.scores(a['zcal'],masks_cal0)
 baseline,ba=score.scores(a['ztest'][:,None,:]+shifts[None,:,:],masks0)
 cutoffs={};calmeta=[]
 for name in methods:
  cutoffs[name]={}
  for rule in ('ordinary','tolerance'):
   q,k=(ordinary_threshold(cal[name][:,0]) if rule=='ordinary' else tolerance_threshold(cal[name][:,0]))
   cutoffs[name][rule]=q
   calmeta.append({'cohort':cohort,'method':name,'rule':rule,'threshold':q,'rank':k,'calibration_n':ncal,'calibration_assessed_n':int(ca.sum())})
 scenrows=[];phases=['frozen','matched'];rules=['tolerance','ordinary']
 # Material for independently paired uncertainty and certificate check.
 primary=idx[(idx.mechanism=='random') & idx.primary_removal_level]
 nrep=len(primary)
 flags_primary=np.zeros((nrep,ntest,len(outcomes),len(methods)),bool)
 mask_primary=np.zeros((nrep,ntest,len(a['channel_names'])),bool)
 idxp=0;max_increase=0.;new_frozen_flags=0
 eo_by_scenario=[]
 ztestshift=a['ztest'][:,None,:]+shifts[None,:,:]
 for line in idx.itertuples(index=False):
  k=int(line.scenario_index)
  mc=a['scenario_masks_cal'][k];mt=a['scenario_masks_test'][k]
  cs,cc=score.scores(a['zcal'],mc)
  ts,tt=score.scores(ztestshift,mt)
  assert np.all(mc<=masks_cal0) and np.all(mt<=masks0)
  for name in methods:
   before=baseline[name];after=ts[name]
   dif=np.where(np.isfinite(before)&np.isfinite(after),after-before,0.)
   max_increase=max(max_increase,float(dif.max()))
   assert not np.any(after>before+1e-11),f'Monotonicity violation {cohort} {k} {name}'
   for rule in rules:
    for phase in phases:
     q=cutoffs[name][rule] if phase=='frozen' else (tolerance_threshold(cs[name][:,0])[0] if rule=='tolerance' else ordinary_threshold(cs[name][:,0])[0])
     flag=ts[name]>q
     if phase=='frozen':new_frozen_flags+=int((flag & ~(baseline[name]>q)).sum())
     rates=flag.mean(axis=0)
     for j,target in enumerate(outcomes):
      scenrows.append({'cohort':cohort,'method':name,'rule':rule,'phase':phase,
          'scenario_index':k,'mechanism':line.mechanism,'replicate':int(line.replicate),
          'removed_channels':int(line.removed_channels),'outcome':target,
          'rate':float(rates[j]),'assessed_fraction':float(tt.mean()),'cutoff':float(q)})
  if line.mechanism=='random' and line.primary_removal_level:
   mask_primary[idxp]=mt
   for j,name in enumerate(methods):flags_primary[idxp,:,:,j]=ts[name]>cutoffs[name]['tolerance']
   idxp+=1
  if cohort=='Dortmund':
   # Reconstruct the exact electrode deletion set from the archived EC test masks;
   # apply the same electrode identities to the separately observed EO recording.
   deleted=(masks0 & ~mt)
   assert np.all(deleted.sum(axis=1)==int(line.removed_channels))
   new_eo_mask=a['maskeo'] & ~deleted
   eo_scores,eo_assessed=score.scores(a['zeo'],new_eo_mask)
   for name in methods:
    f=eo_scores[name][:,0]>cutoffs[name]['tolerance']
    eo_by_scenario.append({'cohort':cohort,'method':name,'scenario_index':k,'mechanism':line.mechanism,
       'replicate':int(line.replicate),'removed_channels':int(line.removed_channels),
       'rate':float(f.mean()),'coverage':float(eo_assessed.mean())})
 assert idxp==nrep and nrep==20 and new_frozen_flags==0
 results=pd.DataFrame(scenrows);results.to_csv(OUT/(key+'_scenario_metrics.csv'),index=False)
 pd.DataFrame(calmeta).to_csv(OUT/(key+'_calibration.csv'),index=False)
 if eo_by_scenario:pd.DataFrame(eo_by_scenario).to_csv(OUT/'dortmund_eyes_open_state_metrics.csv',index=False)
 # Person-level primary masks, to avoid pseudoreplication.
 np.savez_compressed(OUT/(key+'_paired_primary.npz'),flags=flags_primary,masks=mask_primary,
                    outcomes=np.asarray(outcomes),methods=np.asarray(methods),test_ids=a['test_ids'])
 per_person=flags_primary.mean(axis=0)
 rows=[];rng=np.random.default_rng(2026111201 if key=='dortmund' else 2026111202)
 w=rng.multinomial(ntest,np.full(ntest,1/ntest),size=5000)
 for j,name in enumerate(methods):
  for target in ['reference','alpha_diffuse_minus','alpha_diffuse_plus','alpha_sparse_minus','alpha_sparse_plus',
                 'exponent_diffuse_plus','exponent_sparse_plus','offset_diffuse_plus','offset_sparse_plus','alpha_posterior_minus','alpha_lateralized_plus']:
   i=outcomes.index(target);v=per_person[:,i,j]
   lo,hi=np.quantile(w@v/ntest,[.025,.975]);
   base=per_person[:,i,methods.index('global_max')]
   diff=v-base
   dlo,dhi=np.quantile(w@diff/ntest,[.025,.975]);
   rows.append({'cohort':cohort,'method':name,'outcome':target,'rate':float(v.mean()),
                'participant_bootstrap_lo':float(lo),'participant_bootstrap_hi':float(hi),
                'difference_vs_max':float(diff.mean()),'paired_diff_lo':float(dlo),'paired_diff_hi':float(dhi),'n_test':ntest})
 uncertainty=pd.DataFrame(rows);uncertainty.to_csv(OUT/(key+'_primary_paired_uncertainty.csv'),index=False)
 # Two anatomical/quality stress scenarios and a full random erasure curve.
 selected=results[(results.rule=='tolerance') & (results.phase=='frozen') &
             results.outcome.isin(['reference','alpha_diffuse_minus','alpha_diffuse_plus','alpha_sparse_minus','alpha_sparse_plus'])]
 def classify(s):
  if s.endswith('_minus') or s.endswith('_plus'):return s.rsplit('_',1)[0]
  return s
 selected=selected.copy();selected['target']=selected.outcome.map(classify)
 grouped=selected.groupby(['cohort','method','mechanism','removed_channels','target'],as_index=False).agg(rate=('rate','mean'),coverage=('assessed_fraction','mean'))
 grouped.to_csv(OUT/(key+'_frozen_curve.csv'),index=False)
 # Separate grouped summaries for sex and age/age bin. Group membership is from participant metadata.
 sexes=np.asarray(a['sex'] if cohort=='Dortmund' else np.where(a['female'],'F','M')).astype(str)
 age_groups=(np.where(a['age']<=np.median(a['age']),'lower_half','upper_half') if cohort=='Dortmund'
             else np.where(a['older_group'],'older','younger'))
 subrows=[]
 for var,values in [('sex',sexes),('age_group',age_groups)]:
  for val in np.unique(values):
   sub=values==val
   for j,name in enumerate(methods):
    for target in ['reference','alpha_diffuse_minus','alpha_diffuse_plus','alpha_sparse_minus','alpha_sparse_plus']:
     i=outcomes.index(target)
     subrows.append({'cohort':cohort,'subgroup_variable':var,'subgroup':str(val),'n':int(sub.sum()),
        'method':name,'outcome':target,'rate':float(per_person[sub,i,j].mean()),
        'assessment_coverage':float((mask_primary[:,sub,:].sum(axis=2)>=minimum).mean())})
 pd.DataFrame(subrows).to_csv(OUT/(key+'_subgroups_exploratory.csv'),index=False)
 print(cohort,'method calibrations',[(x['method'],x['threshold']) for x in calmeta if x['rule']=='tolerance'],flush=True)
 print(cohort,'main comparison (alpha targets)',flush=True)
 out=uncertainty[uncertainty.outcome.isin(['reference','alpha_diffuse_plus','alpha_sparse_plus','exponent_diffuse_plus','offset_diffuse_plus'])].pivot(index='method',columns='outcome',values='rate')
 print(out.round(3).to_string(),flush=True)
 # Numerical controls verified below.
 return {'cohort':cohort,'calibration_n':ncal,'test_n':ntest,'max_monotonicity_violation':max_increase,
         'new_flags_after_extra_erasure':new_frozen_flags,'primary_random_mask_replicates':nrep,
         'minimum_channels':minimum,'spatial_groups_3':len(score.groups3),'spatial_groups_5':len(score.groups5),
         'selected_scenarios':len(idx),'score_methods':list(methods), 'outcomes':outcomes}


def certify(cohort):
 """Exact deletion robustness on positive evaluation examples at frozen alpha-priority cutoff."""
 key=cohort.lower();a=np.load(DATA/(key+'_inputs.npz'),allow_pickle=False)
 m=MCWSModel(tuple(str(c) for c in a['channel_names']),a['location'],a['covariance'],32 if key=='dortmund' else 31)
 shift,names=make_shifts(a['channel_names'],a['sparse_indices'])
 cal=m.scores(a['zcal'],a['maskcal'])[0];q=tolerance_threshold(cal['mcws_morph_floor075'][:,0])[0]
 assert np.isfinite(q)
 choices=['reference','alpha_diffuse_plus','alpha_sparse_plus','exponent_diffuse_plus','offset_diffuse_plus']
 if key=='dortmund':choices.append('real_eyes_open')
 results=[]
 flags=np.load(OUT/(key+'_paired_primary.npz'))
 for target in choices:
  if target=='real_eyes_open':z=a['zeo'];ms=a['maskeo']
  else:z=a['ztest']+shift[names.index(target)];ms=a['masktest']
  scores,_=m.scores(z,ms)
  for i in range(len(z)):
   flagged=bool(scores['mcws_morph_floor075'][i,0]>q)
   if not flagged:
    robust=0;hitting=0;gate=max(0,int(ms[i].sum())-m.minimum_channels+1);nwit=0
   else:
    supports=m.active_supports(z[i],ms[i],q,variant='mcws_morph_floor075')
    robust,hitting,gate=certificate_exact(supports,ms[i],m.minimum_channels)
    nwit=len(supports)
    assert robust>0
   results.append({'cohort':cohort,'target':target,'participant_index':i,'participant_id':str(a['test_ids'][i]),
      'flagged':flagged,'witnesses_active':nwit,'min_deletions_to_suppress':robust,
      'hitting_set_count':hitting,'assessment_gate_count':gate})
 res=pd.DataFrame(results);res.to_csv(OUT/(key+'_exact_robustness_certificates.csv'),index=False)
 print(cohort,'exact certificates summary',res[res.flagged].groupby('target').agg(flagged_n=('flagged','size'),median_deletions=('min_deletions_to_suppress','median'),min_deletions=('min_deletions_to_suppress','min'),max_deletions=('min_deletions_to_suppress','max')).to_string(),flush=True)
 return res

if __name__=='__main__':
 summary={}
 for cohort in ('Dortmund','LEMON'):
  summary[cohort]=run_one(cohort)
 for cohort in ('Dortmund','LEMON'):
  certify(cohort)
 (OUT/'run_summary.json').write_text(json.dumps(summary,indent=2))
 print('Completed retrospective MCWS study.',flush=True)
