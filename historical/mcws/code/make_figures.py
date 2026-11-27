"""Generate analysis figures from executed CSV results; no chart data are invented."""
from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';F=ROOT/'figures';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150,'savefig.dpi':220})
# 1. Detectability by family, reveal alpha-priority loss
D=pd.read_csv(R/'primary_summary.csv');variants=[('global_max','Original all-feature maximum'),('alpha_max','Alpha-only maximum'),('mcws_morph_floor075','MCWS alpha-priority'),('mcws_multifamily','MCWS all-family (exploratory)')]
T=[('alpha_diffuse','Diffuse alpha'),('alpha_sparse','Focal alpha'),('exponent_diffuse','Diffuse exponent'),('offset_diffuse','Diffuse offset')]
fig,ax=plt.subplots(1,2,figsize=(12,4.15),sharey=True,constrained_layout=True)
for a,co in zip(ax,['DORTMUND','LEMON']):
 x=np.arange(len(T));w=.19
 for j,(name,lab) in enumerate(variants):
  vals=[D[(D.cohort==co)&(D.method==name)&(D.target==t)].rate_pct.iloc[0] for t,_ in T]
  a.bar(x+(j-1.5)*w,vals,w,label=lab if a is ax[0] else None,alpha=.91)
 a.set_xticks(x,[lab.replace(' ','\n',1) for _,lab in T]);a.set_ylim(0,108);a.set_title(f'{co.title()}  |  {182 if co=="DORTMUND" else 59} participants',weight='bold')
 a.grid(axis='y',alpha=.14);a.set_axisbelow(True)
ax[0].set_ylabel('Detection of synthetic ±3-SD shifts (%)')
fig.legend([lab for _,lab in variants],loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,-.09))
fig.suptitle('An alpha-focused gain does not imply general EEG superiority',weight='bold',y=1.03)
fig.savefig(F/'01_detection_by_feature_family.png',bbox_inches='tight');plt.close(fig)

# 2. Structural robustness: chance random vs adversarial deletion on natural masks
A=pd.read_csv(R/'adversarial_certified_curve.csv');fig,axes=plt.subplots(1,2,figsize=(11.3,4.4),sharey=True,constrained_layout=True)
for ax,co in zip(axes,['DORTMUND','LEMON']):
 for tar,lab in [('alpha_diffuse_plus','Distributed alpha (+3 SD)'),('alpha_sparse_plus','Focal alpha (+3 SD)')]:
  dd=A[(A.cohort==co)&(A.target==tar)];ax.plot(dd.removed_by_adversary,dd.worst_case_detection_pct,lw=2.1,label=lab)
 ax.set_xlim(0,20);ax.set_ylim(-2,105);ax.set_xticks([0,1,2,3,5,10,15,20]);ax.axvline(3,ls=':',color='#777777',alpha=.65)
 ax.set_xlabel('Additional, adversarially chosen electrodes deleted')
 ax.set_title(co.title(),weight='bold');ax.grid(axis='y',alpha=.18)
axes[0].set_ylabel('Exact worst-case detection rate (%)')
fig.legend(loc='lower center',ncol=2,bbox_to_anchor=(.5,-.20),frameon=False)
fig.suptitle('Exact robustness certificate: focal evidence collapses after 3 targeted losses',weight='bold',y=1.025)
fig.savefig(F/'02_exact_adversarial_robustness.png',bbox_inches='tight');plt.close(fig)

# 3. Random and spatially targeted erasures, 19/18 removals
fig,axes=plt.subplots(1,2,figsize=(11.5,4.45),sharey=True,constrained_layout=True)
for ax,co,level in zip(axes,['Dortmund','LEMON'],[19,18]):
 d=pd.read_csv(R/f'{co.lower()}_frozen_curve.csv')
 types=['random','anterior','posterior','low_fit_quality'];x=np.arange(len(types));w=.22
 for j,(meth,lab) in enumerate([('global_max','Original maximum'),('alpha_max','Alpha-only maximum'),('mcws_morph_floor075','MCWS alpha-priority')]):
  vals=[100*d[(d.method==meth)&(d.target=='alpha_sparse')&(d.mechanism==t)&(d.removed_channels==level)].rate.iloc[0] for t in types]
  ax.bar(x+(j-1)*w,vals,w,label=lab if co=='Dortmund' else None)
 ax.set_xticks(x,['Random','Anterior','Posterior','Lowest fit $R^2$']);ax.set_ylim(0,108)
 ax.set_title(f'{co} | {level} deleted channels',weight='bold');ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
axes[0].set_ylabel('Focal alpha perturbation detected (%)')
fig.legend(loc='lower center',ncol=3,bbox_to_anchor=(.5,-.09),frameon=False)
fig.suptitle('Spatial missingness mechanism changes measured detection',weight='bold',y=1.025)
fig.savefig(F/'03_spatial_erasure_mechanisms.png',bbox_inches='tight');plt.close(fig)

# 4. Real state comparison
E=pd.read_csv(R/'real_state_eyes_open_curve.csv');fig,ax=plt.subplots(figsize=(8.9,4.35),constrained_layout=True)
for met,lab in [('global_max','Original maximum'),('alpha_max','Alpha-only maximum'),('mcws_morph_floor075','MCWS alpha-priority')]:
 d=E[E.method==met].sort_values('removed_channels');ax.plot(d.removed_channels,d.eyes_open_alert_pct,marker='o',label=lab,lw=2)
ax2=ax.twinx();ax2.plot(E[E.method=='global_max'].removed_channels,E[E.method=='global_max'].assessment_coverage_pct,marker='s',ls='--',lw=1.7,color='#777777',label='Assessed (%)');ax2.set_ylim(0,105)
ax.set_xlabel('EEG channels removed after feature extraction');ax.set_ylabel('EEG eyes-open report flagged (%)');ax2.set_ylabel('EEG eyes-open reports assessed (%)')
ax.set_ylim(0,17);ax.set_xticks([0,6,13,19,31]);ax.grid(axis='y',alpha=.15)
lines,labels=ax.get_legend_handles_labels();l2,lb2=ax2.get_legend_handles_labels()
ax.legend(lines+l2,labels+lb2,ncol=2,loc='upper right',frameon=False,fontsize=8)
ax.set_title('Real, independent eyes-open EEG state | Dortmund n=182\nNot a disease or clinical diagnostic endpoint',weight='bold')
fig.savefig(F/'04_real_eyes_open_state_change.png',bbox_inches='tight');plt.close(fig)
print('\n'.join(f'{p.name}: {p.stat().st_size} bytes' for p in F.glob('*.png')))
