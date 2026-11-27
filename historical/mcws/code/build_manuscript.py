"""Build a clearly marked exploratory working manuscript from executed study outputs."""
from __future__ import annotations
from pathlib import Path
import pandas as pd, json
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE

ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';FIG=ROOT/'figures';O=ROOT/'manuscript';O.mkdir(exist_ok=True)
summary=pd.read_csv(R/'primary_summary.csv');comp=pd.read_csv(R/'paired_contrasts.csv');cert=pd.read_csv(R/'adversarial_certified_curve.csv');
COL=RGBColor(18,47,70);MUTED=RGBColor(83,102,114)
doc=Document();sec=doc.sections[0];sec.top_margin=Inches(.77);sec.bottom_margin=Inches(.73);sec.left_margin=Inches(.81);sec.right_margin=Inches(.81)
sec.header_distance=Inches(.34);sec.footer_distance=Inches(.33)
style=doc.styles['Normal'];style.font.name='Liberation Serif';style.font.size=Pt(10.3);style.font.color.rgb=RGBColor(35,46,52);
style.paragraph_format.space_after=Pt(5);style.paragraph_format.line_spacing=1.105
for name,size,before,after in [('Title',21,4,10),('Heading 1',13.5,13,5),('Heading 2',11.6,10,4),('Heading 3',10.7,9,4)]:
 st=doc.styles[name];st.font.name='Carlito';st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=COL
 st.paragraph_format.space_before=Pt(before);st.paragraph_format.space_after=Pt(after);st.paragraph_format.keep_with_next=True
if 'Small' not in doc.styles:
 st=doc.styles.add_style('Small',WD_STYLE_TYPE.PARAGRAPH);st.font.name='Liberation Serif';st.font.size=Pt(9);st.font.color.rgb=MUTED;st.paragraph_format.space_after=Pt(4)
if 'Caption2' not in doc.styles:
 st=doc.styles.add_style('Caption2',WD_STYLE_TYPE.PARAGRAPH);st.font.name='Carlito';st.font.size=Pt(9);st.font.italic=True;st.font.color.rgb=MUTED;st.paragraph_format.space_before=Pt(3);st.paragraph_format.space_after=Pt(8)

h=sec.header.paragraphs[0];h.text='METROMIND  /  EEG MISSING-CHANNEL METHODS';h.style='Small';h.alignment=WD_ALIGN_PARAGRAPH.RIGHT
f=sec.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.RIGHT
r=f.add_run('EXPLORATORY WORKING DRAFT  •  12 NOV 2026  •  ');r.font.size=Pt(7.5);r.font.color.rgb=MUTED
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');f._p.append(fld)

def p(text='',style=None,align=None):
 out=doc.add_paragraph(style=style);out.add_run(text)
 if align is not None:out.alignment=align
 return out

def heading(text,level=1):return doc.add_heading(text,level)

def bullet(s):
 q=doc.add_paragraph(s,style='List Bullet');q.paragraph_format.space_after=Pt(3)
 return q

def formula(s):
 q=doc.add_paragraph(style='Normal');q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.paragraph_format.space_before=Pt(6);q.paragraph_format.space_after=Pt(8)
 r=q.add_run(s);r.font.name='DejaVu Sans';r.font.size=Pt(10)

def shade(cell,fill='F1F4F6'):
 tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement('w:shd');shd.set(qn('w:fill'),fill);tcPr.append(shd)

def table(headers,rows,widths=None,font=8.3):
 t=doc.add_table(rows=1,cols=len(headers));t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.style='Light Shading Accent 1'
 for j,h in enumerate(headers):
  c=t.rows[0].cells[j];c.text=str(h);shade(c,'DEE9EF')
  for para in c.paragraphs:
   for run in para.runs:run.bold=True;run.font.size=Pt(font);run.font.name='Carlito';run.font.color.rgb=COL
  if widths:c.width=Inches(widths[j])
 trPr=t.rows[0]._tr.get_or_add_trPr();el=OxmlElement('w:tblHeader');el.set(qn('w:val'),'true');trPr.append(el)
 for ri,row in enumerate(rows):
  cells=t.add_row().cells
  for j,value in enumerate(row):
   cell=cells[j];cell.text=str(value)
   if widths:cell.width=Inches(widths[j])
   cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   if ri%2==0:shade(cell,'F7F9FA')
   for para in cell.paragraphs:
    para.paragraph_format.space_after=Pt(0)
    for run in para.runs:run.font.name='Carlito';run.font.size=Pt(font)
 return t

def fig(fname,caption,width=6.7):
 a=doc.add_paragraph();a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.space_before=Pt(5);a.paragraph_format.space_after=Pt(0)
 a.add_run().add_picture(str(FIG/fname),width=Inches(width))
 doc.add_paragraph(caption,style='Caption2')

def p_ref(n,text):
 z=doc.add_paragraph(style='Small');z.paragraph_format.left_indent=Inches(.2);z.paragraph_format.first_line_indent=Inches(-.2)
 z.paragraph_format.space_after=Pt(1.2);z.paragraph_format.line_spacing=1.0
 z.add_run(f'[{n}] ').bold=True;z.add_run(text)
 for run in z.runs:run.font.size=Pt(8.2)

p('EXPLORATORY RESEARCH WORKING MANUSCRIPT  |  NOT A VALIDATED CLINICAL SYSTEM',style='Small')
t=doc.add_paragraph(style='Title');t.add_run('Mask-Closed Witness Scoring and Exact Electrode-Loss Certificates for EEG Reference Reports')
p('Abhijith Sunil  ·  MetroMind, Kochi, India',style='Small')
p('Working version 1.0  ·  12 November 2026  ·  Separate from the current AIMH 2026 submission manuscript',style='Small')
heading('Abstract',1)
p('Missing EEG electrodes create two distinct reliability problems: a report can generate spurious alerts because it represents unavailable values poorly, or it can silently lose detectability because essential measurements are absent. We propose mask-closed witness scoring (MCWS), a family of fixed-support electrode- and spatial-group statistics. Its primary exploratory instantiation emphasizes alpha-spectrum deviations, local spatial pooling and homologous-electrode contrasts, using a report-level minimum-channel gate. We establish pointwise non-increase under additional channel deletion at frozen thresholds and characterize the minimum number of electrode deletions required to extinguish any alert as an exact hitting-set problem, truncated by the assessment gate. This produces a per-report certificate and an exact empirical worst-case detection curve for prespecified perturbation tasks. Using archived public Dortmund (180/199/182 training/calibration/evaluation participants; 63 channels) and LEMON (60/79/59; 61 channels) data, the exploratory alpha-priority score attained 69.62%/83.32% diffuse/sparse alpha detection in Dortmund and 65.04%/84.58% in LEMON after approximately 30% random channel deletion, with observed reference alerts of 0.66% and 1.69%. But three strategically chosen additional deletions reduced its exact worst-case detection to 1.6% and 1.7% for sparse alpha shifts, while preserving 62.1% and 61.0% for diffuse shifts. The same score badly degraded detection of aperiodic features. A separate Dortmund eyes-open state check supplies a real physiological contrast, not a disease label. These outcomes are exploratory: the new score was selected after inspection of the existing cohorts; all tests are at the scoring stage and use synthetic detection probes. The contribution is an executable robustness-certificate framework and falsifiable limits of alpha-oriented scoring, not a validated general-purpose clinical EEG system.')
p('Keywords: EEG reference reporting; missing electrodes; nonconformity scoring; hypergraph hitting set; tolerance calibration; selective assessment; robustness certificates.',style='Small')

heading('1. Motivation and precise contribution',1)
p('Conventional multichannel EEG reference reports aggregate many residual measurements. Deleting a channel may change the numerical score even when retained feature values are untouched. The accompanying AIMH 2026 manuscript demonstrated that zero-filled covariance scores can generate inflated background alerts and that conventional marginal covariance and maximum rules may lose detection sensitivity [1]. A further contribution should answer a harder deployment question: which specific evidence supports an alert, and how easily can that evidence disappear when electrodes are lost?')
p('Our working answer is to construct a report as a maximum over explicitly declared, individually interpretable electrode groups ("witnesses"). Each witness is scored only when every electrode it requires is observed. This creates three jointly measurable properties: reference-alert risk under frozen scoring, task-specific detectability under plausible information loss, and coverage of report assessments. The exact active-witness structure yields a new operational output: the smallest additional deletion set needed to silence the alert.')
p('The model is not a new multivariate covariance estimator; it retains previously fitted reference residuals and covariance. It does not perform adaptive threshold recalibration from the test mask and cannot repair upstream EEG preprocessing when sensors disappear.')

heading('2. Related work and novelty boundary',1)
p('Distribution-free rank calibration and nonparametric tolerance limits are established [2,3]. Covariance-submatrix missing-output conformal scores and mask-aware conformal procedures already exist [4–6]. Sensor dropout, topographic modeling and spatially masked EEG analysis are active research topics [7]. This work therefore does not claim that conformal calibration, local pooling, Schur complements, spatial masks, or the hitting-set optimization problem were invented here. Its contribution is the specified class of mask-closed report scores, a score-specific exact electrode-loss certificate, its integration into a calibration–detection–coverage evaluation, and a two-cohort failure-mode analysis with deliberately unfavorable outcomes retained.')

heading('3. Method',1)
heading('3.1 Fixed supports and witness statistics',2)
p('Let O be the observed electrode set and let z contain three standardized residuals per electrode: aperiodic exponent, aperiodic offset and log absolute alpha power. Let G be a fixed, nonempty subset of electrodes with associated statistic h_G(z_G) that depends only on measurements at those electrodes and fixed training parameters. The witness dictionary includes: (i) each available electrode and family; (ii) three- and five-electrode spatial neighborhoods from a fixed standard scalp atlas; and (iii) homologous left–right alpha contrasts. A witness is admissible if and only if its entire support is observed.')
formula('S_O(z) = max { h_G(z_G) : G ⊆ O },   if |O| ≥ r; otherwise S_O = −∞.')
p('For the exploratory alpha-priority instantiation, singleton scores are |zα| for alpha and 0.5|z| for each aperiodic feature. A local pooled score for G is |Σj∈G(zα,j − μα,j)| / √(1ᵀΣα,GG1). A homologous-pair contrast for i,j is |(zα,i − μα,i) − (zα,j − μα,j)| / max{√Var(zα,i − zα,j), 0.75}. The covariance and location terms are fixed from the training-only reference fit. The neighborhood atlas comes from standard_1005; it is not learned from test outcomes.')
p('A gate r=32 retained electrodes is used in Dortmund and r=31 in LEMON, following the respective source protocols. The 0.5 family weights, pair standard-deviation floor 0.75 and candidate dictionary choices were explored after previous results were available. The alpha-priority result must therefore be treated as developmental; a locked version requires new independent calibration and evaluation.')
heading('3.2 Proposition 1 — mask closure and alert inclusion',2)
p('For any O′ ⊆ O, with every retained feature and every witness function unchanged, any support admissible under O′ is also admissible under O. Taking the maximum over a subset cannot increase the score. The minimum-channel gate can only replace a finite score by −∞.')
formula('S_O′(z) ≤ S_O(z),     1{S_O′(z) > q} ≤ 1{S_O(z) > q}.')
p('Consequently, a valid unconditional natural-mask reference-alert bound for a fixed threshold q transfers to every rule that deletes additional electrodes, even if the additional deletion is outcome-dependent. This does not imply conditional-on-assessed control, mask-specific calibration, or preservation of detection. It fails if retained features change during re-referencing or preprocessing, if the score/dictionary is refitted or if the threshold changes after erasure.')
heading('3.3 Proposition 2 — exact minimal-erasure certificate',2)
p('At threshold q, define Wq(z,O) as the family of currently active witnesses {G ⊆ O : hG(zG) > q}. An extra deletion set D suppresses the alert without invoking the assessment gate if and only if it intersects every set in Wq. Let τ(Wq) denote the cardinality of a minimum hitting set, computed by binary set covering. The assessment gate fails after |O| − r + 1 additional deletions. Thus for any initially flagged report:')
formula('ρq(z,O) = min{ τ(Wq(z,O)), |O| − r + 1 }.')
p('Proof: a surviving active support must continue to exceed q because its values are fixed. To eliminate all such supports, the deletion set must hit each one; conversely any hitting set makes the maximum ≤ q. Alternatively deletion may make the gate fail. Minimizing the two routes proves equality. For an unflagged report define ρ=0. In finite samples, the worst-case detection fraction against up to k individually targeted additional deletions is exactly n⁻¹ Σi 1{ρi > k}; no probabilistic or independence assumption is needed for this finite-probe identity. These are engineering robustness results, not clinical sensitivity guarantees.')
heading('3.4 Calibration, coverage and joint feasibility',2)
p('For an externally locked score and m independent reference calibration participants, the (α,δ) tolerance cutoff is the smallest sorted-score rank k satisfying Pr{Binomial(m,1−α) ≥ k} ≤ δ. At α=δ=.05 the source sample sizes yield ranks 195/199 (Dortmund) and 79/79 (LEMON). Standard assumptions yield confidence 1−δ over calibration draws that the unconditional alert risk is at most α. Critically, this is a property of a fixed, exchangeably calibrated rule; it cannot be retroactively claimed for our post-selection prototype.')
formula('Operational criteria:  R(q) ≤ α,   C(k) ≥ γ,   Dworst(k;q) ≥ β.')
p('Here R is the reference-alert probability, C is the fraction still assessed, and Dworst is the target-specific deletion-robust detection fraction. Treating these separately avoids calling abstention a reliable negative result. The three-constraint formulation is a decision design, not a novel distribution-free joint-coverage theorem.')

heading('4. Data, protocol and verification',1)
p('We reproduced the published methods from the preserved public-data research package rather than inventing a new cohort. Dortmund contains 561 eligible participants (180/199/182 train/calibration/evaluation) with 63 channels; LEMON contains 198 (60/79/59) with 61 channels. The features and reference coefficients were reused without any outcome-driven refit. Participant identities were separated across train, calibration and evaluation within each cohort. LEMON is an independent EEG source, but because this new method was explored using both cohorts, neither remains an independent prospective validation set for MCWS.')
p('The primary erasures remove 19 or 18 currently valid channels, respectively. Twenty archived random deletion orders, matched per participant and shared across methods, are supplemented by anterior, posterior and low-fit-quality ordered deletions. Original synthetic targets shift either every electrode of one feature family or the prespecified three electrodes (Dortmund P3/AF7/FT9, LEMON P3/AF7/FT7) by ±3 training-standard deviations. Additional exploratory probes apply ±2 SD alpha shifts to posterior electrodes or opposing hemispheres. The genuine Dortmund eyes-open recording provides a different acquired physiological state; scoring uses the eyes-closed reference fit and represents a state-change stress test, not a diagnosis.')
p('Outputs average the twenty masks and both perturbation signs within each participant before calculating rates; 5,000 participant-level bootstrap resamples describe uncertainty conditional on the inherited fit, protocol and selected design. No mask is treated as another independent person. The code additionally runs 115 erasure scenarios per cohort and compares 11 exploratory dictionary variants. Selection over these variants was not corrected in uncertainty summaries. Calibration ranks, baseline maximum results, archived flags and source-file hashes were replayed; 300 independent small-set exhaustive hitting-set cases and 600 random subset monotonicity checks passed. The verification checks implementation consistency, not external independent scientific replication.')

heading('5. Results',1)
heading('5.1 Primary random-deletion comparison',2)
p('Table 1 reports observed rates for the frozen tolerance cutoff on the two cohorts; all evaluation participants remain in denominators. The alpha-priority prototype deliberately does not optimize general-spectrum detection. Percentages are descriptive estimates, not formal post-selection certifications.')
for cohort,label,level in [('DORTMUND','Dortmund',19),('LEMON','LEMON',18)]:
 t=[]
 for met,lab in [('global_max','Original maximum, all features'),('alpha_max','Alpha-only maximum'),('mcws_morph_floor075','MCWS alpha-priority (0.75)'),('mcws_multifamily','MCWS all-family exploratory')]:
  d=summary[(summary.cohort==cohort)&(summary.method==met)]
  get=lambda k:float(d[d.target==k].rate_pct.iloc[0]);t.append([lab]+[f'{get(x):.2f}' for x in ['reference','alpha_diffuse','alpha_sparse','exponent_diffuse','offset_diffuse']])
 doc.add_paragraph(f'Table 1{("a" if cohort=="DORTMUND" else "b")}. {label}, {level} random channel deletions; frozen tolerance score; percentages (%).',style='Caption2')
 table(['Score','Reference alerts','Alpha diffuse','Alpha focal','Exponent diffuse','Offset diffuse'],t,[2.22,.85,.84,.82,.88,.85],font=8.0)
p('The alpha-priority MCWS raises sparse-alpha detection over the original maximum by 38.37 percentage points in Dortmund and 83.98 points in LEMON. The gain over a much stronger alpha-only comparator remains 26.33 and 43.26 points (paired 95% descriptive bootstrap intervals 23.75–28.71 and 40.21–46.40). Its diffuse-alpha detection is slightly lower than the alpha-only maximum in Dortmund (−2.62 points). Importantly, its Dortmund aperiodic-exponent diffuse detection falls from 77.50% under the original maximum to 1.10%, eliminating any claim of a generally superior EEG report score. The all-family variant repairs this Dortmund limitation but collapses on alpha detection in LEMON; design and calibration are cohort-sensitive.')
fig('01_detection_by_feature_family.png','Figure 1. Random-deletion detection profiles for multiple witness dictionaries. Substantial task-specific gains coexist with severe losses in other feature families.',6.55)
heading('5.2 Exact adversarial deletion versus random missingness',2)
p('Table 2 compares the random-mask average with exact worst-case detection after an adversary chooses up to three additional electrodes per report from its natural available channels. Worst-case results use the positive +3-SD probe as fixed; primary random-mask averages combine both signs. These are not identical estimands, so differences describe a failure-mode contrast, not a within-condition effect size.')
t=[]
for co in ['DORTMUND','LEMON']:
 for label,tar in [('Diffuse alpha','alpha_diffuse_plus'),('Sparse alpha','alpha_sparse_plus')]:
  v=float(summary[(summary.cohort==co)&(summary.method=='mcws_morph_floor075')&(summary.target==('alpha_diffuse' if label.startswith('Diffuse') else 'alpha_sparse'))].rate_pct.iloc[0]);
  a=cert[(cert.cohort==co)&(cert.target==tar)&(cert.removed_by_adversary==3)]
  t.append([co.title(),label,f'{v:.2f}',f'{float(a.worst_case_detection_pct.iloc[0]):.2f}'])
doc.add_paragraph('Table 2. Two distinct channel-deletion stress tests (percentages).',style='Caption2')
table(['Cohort','Synthetic alpha probe','Random ~30% removal','3 targeted extra deletions'],t,[1.18,1.75,1.74,1.82],font=8.6)
p('On the natural masks, 182/182 Dortmund and 59/59 LEMON evaluation reports flag the +3-SD sparse alpha probe before additional deletion; the median exact robustness radius is three electrodes in both cohorts. By contrast, diffuse-alpha-positive reports have median radii 32 (Dortmund) and 29 (LEMON), with the assessment gate often limiting radius. Three targeted deletions retain only 1.6% and 1.7% of sparse-alpha positives in the complete evaluation sets. This exposes fragility that 20 random 30%-deletion orders do not measure.')
p('A joint-policy comparison makes the selection problem explicit. With three additional targeted deletions, Dortmund worst-case +3-SD (diffuse alpha / sparse alpha / exponent) detection is 51.65% / 0.55% / 68.68% for the original maximum, 63.74% / 1.65% / 1.10% for the alpha-only maximum, and 62.09% / 1.65% / 1.65% for alpha-priority MCWS. LEMON gives 0.00% / 0.00% / 5.08%, 57.63% / 0.00% / 0.00%, and 61.02% / 1.69% / 1.69%, respectively. In both cohorts the worst-case assessment coverage at k=3 is at least 98.9%, and natural-mask reference-alert rates are below 2.2% for these candidates. An illustrative policy requiring at least 50% worst-case detection of all three probes, at most 5% reference alerts and at least 90% assessed reports is nevertheless infeasible among these three candidates. The thresholds are retrospective demonstrations, not predeclared clinical requirements; infeasibility is not a general impossibility theorem. The complete candidate-by-probe certificate table is released as joint_decision_frontier.csv.')
fig('02_exact_adversarial_robustness.png','Figure 2. Exact finite-probe worst-case detection as a function of the budget of additional targeted electrode deletions, measured from the natural mask; computed using active-witness hitting sets.',6.5)
heading('5.3 Spatial erasure patterns and design sensitivity',2)
p('Anterior, posterior and fit-quality-ordered removal produced different outcomes from the random mechanism. At primary removal, MCWS sparse-alpha detection ranged from 83.32% (random) to 95.05% (anterior) in Dortmund and 84.58% (random) to 100.00% (anterior and posterior) in LEMON. These differences are properties of the artificial deletion orders and target identities—not measured real-world channel-failure frequencies. The 0.75 pair-standard-deviation floor is outcome-sensitive: raising it to 1.0 reduces sparse-alpha detection from 83.32% to 72.39% in Dortmund and from 84.58% to 47.46% in LEMON, without material change in the same cohorts’ diffuse-alpha rates. This is a major pre-registration requirement, not a reason to select whichever floor looks best after testing.')
fig('03_spatial_erasure_mechanisms.png','Figure 3. Focal alpha detection varies with deletion order. Target placement and pre-existing channel availability can make deliberately structured removal easier or harder than random erasure.',6.5)
heading('5.4 Actual physiological state response and subgroups',2)
p('Using real Dortmund eyes-open features and a frozen eyes-closed reference, MCWS flags 10.44% of all 182 eyes-open evaluation reports under natural masks, falling to 7.34% after 19 random extra deletions; assessment coverage falls from 96.15% to 85.49%. The original maximum flags 7.14% and 4.73%, respectively. These results cannot be interpreted as sensitivity to pathology, because eyes-open physiology differs normally from eyes-closed physiology and the reference was fitted to eyes-closed data.')
fig('04_real_eyes_open_state_change.png','Figure 4. Independently acquired eyes-open reference features, evaluated under an eyes-closed fit. The decrease reflects both lost alerts and declining assessability.',6.5)
p('Exploratory subgroups illustrate why subgroup evaluation belongs in a future precommitted protocol. At the +3-SD diffuse-alpha endpoint in LEMON, the 18 recorded female participants showed 84.7% detection and the 41 recorded male participants 60.0%; these are synthetic-task results from small groups with no causal, fairness or clinical interpretation. The study does not have sufficiently rich clinical covariates or representative clinical outcomes to support subgroup-valid disease reporting.')

heading('6. What is original, what remains established',1)
p('The fixed-support maximum construction makes mask stability transparent. Its monotonicity is a direct set-inclusion argument. Rank/tolerance calibration is established, and hitting set is a classical combinatorial optimization problem. The methodological contribution is their explicit linkage to EEG reference-report witnesses, the exact erasure-radius certificate that can be generated per report, and an operational frontier separating alert risk, report availability and adversarial retention of specific detection tasks. The unexpectedly severe focal fragility, contrasted against robust diffuse detection and cohort-dependent scoring compromises, is the main empirical finding.')
p('A skeptical statistical reviewer could still view the theory as an elementary consequence of existing constructs. For a credible Q2–Q3 methods submission, the exact certificate should be used to optimize or reject reporting policies that conventional detection-versus-alert tables would select incorrectly, and this claim must be demonstrated prospectively on an untouched cohort. Descriptive cross-cohort consistency here is not enough to resolve method-selection bias.')

heading('7. Limitations, ethics, and validation required',1)
for s in [
 'Post-selection: Eleven score dictionaries, two variance floors, two cohorts and multiple targets were examined. The featured model was selected with knowledge of those outcomes. Its observed rates and bootstrap intervals are exploratory and should not be sold as independent confirmatory validation.',
 'No end-to-end electrode failure: Deletions remove already extracted feature triples. They do not re-run referencing, artifact rejection, independent component analysis or spectral fits after an electrode fails during recording.',
 'Not clinical diagnosis: ±3-SD and ±2-SD feature-space perturbations have no established disease validity. The eyes-open contrast is an actual physiological state, not an abnormal clinical outcome. No patient-level clinical utility or treatment effect was measured.',
 'No learned spatial missingness model: The fixed scalp atlas is structural; its geometry is not validated to equal covariance physiology under real cap-placement error, bridging artifacts or other electrode failure modes.',
 'Potential covariance instability: LEMON fits 183-dimensional covariance-related inputs with 60 training participants, and only 79 people calibrate; shrinkage and an extreme aperiodic feature strongly affect thresholds.',
 'Statistical limits: Observed reference-alert fractions are not confirmed disease-free false-positive rates. The tolerance guarantee is prospective for a precommitted score under exchangeability, not a guarantee recovered by choosing a favorable model after evaluation.',
 'Subgroups: Small, convenience demographic splits, especially LEMON older n=15, are insufficient for conditional validity or fairness assurances. No tests control multiplicity across subgroup definitions.'
]:bullet(s)
p('Ethics and provenance: Data are secondary public research EEG derivatives from Dortmund Vital Study and LEMON. The underlying source studies report their own ethics approvals; this work did not obtain, and does not imply, a new ethics exemption determination. No private MetroMind clinical data were used. The package includes derived arrays, participant partitions, test outputs, source hashes and verification code; re-extraction from the original raw EEG would require original source archives.')

heading('8. Prospective validation protocol for a journal-level claim',1)
p('The next experiment should use a precommitted candidate trained on development recordings only, select weights and floor without any knowledge of final evaluation, calibrate on an independent set, then evaluate a completely untouched cohort or laboratory. At the waveform stage, simulate physically plausible removals before referencing and feature extraction. Compare independently held-out diffuse, sparse, posterior and lateralized physiological or explicitly labelled clinical targets across family-specific scores, existing marginal-covariance strategies and calibrated group composites. Prespecify the worst-case deletion budget (e.g., k=1,3,5), alert cap α=.05, calibration confidence 95%, minimum assessment coverage γ, and task-specific detection floor β; do not select these from the final test results. Model baseline reference distribution and decision use-case carefully, and report calibration uncertainty across multiple training splits. Candidate choice should explicitly penalize poor aperiodic-feature performance and spatial-source dependence.')
p('A genuine method paper may then test whether certificate-aware selection improves a prespecified multi-task risk–coverage frontier compared with ordinary random-dropout optimization, and whether the predicted erasure radius matches actual electrode-loss events. Without those results, a Q2–Q3 venue remains an aspiration, not an evidence-based acceptance expectation.')

heading('9. Conclusion',1)
p('Mask-closed witness scoring allows deterministic preservation of frozen-threshold alerts under additional channel erasure and an exact, per-report certificate of how much additional electrode loss is required to suppress an alert. Retrospective public-EEG experiments demonstrate both potentially useful alpha-specific detection and severe task- and cohort-specific failures. Most importantly, a model that detects over 80% of synthetic sparse alpha shifts under a random 30% electrode-loss experiment can offer less than 2% worst-case detection against three targeted electrode deletions. This result supports more demanding reporting of failure-mode and coverage robustness. It does not yet establish a general-purpose clinical EEG model or meet the evidentiary requirements of a strong Q2–Q3 paper.')

heading('Reproducibility and AI-assistance statement',1)
p('All new analysis code, summary CSVs, figures, tests and derived public EEG residual inputs are provided in the companion research archive. ChatGPT (OpenAI, GPT-6, November 2026) assisted the study design, coding, execution, analysis, verification, figures and drafting. Verification here is computational replay performed within the AI-assisted workflow, not independent external human review. The named human author must independently inspect results, original-source references, licensing, ethical conditions and the final wording before scholarly submission.')

heading('References',1)
refs=[
('1','Sunil A. Alert Control and Detectability in EEG Reference Reports with Missing Channels. AIMH 2026 revised working manuscript, November 2026; companion source package.'),
('2','Wilks SS. Determination of sample sizes for setting tolerance limits. Ann Math Stat. 1941;12:91–96. doi:10.1214/aoms/1177731788.'),
('3','Angelopoulos AN et al. Learn then test: Calibrating predictive algorithms to achieve risk control. Ann Appl Stat. 2025;19:1641–1662. doi:10.1214/24-AOAS1998.'),
('4','Braun S, Berta E, Jordan MI, Bach F. Multivariate standardized residuals for conformal prediction. arXiv:2507.20941v4 (2026). https://arxiv.org/abs/2507.20941.'),
('5','Zaffran M et al. Conformal prediction with missing values. ICML 2023, PMLR 202:40578–40604. https://proceedings.mlr.press/v202/zaffran23a.html.'),
('6','Fan J, Park J, Vo TPT, Brunel NJB. Mask-conditional conformal prediction: Valid uncertainty for all missing data mechanisms. AISTATS 2026, PMLR 300:3034–3042. https://proceedings.mlr.press/v300/fan26a.html.'),
('7','Spatially Masked Regression Reveals Local and Distributed Predictability in Electrophysiological Recordings. 2026. https://pmc.ncbi.nlm.nih.gov/articles/PMC13286020/.'),
('8','Getzmann S et al. Resting-state EEG data before and after cognitive activity across the adult lifespan and a 5-year follow-up. Sci Data. 2024;11:988. doi:10.1038/s41597-024-03797-w.'),
('9','Babayan A et al. A mind-brain-body dataset of MRI, EEG, cognition, emotion, and peripheral physiology in young and old adults. Sci Data. 2019;6:180308. doi:10.1038/sdata.2018.308.'),
('10','Donoghue T et al. Parameterizing neural power spectra into periodic and aperiodic components. Nat Neurosci. 2020;23:1655–1665. doi:10.1038/s41593-020-00744-x.'),
('11','Ledoit O, Wolf M. A well-conditioned estimator for large-dimensional covariance matrices. J Multivar Anal. 2004;88:365–411. doi:10.1016/S0047-259X(03)00096-4.'),
('12','Tong X, Feng Y, Li JJ. Neyman–Pearson classification algorithms and NP receiver operating characteristics. Sci Adv. 2018;4:eaao1659. doi:10.1126/sciadv.aao1659.')]
for k,v in refs:p_ref(k,v)

out=O/'MCWS_EEG_Methods_Exploratory_Working_Manuscript_2026-11-12.docx'
doc.save(out)
print('Created',out,'size',out.stat().st_size)
