#!/usr/bin/env python3
"""Plot verified original-policy outcome counts; no estimates are fitted."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'figures'
OUT.mkdir(exist_ok=True)
d = pd.read_csv(ROOT / 'results/counts_by_condition.csv')
d = d[(d.policy == 'frozen_spatial_hybrid') & (d.deletion_rate > 0)]
conditions = [(r,m) for r in (.15,.30,.45) for m in ('random','spatial_cap')]
colors = ['#33658A','#B93A32','#D6A335','#B9BFC5']
columns = ['retained_positive','silent_omissions','intercepted_omissions','unavailable_positive']
labels = ['Positive alert retained','Negative issued as REPORT','Omission sent to QUALIFY','Assessment unavailable']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig, axes = plt.subplots(2,2,figsize=(12.4,8.6),sharey=True)
for ax,(cohort,state) in zip(axes.ravel(), [('R8','EO'),('R8','EC'),('R9','EO'),('R9','EC')]):
    rows = pd.DataFrame([d[(d.cohort==cohort)&(d.state==state)&(d.deletion_rate==r)&(d.mechanism==m)].iloc[0] for r,m in conditions])
    values = rows[columns].to_numpy(float) / rows.reference_positive_cases.to_numpy(float)[:,None]*100
    assert np.allclose(values.sum(axis=1),100)
    bottom = np.zeros(6)
    for j,(name,color,label) in enumerate(zip(columns,colors,labels)):
        ax.bar(np.arange(6), values[:,j], bottom=bottom, width=.76, color=color, edgecolor='white',linewidth=.5,label=label)
        if name=='silent_omissions':
            for k,v in enumerate(values[:,j]):
                if v>=3:
                    label_value=(Decimal(int(rows.iloc[k][name]))*100/Decimal(int(rows.iloc[k].reference_positive_cases))).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
                    ax.text(k,bottom[k]+v/2,str(label_value),ha='center',va='center',color='white',fontsize=9,fontweight='bold')
        bottom += values[:,j]
    n=int(rows.n_reference_positive_participants.iloc[0])
    ax.set_title(f'{cohort}  |  {"Eyes open" if state=="EO" else "Eyes closed"}  |  {n} reference-positive recordings',loc='left',fontsize=11,fontweight='bold',pad=12)
    ax.set_xticks(np.arange(6),[f'{int(r*100)}%\n{"Random" if m=="random" else "Spatial"}' for r,m in conditions])
    ax.set_ylim(0,100);ax.set_yticks([0,25,50,75,100]);ax.set_axisbelow(True);ax.grid(axis='y',alpha=.2)
    ax.axvline(1.5,color='#777777',lw=.5,alpha=.3);ax.axvline(3.5,color='#777777',lw=.5,alpha=.3)
for ax in axes[:,0]: ax.set_ylabel('Reference-positive state–mask cases (%)')
fig.suptitle('Where unmasked EEG reference alerts go after electrode loss',x=.065,ha='left',y=.98,fontsize=16,fontweight='bold')
fig.text(.065,.932,'Frozen original spatial policy · 100 fixed deletion masks per condition · Exploratory post-hoc analysis',fontsize=10)
handles,_=axes[0,0].get_legend_handles_labels()
fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.037),ncol=2,frameon=False,fontsize=10,columnspacing=2.2)
fig.text(.065,.014,'Red labels show silent omission percentages. Ineligible assessments are separate from eligible negatives. The reference is not clinical ground truth.',fontsize=8.8)
fig.subplots_adjust(left=.075,right=.985,top=.87,bottom=.14,hspace=.35,wspace=.12)
fig.savefig(OUT/'alert_omission_fates.pdf')
fig.savefig(OUT/'alert_omission_fates.png',dpi=250)
print(OUT/'alert_omission_fates.pdf')
