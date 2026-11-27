"""Exact worst-case certificate comparison for original / alpha-only / MCWS scores.

This is retrospective and the illustrative decision floors were selected post hoc.
It is a deterministic finite-probe decision frontier, NOT a new coverage theorem.
"""
from pathlib import Path
import numpy as np,pandas as pd
from mcws_core import MCWSModel,tolerance_threshold
from run_study import make_shifts
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data';RES=ROOT/'results'
rows=[]
for key,r in [('dortmund',32),('lemon',31)]:
 a=np.load(DATA/f'{key}_inputs.npz');n=len(a['ztest']);channels=len(a['channel_names']);mask=a['masktest'];nobs=mask.sum(axis=1)
 m=MCWSModel(tuple(str(s) for s in a['channel_names']),a['location'],a['covariance'],r)
 cal,_=m.scores(a['zcal'],a['maskcal'])
 shifts,labels=make_shifts(a['channel_names'],a['sparse_indices'])
 precomp=pd.read_csv(RES/f'{key}_exact_robustness_certificates.csv')
 for name in ('global_max','alpha_max','mcws_morph_floor075'):
  cutoff=tolerance_threshold(cal[name][:,0])[0]
  for target in ('reference','alpha_diffuse_plus','alpha_sparse_plus','exponent_diffuse_plus','offset_diffuse_plus'):
   zz=a['ztest']+shifts[labels.index(target)]
   scores,_=m.scores(zz,mask);flagged=scores[name][:,0]>cutoff
   if name=='mcws_morph_floor075':
    tab=precomp[precomp.target==target].sort_values('participant_index')
    assert np.array_equal(flagged,tab.flagged.to_numpy())
    radius=tab.min_deletions_to_suppress.to_numpy()
   else:
    active=np.abs(np.where(mask[:, :,None],zz.reshape(n,channels,3),0.))
    if name=='alpha_max':single=active[:,:,2]>cutoff
    else:single=np.any(active>cutoff,axis=2)
    assert np.array_equal(flagged,single.any(axis=1)&(nobs>=r))
    radius=np.where(flagged,np.minimum(single.sum(axis=1),nobs-r+1),0)
   for k in (0,1,2,3,5,10,19):
    rows.append({'cohort':key.upper(),'method':name,'target':target,'additional_adversarial_losses':k,
                 'worst_case_detection_pct':100*np.mean(radius>k),
                 'worst_case_assessment_coverage_pct':100*np.mean(nobs-k>=r),
                 'natural_alert_fraction_pct':100*np.mean(flagged),
                 'n_participants':n})
df=pd.DataFrame(rows);df.to_csv(RES/'joint_decision_frontier.csv',index=False)
print(df[(df.additional_adversarial_losses==3)&df.target.isin(['reference','alpha_diffuse_plus','alpha_sparse_plus','exponent_diffuse_plus'])].pivot_table(index=['cohort','method'],columns='target',values='worst_case_detection_pct').round(2).to_string())
print('Finished exact all-method adversarial analysis')
