"""Independent verification of the released MCWS derived-feature analysis.

Verifies published input hashes, participants, independent finite-sample ranks,
reaggregates person-level flags, exact certificate via exhaustive small supports,
and a random subset-deletion monotonicity test. This is *not* independent raw EEG
re-extraction, clinical validation or verification by an external researcher.
"""
from __future__ import annotations
import json,hashlib,itertools,sys
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import binom
from mcws_core import MCWSModel,METHODS,tolerance_threshold,ordinary_threshold,certificate_exact
from run_study import make_shifts
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results';DATA=ROOT/'data'

def compute_hash(p):
 d=hashlib.sha256();
 with open(p,'rb') as fp:
  for b in iter(lambda:fp.read(1024*1024),b''):d.update(b)
 return d.hexdigest()

def verify_hitting():
 r=np.random.default_rng(7218);n=7;n_cases=300;checked=0
 for q in range(n_cases):
  chosen=r.choice(n,size=int(r.integers(3,n+1)),replace=False)
  m=np.zeros(n,bool);m[chosen]=True
  min_assessed=int(r.integers(1,len(chosen)+1))
  supports=sorted(set(tuple(sorted(int(i) for i in r.choice(chosen,size=int(r.integers(1,min(4,len(chosen))+1)),replace=False))) for _ in range(int(r.integers(1,13)))))
  a,b,g=certificate_exact(supports,m,min_assessed)
  dfirst=None;hfirst=None
  for removed in range(0,len(chosen)+1):
   for group in itertools.combinations(chosen,removed):
    D=set(group);hit=all(any(i in D for i in gg) for gg in supports)
    if hit and hfirst is None:hfirst=removed
    if hit or (len(chosen)-removed<min_assessed):
     if dfirst is None:dfirst=removed
   if dfirst is not None and hfirst is not None:break
  assert (a,b,g)==(dfirst,hfirst,len(chosen)-min_assessed+1),(q,a,b,g,dfirst,hfirst)
  checked+=1
 return checked

def verify_cohort(key):
 a=np.load(DATA/f'{key}_inputs.npz');minimum=32 if key=='dortmund' else 31
 ntest=len(a['ztest']);ncal=len(a['zcal'])
 ids_tr=set(a['train_ids'].tolist());ids_c=set(a['cal_ids'].tolist());ids_te=set(a['test_ids'].tolist())
 assert not (ids_tr&ids_c or ids_tr&ids_te or ids_c&ids_te)
 # No covariance, z-value, subject identity may depend on test evaluation in this *replay*.
 m=MCWSModel(tuple(str(x) for x in a['channel_names']),a['location'],a['covariance'],minimum)
 cs,_=m.scores(a['zcal'],a['maskcal'])
 calmeta=pd.read_csv(OUT/f'{key}_calibration.csv')
 for method in METHODS:
  for rule,fn in [('tolerance',tolerance_threshold),('ordinary',ordinary_threshold)]:
   q,k=fn(cs[method][:,0]);rr=calmeta[(calmeta.method==method)&(calmeta.rule==rule)].iloc[0]
   assert k==rr['rank'] and np.allclose(q,rr['threshold'],rtol=0,atol=1e-12)
 # Direct re-evaluation of full results against saved bool matrix.
 flags=np.load(OUT/f'{key}_paired_primary.npz');mask=flags['masks'];fl=flags['flags'];methods=list(flags['methods']);outcomes=list(flags['outcomes'])
 assert methods==list(METHODS)
 scen=a['scenario_masks_test'];metadata=pd.read_csv(DATA/f'{key}_scenarios.csv')
 prim=metadata[(metadata.mechanism=='random') & metadata.primary_removal_level]
 assert np.array_equal(mask,scen[prim.scenario_index.to_numpy()])
 assert fl.shape==(20,ntest,17,len(METHODS))
 shift,names=make_shifts(a['channel_names'],a['sparse_indices']);assert names==outcomes
 for j,method in enumerate(methods):
  q=tolerance_threshold(cs[method][:,0])[0]
  for ridx,sk in enumerate(prim.scenario_index):
   tt,_=m.scores(a['ztest'][:,None,:]+shift[None,:,:],scen[sk]);p=(tt[method]>q)
   assert np.array_equal(p,fl[ridx,:,:,j]),(key,ridx,method)
 # Compare every reported confidence uncertainty point to person-level means; differences exact.
 tab=pd.read_csv(OUT/f'{key}_primary_paired_uncertainty.csv');per=fl.mean(axis=0)
 for item in tab.itertuples():
  i=outcomes.index(item.outcome);j=methods.index(item.method)
  v=per[:,i,j];ref=per[:,i,methods.index('global_max')]
  assert abs(item.rate-v.mean())<=1e-12
  assert abs(item.difference_vs_max-(v-ref).mean())<=1e-12
 # Verify theorem on hundreds of participant/mask/subsample records per cohort.
 rng=np.random.default_rng(1997);counter=0
 for _ in range(300):
  i=int(rng.integers(ntest));masked=a['masktest'][i];old_z=a['ztest'][i]
  original=m.scores(old_z[None,:],masked[None,:])[0]
  kept=masked.copy()
  available=np.flatnonzero(kept)
  kept[rng.choice(available,size=int(rng.integers(1,len(available)+1)),replace=False)]=False
  now=m.scores(old_z[None,:],kept[None,:])[0]
  for method in METHODS:assert now[method][0,0] <= original[method][0,0]+1e-10,(key,method)
  counter+=1
 # Reproduce 2026 preexisting maximum baseline Table 1/Table 2 as sanity check.
 pair={v:j for j,v in enumerate(outcomes)};g=methods.index('global_max')
 avg=lambda z:float(per[:,pair[z],g].mean()*100)
 combined=lambda a,b:(avg(a)+avg(b))/2
 rates={'alerts_pct':avg('reference'),'alpha_diffuse_pct':combined('alpha_diffuse_plus','alpha_diffuse_minus'),
   'alpha_sparse_pct':combined('alpha_sparse_plus','alpha_sparse_minus')}
 expected=({'alerts_pct':1.46,'alpha_diffuse_pct':59.15,'alpha_sparse_pct':44.96} if key=='dortmund' else
           {'alerts_pct':0.00,'alpha_diffuse_pct':4.79,'alpha_sparse_pct':0.59})
 for v in expected: assert abs(rates[v]-expected[v])<0.006,(key,v,rates[v],expected[v])
 # Compare exact certificate input score/witness coverage for each original report.
 cert=pd.read_csv(OUT/f'{key}_exact_robustness_certificates.csv')
 selected=cert[cert.target=='alpha_diffuse_plus'];p=m.scores(a['ztest']+shift[pair['alpha_diffuse_plus']],a['masktest'])[0]['mcws_morph_floor075'][:,0]
 c=tolerance_threshold(cs['mcws_morph_floor075'][:,0])[0]
 assert np.array_equal(selected.flagged.to_numpy(),p>c)
 for ii in range(ntest):
  r=selected.iloc[ii]
  if r.flagged:
   supp=m.active_supports(a['ztest'][ii]+shift[pair['alpha_diffuse_plus']],a['masktest'][ii],c,'mcws_morph_floor075')
   assert len(supp)==r['witnesses_active'] and certificate_exact(supp,a['masktest'][ii],minimum)[0]==r.min_deletions_to_suppress
 return {'n_train':len(ids_tr),'n_cal':ncal,'n_test':ntest,'scenario_count':len(metadata),'random_mask_replicates':len(prim),
         'independent_monotonicity_subsets':counter,'all_saved_flags_recomputed':True,'all_paired_point_statistics_checked':True,
         'all_original_MCW_training_calibration_cutoffs_recomputed':True,'reproduced_original_global_max_percentages':rates,
         'exact_robustness_recomputed_on_diffuse_alpha':int(selected.flagged.sum())}


# All comparator curves are computed from one fixed calibration cutoff each.
def verify_joint_frontier():
 tab=pd.read_csv(OUT/'joint_decision_frontier.csv')
 assert set(tab.method)=={'global_max','alpha_max','mcws_morph_floor075'}
 assert set(tab.cohort)=={'DORTMUND','LEMON'}
 assert set(tab.additional_adversarial_losses)=={0,1,2,3,5,10,19}
 for (co,method,target),grp in tab.groupby(['cohort','method','target']):
  grp=grp.sort_values('additional_adversarial_losses');a=grp.worst_case_detection_pct.to_numpy()
  assert np.all(np.diff(a)<=1e-9) and np.all((a>=0)&(a<=100))
  assert np.all(grp.worst_case_assessment_coverage_pct.to_numpy()>=0)
  assert abs(grp.iloc[0].natural_alert_fraction_pct-a[0])<1e-9
  if method=='mcws_morph_floor075':
   source=pd.read_csv(OUT/f'{co.lower()}_exact_robustness_certificates.csv')
   z=source[source.target==target].min_deletions_to_suppress.to_numpy()
   for k,v in zip(grp.additional_adversarial_losses,a):assert abs(100*np.mean(z>k)-v)<1e-9
 return {'source_comparison_rows':len(tab),'candidate_methods':3,'all_curve_monotonicity_checked':True,'mcws_certificates_reconciled':True}

if __name__=='__main__':
 prov=json.loads((DATA/'PROVENANCE.json').read_text());hashes={}
 for name,hash_ in prov['input_sha256'].items():
  got=compute_hash(DATA/name);assert hash_==got,name;hashes[name]=got
 result={'inputs_sha256_verified':len(hashes),'small_hypergraph_exhaustive_hitting_set_checks':verify_hitting(),'joint_frontier':verify_joint_frontier()}
 for cohort in ['dortmund','lemon']:
  result[cohort]=verify_cohort(cohort)
 (OUT/'verification.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result,indent=2))
