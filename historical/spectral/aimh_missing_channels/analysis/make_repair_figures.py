"""Publication figures from the frozen repair summaries; no recomputation."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
COLORS={'maximum':'#0072B2','zero_fill':'#D55E00','marginal':'#009E73','dimension_adjusted':'#CC79A7'}
LABELS={'maximum':'Maximum','zero_fill':'Zero fill','marginal':'Marginal distance','dimension_adjusted':'Dimension adjusted'}


def make(summary_path,out):
    out.mkdir(parents=True,exist_ok=True)
    s=pd.read_csv(summary_path)
    plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'ps.fonttype':42,'font.size':7.3,'axes.labelsize':7.3,
        'axes.titlesize':8.3,'xtick.labelsize':6.7,'ytick.labelsize':6.7,
        'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6})
    for subset in ['all','originally_complete']:
        data=s.query('mechanism == "random" and rule == "tolerance" and subset == @subset')
        if data.empty:continue
        fig,axes=plt.subplots(2,3,figsize=(5.2,3.8),sharex=True)
        for row,regime in enumerate(['frozen_natural','matched_mechanism']):
            for col,(metric,title) in enumerate([('reference','Reference alerts'),('diffuse_detection','Diffuse detection'),('sparse_detection','Sparse detection')]):
                ax=axes[row,col]
                for method in LABELS:
                    g=data.query('regime == @regime and method == @method').sort_values('removed_channels')
                    x=g.removed_channels.to_numpy();y=100*g[metric].to_numpy()
                    ax.plot(x,y,color=COLORS[method],marker='o',ms=2.8,lw=1.15,label=LABELS[method])
                    ax.fill_between(x,100*g[metric+'_ci95_low'],100*g[metric+'_ci95_high'],
                                    color=COLORS[method],alpha=.10,lw=0)
                if row==0:ax.set_title(title,pad=5)
                if row==1:ax.set_xlabel('Channels removed')
                ax.set_xticks(x);ax.grid(axis='y',alpha=.16,lw=.5)
                ax.set_ylabel('%',labelpad=1)
                if col==0:
                    ax.axhline(5,color='#6E6E6E',ls=':',lw=.8)
                    ax.set_ylim(0,65 if row==0 else 12)
                else:ax.set_ylim(-1,104)
                ax.text(.02,1.01,chr(ord('A')+row*3+col),transform=ax.transAxes,va='bottom',fontweight='bold',fontsize=8)
        fig.text(.008,.69,'Frozen thresholds',rotation=90,va='center',fontsize=8,fontweight='bold')
        fig.text(.008,.29,'Matched thresholds',rotation=90,va='center',fontsize=8,fontweight='bold')
        h,l=axes[0,0].get_legend_handles_labels()
        fig.legend(h,l,loc='upper center',ncol=2,bbox_to_anchor=(.52,1.015),frameon=False,fontsize=7.4,
                   columnspacing=1.7,handlelength=1.7)
        fig.subplots_adjust(left=.105,right=.992,bottom=.105,top=.86,wspace=.37,hspace=.29)
        stem='random_repair_tradeoffs_'+subset
        fig.savefig(out/(stem+'.pdf'),bbox_inches='tight')
        fig.savefig(out/(stem+'.png'),dpi=300,bbox_inches='tight')
        plt.close(fig)
    # Main-paper figure sized natively for a 12.2-cm LNCS text width.
    data=s.query('mechanism == "random" and rule == "tolerance" and subset == "all"')
    fig,axes=plt.subplots(2,2,figsize=(12.2/2.54,3.55),sharex=True)
    for col,regime in enumerate(['frozen_natural','matched_mechanism']):
        for row,metric in enumerate(['reference','diffuse_detection']):
            ax=axes[row,col]
            for method in LABELS:
                g=data.query('regime == @regime and method == @method').sort_values('removed_channels')
                x=g.removed_channels.to_numpy()
                ax.plot(x,100*g[metric],color=COLORS[method],marker='o',ms=3,lw=1.25,label=LABELS[method])
                ax.fill_between(x,100*g[metric+'_ci95_low'],100*g[metric+'_ci95_high'],color=COLORS[method],alpha=.11,lw=0)
            if row==0:ax.set_title('Frozen thresholds' if col==0 else 'Matched thresholds',pad=5)
            else:ax.set_xlabel('Channels removed')
            ax.set_ylabel('Reference alerts (%)' if row==0 else 'Diffuse detection (%)')
            ax.set_xticks(x);ax.grid(axis='y',alpha=.16,lw=.5)
            if row==0:
                ax.axhline(5,color='#6E6E6E',ls=':',lw=.8)
                ax.set_ylim(0,65 if col==0 else 12)
            else:ax.set_ylim(-1,104)
            ax.text(.035,.96,chr(ord('A')+row*2+col),transform=ax.transAxes,va='top',fontweight='bold',fontsize=8)
    h,l=axes[0,0].get_legend_handles_labels()
    fig.legend(h,l,loc='upper center',ncol=2,bbox_to_anchor=(.53,1.015),frameon=False,fontsize=7.3,columnspacing=1.7,handlelength=1.7)
    fig.subplots_adjust(left=.12,right=.99,bottom=.12,top=.86,wspace=.36,hspace=.20)
    for extension in ['pdf','png']:fig.savefig(out/('figure_missing_channel_main.'+extension),dpi=300,bbox_inches='tight')
    plt.close(fig)
    caption=(
      'Dortmund missing-channel repair tradeoffs. Four fixed scores are evaluated '
      'under 20 prespecified shared random channel-removal orders. The top row '
      'uses natural-mask calibration thresholds; the bottom row recalibrates '
      'each removal mapping separately with one score per calibration person. '
      'All rules target a 5% reference-alert cap at 95% calibration confidence. '
      'Shading is descriptive 95% participant-bootstrap uncertainty conditional '
      'on fitting, calibration and the 20 fixed orders, with conservative guards '
      'for constant responses. The dotted reference line marks 5%, not a test '
      'of coverage. Calibration guarantees apply to each matched procedure '
      'separately, not simultaneously across the menu. For fixed maximum and '
      'raw marginal scores, pointwise erasure monotonicity also preserves '
      'the original unconditional reference-risk cap. Diffuse/sparse detection '
      'averages the two signs of 3-SD alpha perturbations; removed targets '
      'remain removed. The all-participant plot uses n=182 and counts '
      'abstentions as zero alerts and zero detections. Assessment coverage is '
      '100%, 98.35%, 96.70%, 95.05% and 51.65% at 0,6,13,19 and31 removed '
      'channels. The originally complete plot uses n=94, all assessed at '
      'every removal level, so it isolates scoring behavior from abstention. '
      'The covariance repair reduces artifactual reference alerts but exhibits '
      'markedly different responses to diffuse and sparse directions. These '
      'are synthetic responses, not diagnostic sensitivities.'
    )
    main_caption=(
      'Missing-channel repair on 182 Dortmund evaluation participants. '
      'Columns compare frozen natural-mask thresholds with thresholds '
      'recalibrated separately for each declared removal mapping; rows show '
      'reference alerts and diffuse +/-3-SD alpha perturbation detection. '
      'Each point averages 20 fixed shared random removal orders within each '
      'person. Shading gives descriptive 95% participant-bootstrap intervals '
      'conditional on fitting, calibration and those orders, with constant-value '
      'event guards. All thresholds use alpha=.05 and delta=.05. The reference '
      'axes have different ranges; dotted lines mark 5%. Assessment coverage '
      'is 100%,98.35%,96.70%,95.05% and51.65% at 0,6,13,19 and31 removals; '
      'unassessed reports count as zero alerts and zero detections. The drop '
      'at31 therefore includes substantial abstention. Every matched mapping '
      'is calibrated separately; no simultaneous guarantee across this menu '
      'is asserted. Fixed maximum and raw marginal scores additionally inherit '
      'their original unconditional reference cap by deletion monotonicity. '
      'Sparse detection and the no-abstention complete94 analysis are in '
      'supplementary figures. Synthetic detection is not clinical sensitivity.'
    )
    (out/'main_figure_caption.txt').write_text(main_caption+'\n')
    (out/'figure_captions.txt').write_text('SIX-PANEL SUPPLEMENTARY FIGURES\n'+caption+'\n')
    manifest={'source_summary_sha256':hashlib.sha256(summary_path.read_bytes()).hexdigest(),
              'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'figures':[p.name for p in sorted(out.iterdir()) if p.suffix in ['.pdf','.png']]}
    (out/'figure_provenance.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--summary',type=Path,default=ROOT/'results/dortmund/summary.csv')
    p.add_argument('--out',type=Path,default=ROOT/'figures');a=p.parse_args();make(a.summary,a.out)
