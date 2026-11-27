from pathlib import Path
import math, json, re
from xml.sax.saxutils import escape
import numpy as np
import pandas as pd
from scipy.stats import binom
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parent; R=ROOT/'results'; O=ROOT/'deliverables'; F=ROOT/'figures'
O.mkdir(exist_ok=True);F.mkdir(exist_ok=True)
fontroot=Path(matplotlib.get_data_path())/'fonts/ttf'
for name,file in [('D','DejaVuSans.ttf'),('DB','DejaVuSans-Bold.ttf'),('DI','DejaVuSans-Oblique.ttf')]:
 pdfmetrics.registerFont(TTFont(name,str(fontroot/file)))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='DI',boldItalic='DB')
NAVY=colors.HexColor('#163A51');TEAL='#157F87';ORANGE='#B66428';GRAY=colors.HexColor('#D4DEE4')
W=A4[0]-92
S={
 'title':ParagraphStyle('title',fontName='DB',fontSize=24,leading=29,spaceAfter=15,textColor=NAVY),
 'h1':ParagraphStyle('h1',fontName='DB',fontSize=19,leading=24,spaceAfter=13,textColor=NAVY),
 'h2':ParagraphStyle('h2',fontName='DB',fontSize=11.5,leading=16,spaceBefore=9,spaceAfter=6),
 'body':ParagraphStyle('body',fontName='D',fontSize=10,leading=14,spaceAfter=8),
 'small':ParagraphStyle('small',fontName='D',fontSize=8.6,leading=12,spaceAfter=7,textColor=colors.HexColor('#435462')),
 'cell':ParagraphStyle('cell',fontName='D',fontSize=8.7,leading=11.5),
 'head':ParagraphStyle('head',fontName='DB',fontSize=8.7,leading=11.5,textColor=colors.white),
 'math':ParagraphStyle('math',fontName='D',fontSize=10.2,leading=16,spaceBefore=5,spaceAfter=9,leftIndent=11),
}
story=[]
def p(t,style='body'):story.append(Paragraph(t,S[style]))
def h(t):p(t,'h2')
def page(t):
 if story:story.append(PageBreak())
 p(t,'h1')
def table(headers,rows,widths):
 ww=[W*x/sum(widths) for x in widths]
 data=[[Paragraph(escape(str(x)),S['head']) for x in headers]]
 data += [[Paragraph(escape(str(x)),S['cell']) for x in row] for row in rows]
 t=Table(data,colWidths=ww,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('GRID',(0,0),(-1,-1),.35,GRAY),
  ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F3F6F8')]),('VALIGN',(0,0),(-1,-1),'TOP'),
  ('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
 story.extend([t,Spacer(1,9)])
def pc(v,d=2):return f'{100*v:.{d}f}%'
meta=json.loads((ROOT/'completion_record.json').read_text())
loss=pd.read_csv(R/'paired_detection_costs.csv')
grid=pd.read_csv(R/'assurance_grid_m199.csv')
cost=pd.read_csv(R/'illustrative_expected_costs.csv')
# Independent numeric reconstruction of the elementary joint bound.
m=199;k=195;n=182;alpha=.05;total_error=.05
failure=float(binom.sf(k-1,m,1-alpha))
failure_sum=sum(math.comb(m,j)*(1-alpha)**j*alpha**(m-j) for j in range(k,m+1))
assert abs(failure-failure_sum)<1e-14
mean=float(loss.loc[loss.pattern=='diffuse_alpha','tolerance_sign_averaged_detection'].iloc[0])
delta_detect=total_error-failure
lower=mean-math.sqrt(math.log(1/delta_detect)/(2*n))
assert lower>.5 and lower<.6
# Figure: descriptive menu, not selected on the reused evaluation cohort.
labels=['Ordinary','90%','95%','97.5% / 99%','99.5%']
rows=[grid[grid.method=='ordinary'].iloc[0]]+[grid[(grid.method=='tolerance')&(grid.nominal_delta==d)].iloc[0] for d in [.1,.05,.01,.005]]
x=np.arange(len(rows))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(8.0,3.9))
for col,label,c in [('diffuse_alpha_3sd_response','Diffuse alpha',TEAL),('sparse_alpha_3sd_response','Sparse alpha',ORANGE)]:
 ax.plot(x,[100*r[col] for r in rows],marker='o',lw=2.2,color=c,label=label)
ax.axhline(50,color='#87949C',lw=1,ls=':')
ax.text(4.08,50,'50% benchmark',va='center',fontsize=8,color='#66747D')
ax.scatter([2],[100*rows[2]['diffuse_alpha_3sd_response']],s=100,facecolors='white',edgecolors=TEAL,lw=2,zorder=4)
ax.set_xticks(x,labels);ax.set_ylim(30,80);ax.set_xlim(-.15,5.0)
ax.set_ylabel('Detection of paired-sign 3-SD shifts (%)')
ax.set_xlabel('Calibration rule / required calibration confidence')
ax.grid(axis='y',alpha=.15);ax.legend(loc='upper right',frameon=False)
fig.tight_layout();fig.savefig(F/'assurance_detection_frontier.png',dpi=220,bbox_inches='tight');fig.savefig(F/'assurance_detection_frontier.pdf',bbox_inches='tight');plt.close(fig)

p('Choosing calibration assurance','title')
p('Detection costs, decision criteria and a focused research upgrade','h2')
p('Prepared for Abhijith Sunil | MetroMind | 6 November 2026','small')
p('<b>Recommendation.</b> Preserve the completed study. Add an explicit decision rule based on the reference-alert cap, confidence and minimum useful detection. To improve originality, make a carefully evaluated missing-channel failure-and-repair study the principal extension, with credible comparators and independent EEG validation. A general assurance-versus-utility framework already exists in the literature [1-5].')
h('The immediate answer')
p('Choose the stronger guarantee when a fixed deployed reference system must meet an explicit alert-rate requirement with stated confidence over calibration samples. Require it to retain sufficient detection for the intended task. A larger confidence number is not automatically a better operational choice, and it does not protect against an unmodelled change of population, recording state or processing.')
table(['Decision','Meaning','Required input'],[
 ['Alert cap α','Maximum reference-report exceedance probability','Specify which error matters and why'],
 ['Calibration error budget δ','Chance that calibration produces a rule whose reference-alert probability exceeds the cap','Choose assurance appropriate to intended use'],
 ['Detection floor β','Minimum response under a defined target distribution','Specify task and minimum useful performance before selection'],
 ],[.95,2.2,1.8])
h('New paired analysis of the existing study')
ref=meta['reference'];rows=[]
rows.append(['Reference alerts',f"{ref['ordinary_flags']}/182",f"{ref['tolerance_flags']}/182",'1.10 pp fewer','0.13-3.91 pp'])
for _,r in loss.iterrows():
 rows.append(['Diffuse 3-SD' if r.pattern=='diffuse_alpha' else 'Sparse 3-SD',pc(r.ordinary_sign_averaged_detection),pc(r.tolerance_sign_averaged_detection),f'{100*r.paired_detection_loss:.2f} pp lost',f'{100*r.paired_loss_ci95_low:.2f}-{100*r.paired_loss_ci95_high:.2f} pp'])
table(['Outcome','Ordinary','Stronger','Paired change','95% interval'],rows,[1.25,.8,.8,1.1,1.1])
p('The independent unit is 182 people. Positive and negative perturbations are averaged within each participant; 364 signed copies are not 364 independent people. Detection-loss intervals use 10,000 paired participant bootstrap draws, conditional on the original fitted model and calibration. The reference reduction is a nested paired event with an exact interval.','small')
p('<b>Status:</b> these additional calculations are post hoc reuse of the existing evaluation data. The original manuscript, protocol, data and results were unchanged. No clinical sensitivity, patient benefit or new cohort was measured.','small')

page('1. The price of stronger assurance')
p('The entire menu below uses the same maximum score, 199 calibration participants and the same 182 evaluation participants. The target reference risk remains α=.05. Only the required calibration confidence changes.')
img=Image(str(F/'assurance_detection_frontier.png'));ratio=img.imageHeight/img.imageWidth
story.extend([Image(str(F/'assurance_detection_frontier.png'),width=W,height=W*ratio),Spacer(1,8)])
rows=[]
for lab,r in zip(labels,[grid[grid.method=='ordinary'].iloc[0]]+[grid[(grid.method=='tolerance')&(grid.nominal_delta==d)].iloc[0] for d in [.1,.05,.01,.005]]):
 rows.append([lab,int(r.selected_rank),f'{r.threshold:.3f}',f'{int(r.heldout_reference_alerts)}/182',pc(r.diffuse_alpha_3sd_response,1),pc(r.sparse_alpha_3sd_response,1)])
table(['Rule / confidence','Rank','Cutoff','Ref. alerts','Diffuse','Sparse'],rows,[1.45,.5,.65,.9,.75,.75])
p('Ordinary calibration is a marginal guarantee; its row is not a stated 95% calibration-confidence rule. The 97.5% and 99% requests coincide here because order-statistic ranks are discrete. A stricter request can leave the threshold unchanged until the next rank is needed.')
p('At 99.5% requested confidence, diffuse detection falls to 49.18%, below the original 50% statistical benchmark at the point estimate. At 95%, it is 63.46%. The table provides no universal reason to prefer either confidence level; that decision requires a detection floor and a use-case justification.')
h('What these curves cannot establish')
p('All rows reuse one evaluation cohort and are dependent. We did not select a new setting from the table. A decision selected after seeing these curves needs selection-aware inference and a new independent evaluation. The exact tolerance law also relies on independent same-distribution calibration and future reference observations [1].')
p('Figure and table computed from frozen study outputs with ChatGPT assistance. These are synthetic perturbation responses, not diagnostic sensitivities.','small')

page('2. How much detection loss is acceptable?')
p('There is no defensible universal percentage. First require an absolute minimum useful detection level. Where a cost model is meaningful, relate the tolerated loss to the reduction in reference alerts and the consequences of each outcome.')
h('A transparent illustrative calculation')
p('Let π be a hypothetical fraction of perturbed/actionable reports, c<sub>A</sub> the cost of an unperturbed reference alert, and c<sub>M</sub> the cost of a missed perturbation. Let R and D denote reference-alert and perturbation-detection probabilities. Assign zero cost to the other two outcomes.')
p('L = (1 - π)c<sub>A</sub>R + πc<sub>M</sub>(1 - D)','math')
p('Write ΔR = R<sub>ordinary</sub> - R<sub>stronger</sub> and ΔD = D<sub>ordinary</sub> - D<sub>stronger</sub>. The stronger rule has no greater expected cost exactly when:')
p('πc<sub>M</sub>ΔD ≤ (1 - π)c<sub>A</sub>ΔR','math')
p('Equivalently, the acceptable detection loss satisfies:')
p('ΔD ≤ [(1 - π)c<sub>A</sub> / (πc<sub>M</sub>)] ΔR','math')
p('In the diffuse 3-SD comparison, the observed loss/reduction ratio is 7. The point-estimate break-even cost ratio is therefore c<sub>A</sub>/c<sub>M</sub> = 7π/(1 - π). For the sparse pattern, replace 7 by 5.')
rows=[]
for pi in [.01,.05,.10,.20]:
 d=cost[(cost.pattern=='diffuse_alpha')&(cost.illustrative_pi==pi)].iloc[0]
 s=cost[(cost.pattern=='sparse_alpha')&(cost.illustrative_pi==pi)].iloc[0]
 rows.append([pc(pi,0),f'{d.break_even_cFA_over_cMiss:.3f}',f'{s.break_even_cFA_over_cMiss:.3f}'])
table(['Hypothetical perturbed fraction','Diffuse break-even cA/cM','Sparse break-even cA/cM'],rows,[1.45,1.4,1.4])
p('The stronger rule has lower estimated cost above the displayed ratio; ordinary calibration has lower estimated cost below it. For example, at π=10%, the diffuse comparison favors stronger calibration at equal costs, but favors ordinary calibration if missing a target costs ten times as much as a reference alert.')
h('The numerical preference is uncertain')
p('The apparent benefit rests on only two avoided reference alerts. In 13.11% of paired bootstrap resamples, that reduction is zero, producing an unbounded upper loss/benefit ratio. Every evaluated equal-cost contrast has a 95% interval containing zero. These calculations illustrate how a decision would be made; they do not establish an economically or clinically preferred policy.')
p('π is not measured disease prevalence; the costs were not estimated from clinical practice. Synthetic detection is not clinical sensitivity. The model also omits any separate cost of violating a contractual risk cap; a hard cap should be enforced as a constraint.','small')

page('3. A conservative joint certificate')
p('An additional calculation is possible for the original fixed primary procedure and predefined diffuse 3-SD task. It uses established order-statistic and bounded-mean inequalities; it is not a new theorem [1,9].')
h('Keep the person as the independent unit')
p('For participant i, define Y<sub>i</sub> = (I<sub>i,+</sub> + I<sub>i,-</sub>)/2, so Y<sub>i</sub> lies in [0,1]. The observed mean is 0.63461538 for n=182. Conditional on the fitted reference and calibration threshold, independent evaluation people supply independent bounded observations.')
h('Allocate one total error budget')
p(f'The original rank k=195 among m=199 has reference-calibration failure bound δ<sub>F</sub> = Pr[Binomial(199,0.95) ≥ 195] = <b>{failure:.8f}</b>. Under continuous scores this rank-law value is exact; strict-exceedance ties are conservative.')
p(f'Use the remainder of a total .05 error budget for the detection statement: δ<sub>D</sub> = .05 - δ<sub>F</sub> = <b>{delta_detect:.8f}</b>. This allocation depends on the declared rank and target, not on choosing an endpoint after seeing its response.')
p('L<sub>D</sub> = mean(Y) - sqrt{log(1/δ<sub>D</sub>)/(2n)}','math')
p(f'L<sub>D</sub> = <b>{lower:.8f} = {100*lower:.2f}%</b>','math')
p('Hoeffding gives conditional detection-bound failure probability at most δ<sub>D</sub>. Averaging that statement over calibration and applying a union bound to the reference and detection failures yields:')
p('Pr<sub>C,E</sub>{R<sub>0</sub>(q<sub>C</sub>) ≤ .05 and D<sub>Q</sub>(q<sub>C</sub>) ≥ L<sub>D</sub>} ≥ .95','math')
h('Interpret the result precisely')
p('Under the assumptions, this confidence procedure has at least 95% joint repeated-sampling coverage. Its observed lower detection bound exceeds the original 50% benchmark. It does <b>not</b> certify a 60% detection floor. A bootstrap interval with a lower endpoint near 60.16% is a different inferential object and is not a finite-sample distribution-free certificate.')
p('The probability statement is over calibration and evaluation samples, conditional on training. It is not a posterior probability that both claims are true after observing these data, nor a guarantee about every finite future batch. No independence between the two failure events is required for the union bound; independence of the evaluation sample from training/calibration is required for the conditional Hoeffding argument.')
p('The target distribution Q includes the eligible population\u2019s distribution of quality masks. The guarantee is not additionally conditional on the particular masks observed in these 182 people.','small')
p('This certification analysis was added after the original results. It applies only to the originally fixed method and endpoint. Searching scores, thresholds, amplitudes, masks or target floors requires appropriate simultaneous or selection-aware control [2,3]. The stress distribution remains synthetic and has no established disease meaning.','small')

page('4. What would improve originality?')
p('<b>A decision curve alone is insufficient.</b> The deeper literature check identifies closer predecessors that should be added to the next manuscript revision. The existing paper remains an application study; changing its terminology will not create methodological novelty.')
table(['Established work','Implication for our claim'],[
 ['NP umbrella and NP-ROC [1]','High-confidence error control with power tradeoffs and order-statistic threshold choice already exists.'],
 ['Learn then Test / Pareto testing [2,3]','Joint risk constraints, candidate selection and utility optimization already exist.'],
 ['Operational conformal profiles [4]','A fixed-rule operational menu, independent auditing and cost-related decisions are already studied.'],
 ['EEG seizure calibration [5]','Risk-controlling calibration has already been evaluated in EEG; avoid a broad first-EEG claim.'],
 ['Missing-data conformal / multivariate scores [6-8]','Mask-aware validity and Mahalanobis-based handling of missing outputs are established research topics.'],
 ],[1.35,2.7])
h('The most promising feasible extension')
p('<b>Research question:</b> Can a method that explicitly handles missing channels prevent alerts introduced by the encoding of absent values while retaining a predefined detection floor and usable-report rate?')
p('Compare the maximum score, zero-filled covariance, and fair observed-subvector covariance scores using Σ<sub>OO</sub><super>-1</super>. Include both raw marginal distance and a dimension-adjusted missing-output score [8], plus justified imputation where appropriate. These methods are established; the contribution would be the EEG failure mechanism, repair costs and independent evaluation.')
p('Raw marginal distance decreases under deletion at a fixed cutoff. Dimension adjustment or quality-specific cutoffs need not preserve alert monotonicity. A newly triggered alert is therefore not automatically a defect: compare calibration, detection and information loss together.','small')
p('The existing 46.5% masking result is a strong lead, but it concerns an implementation we evaluated. We have not established that the same zero-filled precision calculation is common in clinical EEG products. A credible paper must avoid portraying a deliberately weak comparator as industry standard.')
h('What is needed beyond the current cohort')
p('Prespecify random, regional and quality-driven channel deletions; evaluate reference alerts, diffuse/sparse detection and abstention together; freeze the candidate methods before a new independent multichannel EEG evaluation. The existing 561 participants are development material for an adapted method. Re-splitting them or generating more masks does not produce independent-person confirmation.')
p('A matching external feature table has not been verified. A new public-cohort extraction/harmonization pass is a concrete additional task. It should be completed before promising a replicated repair or describing the manuscript as externally validated. This is a focused research extension, not a completed new result.','small')

page('5. Execution decisions and sources')
h('Recommended next revision')
for t in [
 '<b>1. Preserve the current paper as the baseline.</b> Add the paired detection-loss estimates, confidence menu and fixed-endpoint certificate as explicitly additional analyses. Update related work with the closer predecessors below.',
 '<b>2. Lock one substantive extension.</b> Make missing-channel failure and repair the central new experiment. Define the score implementations, masking mechanisms, candidate quality rules and stress magnitudes before the independent evaluation.',
 '<b>3. Specify success in advance.</b> Choose α, δ and β from the intended reporting task, plus a minimum assessed-report fraction if abstention is allowed. The existing 50% synthetic floor is a research benchmark, not a clinical standard.',
 '<b>4. Prevent denominator gaming.</b> Report assessment coverage separately. Count abstentions as zero detections for the end-to-end target response, and distinguish unconditional reference alerts from alerts conditional on accepted reports.',
 '<b>5. Keep selection valid.</b> Use a separate certification split or a valid simultaneous procedure. The current paired-sign outcomes are bounded participant averages, so do not apply a binomial test as if 364 copies were independent.',
 '<b>6. Report feasibility honestly.</b> If the required confidence and detection floor cannot both be demonstrated, report insufficient evidence or an unsuitable score. A failed certificate is not proof that every possible method is infeasible.'
]:p(t)
h('Sources checked for this decision note')
refs=[
 ('1','Tong, Feng & Li (2018). Neyman-Pearson classification algorithms and NP receiver operating characteristics. Science Advances.','https://doi.org/10.1126/sciadv.aao1659'),
 ('2','Angelopoulos et al. (2025). Learn then Test. Annals of Applied Statistics.','https://doi.org/10.1214/24-AOAS1998'),
 ('3','Laufer-Goldshtein et al. (2023). Efficiently Controlling Multiple Risks with Pareto Testing. ICLR.','https://arxiv.org/abs/2210.07913'),
 ('4','Zwart (2026). Conformal Tradeoffs: Operational Profiles Beyond Coverage. Preprint, v3.','https://arxiv.org/abs/2602.18045v3'),
 ('5','Segal et al. (2023). Utilizing risk-controlling prediction calibration to reduce false alarm rates in epileptic seizure prediction. Frontiers in Neuroscience.','https://doi.org/10.3389/fnins.2023.1184990'),
 ('6','Zaffran et al. (2023). Conformal Prediction with Missing Values. ICML.','https://proceedings.mlr.press/v202/zaffran23a.html'),
 ('7','Fan et al. (2026). Mask-Conditional Conformal Prediction. AISTATS.','https://proceedings.mlr.press/v300/fan26a.html'),
 ('8','Braun et al. (2026 revision). Multivariate Standardized Residuals for Conformal Prediction. Preprint, v4.','https://arxiv.org/abs/2507.20941v4'),
 ('9','Hoeffding (1963). Probability Inequalities for Sums of Bounded Random Variables. JASA.','https://doi.org/10.1080/01621459.1963.10500830'),
]
for num,t,url in refs:p(f'[{num}] <link href="{url}" color="#155D77">{escape(t)}</link>','small')
p('AI assistance: ChatGPT (OpenAI, GPT-6 Astra Pro) supported the analysis, literature checks and drafting. This note is not external peer review, a clinical recommendation, a revised conference submission or a new ethics determination.','small')

def footer(canvas,doc):
 canvas.saveState();canvas.setFont('D',7);canvas.setFillColor(colors.HexColor('#556773'))
 canvas.drawString(46,24,'EEG REFERENCE REPORTS | DECISION NOTE | 6 NOVEMBER 2026')
 canvas.drawRightString(A4[0]-46,24,str(doc.page));canvas.restoreState()
out=O/'AIMH2026_Calibration_Decision_Note.pdf'
SimpleDocTemplate(str(out),pagesize=A4,leftMargin=46,rightMargin=46,topMargin=43,bottomMargin=45,
 title='Choosing Calibration Assurance: Detection Costs and Research Upgrade',author='Prepared for Abhijith Sunil').build(story,onFirstPage=footer,onLaterPages=footer)
print(json.dumps({'pdf':str(out),'joint_detection_lower_bound':lower,'delta_reference':failure,'delta_detection':delta_detect},indent=2))
