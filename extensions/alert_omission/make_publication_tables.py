#!/usr/bin/env python3
"""Render analysis outputs as explicit-denominator publication tables."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd

ROOT = Path(__file__).resolve().parent
r = ROOT / 'results'
m = pd.read_csv(r / 'metrics_by_condition.csv')
c = pd.read_csv(r / 'counts_by_condition.csv')
keys = ['cohort', 'state', 'mechanism', 'deletion_rate', 'policy']
w = c.copy()
fields = ['estimate','ci95_low','ci95_high','numerator','denominator','bootstrap_undefined_replicates']
for metric,g in m.groupby('metric',sort=True):
    a = g[keys+fields].rename(columns={x:metric+'__'+x for x in fields})
    w = w.merge(a,on=keys,validate='one_to_one')
w.to_csv(r / 'publication_summary_all_conditions.csv',index=False)
rows=[]
def pct(value):
    return str((Decimal(str(value))*100).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
for _,x in c[c.deletion_rate>0].iterrows():
    k={key:x[key] for key in keys}
    mm=m
    for key,v in k.items(): mm=mm[mm[key]==v]
    row={**k,'reference_eligible_recordings':x.n_reference_eligible_participants,
         'reference_positive_recordings':x.n_reference_positive_participants,
         'reference_positive_state_mask_denominator':x.reference_positive_cases,
         'all_reference_eligible_state_mask_denominator':x.reference_eligible_cases}
    for name in ['eligible_omission_burden','silent_omission_burden','gate_interception_fraction',
                 'unavailable_positive_share','report_coverage','additional_gate_coverage_cost',
                 'omission_among_reported_negatives']:
        y=mm[mm.metric==name].iloc[0]
        row[name+'__count']=f'{int(y.numerator)}/{int(y.denominator)}'
        row[name+'__percent_95CI']=f'{pct(y.estimate)} [{pct(y.ci95_low)}, {pct(y.ci95_high)}]'
    rows.append(row)
pd.DataFrame(rows).to_csv(r / 'publication_table_percent_with_95CI.csv',index=False)

# Deliberately selected high-burden examples, not representative clinical cases.
use=['cohort','subject_id','state','policy','mechanism','deletion_rate','mask_ordinal',
     'reference_ok','reference_alert','available','alarm','action','n_present',
     'native_valid_selected_pairs','native_suprathreshold_pairs',
     'surviving_suprathreshold_pairs','margin','miss_risk']
subjects={'sub-NDARXE638NCB','sub-NDARLL572UP2'}
parts=[]
for chunk in pd.read_csv(r / 'state_mask_records.csv.gz',usecols=use,chunksize=100000):
    loc=chunk.subject_id.isin(subjects)&(chunk.state=='EC')&\
        (chunk.policy=='frozen_spatial_hybrid')&(chunk.mechanism=='random')&(chunk.deletion_rate==.3)
    if loc.any(): parts.append(chunk.loc[loc])
pd.concat(parts,ignore_index=True).to_csv(r / 'illustrative_failure_case_masks.csv',index=False)
print('Publication tables and two illustrative mask-level case extracts written.')
