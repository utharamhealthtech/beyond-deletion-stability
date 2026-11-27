"""Report-facing summaries, paired participant bootstrap, exact adversarial curves."""
from pathlib import Path
import numpy as np,pandas as pd,json
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';R.mkdir(exist_ok=True)
ROWS=[];COMPS=[];CURVES=[];EO=[]
for key,n in [('dortmund',182),('lemon',59)]:
 data=np.load(R/f'{key}_paired_primary.npz');f=data['flags'];names=list(data['outcomes']);mnames=list(data['methods']);individual=f.mean(axis=0)
 mnames_keep=['global_max','alpha_max','alpha_local3','mcws_morph_floor075','mcws_morph_floor100','mcws_multifamily']
 targets={'reference':['reference'],'alpha_diffuse':['alpha_diffuse_minus','alpha_diffuse_plus'],
   'alpha_sparse':['alpha_sparse_minus','alpha_sparse_plus'],
   'exponent_diffuse':['exponent_diffuse_minus','exponent_diffuse_plus'],
   'offset_diffuse':['offset_diffuse_minus','offset_diffuse_plus'],
   'alpha_posterior':['alpha_posterior_minus','alpha_posterior_plus'],
   'alpha_lateralized':['alpha_lateralized_minus','alpha_lateralized_plus']}
 z=np.stack([individual[:,[names.index(v) for v in vs],:].mean(axis=1) for vs in targets.values()],axis=1)
 rng=np.random.default_rng(20261112+len(key));w=rng.multinomial(n,np.full(n,1/n),size=5000)
 for i,tar in enumerate(targets):
  for met in mnames_keep:
   v=z[:,i,mnames.index(met)];lo,hi=np.quantile(w@v/n,[.025,.975])
   ROWS.append({'cohort':key.upper(),'method':met,'target':tar,'rate_pct':100*v.mean(),'boot_lo_pct':100*lo,'boot_hi_pct':100*hi,'n_people':n,'n_erasure_orders':20})
  for other in ['global_max','alpha_max']:
   a=z[:,i,mnames.index('mcws_morph_floor075')];b=z[:,i,mnames.index(other)]
   d=a-b;lo,hi=np.quantile(w@d/n,[.025,.975])
   COMPS.append({'cohort':key.upper(),'target':tar,'comparison':'MCWS floor075 minus '+other,'difference_pp':100*d.mean(),'boot_lo_pp':100*lo,'boot_hi_pp':100*hi})
 # Exact worst-case per-person adversary, independent target choice for each report.
 cert=pd.read_csv(R/f'{key}_exact_robustness_certificates.csv')
 for tar,df in cert.groupby('target'):
  for k in range(0,int(np.max(df.assessment_gate_count).item())+1):
   CURVES.append({'cohort':key.upper(),'target':tar,'removed_by_adversary':k,
                  'worst_case_detection_pct':100*float((df.min_deletions_to_suppress>k).mean()),
                  'people_n':len(df)})
 if key=='dortmund':
  met='mcws_morph_floor075'; d=pd.read_csv(R/'dortmund_eyes_open_state_metrics.csv')
  for method in ['global_max','alpha_max',met]:
   for k in [0,6,13,19,31]:
    df=d[(d.method==method)&(d.mechanism=='random')&(d.removed_channels==k)]
    EO.append({'method':method,'removed_channels':k,'eyes_open_alert_pct':100*float(df.rate.mean()),
               'assessment_coverage_pct':100*float(df.coverage.mean()),'mask_orders_n':len(df)})
for name,rows in [('primary_summary.csv',ROWS),('paired_contrasts.csv',COMPS),('adversarial_certified_curve.csv',CURVES),('real_state_eyes_open_curve.csv',EO)]:
 pd.DataFrame(rows).to_csv(R/name,index=False)
print('Primary summary:')
print(pd.DataFrame(ROWS).query("method in ['global_max','alpha_max','mcws_morph_floor075','mcws_multifamily'] and target in ['reference','alpha_diffuse','alpha_sparse','exponent_diffuse','offset_diffuse']").pivot_table(index=['cohort','method'],columns='target',values='rate_pct').round(2).to_string())
print('\nPaired contrasts:')
print(pd.DataFrame(COMPS).query("target in ['alpha_diffuse','alpha_sparse','exponent_diffuse']").round(2).to_string(index=False))
print('\nReal state EO rates:')
print(pd.DataFrame(EO).round(2).to_string(index=False))
