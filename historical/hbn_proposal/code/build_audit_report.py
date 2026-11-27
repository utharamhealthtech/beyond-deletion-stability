#!/usr/bin/env python3
"""Print-grade execution and scientific status report. No external HBN outcomes."""
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

R=Path(__file__).resolve().parents[1]; OUT=R.parent/'HBN_Certificate_Validation_Execution_Report_2026-11-12.pdf'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
pdfmetrics.registerFont(TTFont('DV',FONT));pdfmetrics.registerFont(TTFont('DV-Bold',BOLD))
navy=colors.HexColor('#16243B');accent=colors.HexColor('#145A7A');slate=colors.HexColor('#425168');grey=colors.HexColor('#E7ECF2')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='titleX',fontName='DV-Bold',fontSize=20,leading=25,textColor=navy,spaceAfter=8))
styles.add(ParagraphStyle(name='dekX',fontName='DV',fontSize=9.5,leading=14,textColor=slate,spaceAfter=13))
styles.add(ParagraphStyle(name='headX',fontName='DV-Bold',fontSize=11.4,leading=15,textColor=accent,spaceBefore=14,spaceAfter=6))
styles.add(ParagraphStyle(name='bodyX',fontName='DV',fontSize=8.8,leading=13.5,spaceAfter=7))
styles.add(ParagraphStyle(name='smallX',fontName='DV',fontSize=7.4,leading=11,textColor=slate,spaceAfter=4))
styles.add(ParagraphStyle(name='noteX',fontName='DV-Bold',fontSize=9.6,leading=15,textColor=navy,spaceAfter=8))
styles.add(ParagraphStyle(name='cellX',fontName='DV',fontSize=7.9,leading=11))
styles.add(ParagraphStyle(name='cellBoldX',fontName='DV-Bold',fontSize=8,leading=11,textColor=navy))

def P(s,style='bodyX'):return Paragraph(s,styles[style])
def H(s):return P(s,'headX')
def tab(rows,widths):
 t=Table([[P(str(x),'cellBoldX' if i==0 else 'cellX') for x in row] for i,row in enumerate(rows)],colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),grey),('VALIGN',(0,0),(-1,-1),'TOP'),
 ('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),
 ('LINEBELOW',(0,0),(-1,0),0.65,accent),('LINEBELOW',(0,1),(-1,-1),0.3,grey),
 ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7)]))
 return t

def footer(canvas,doc):
 canvas.saveState();w,h=A4
 canvas.setStrokeColor(grey);canvas.line(38,39,w-38,39)
 canvas.setFont('DV',7.3);canvas.setFillColor(slate)
 canvas.drawString(40,27,'HBN certificate-aware validation | Research execution audit | 12 Nov 2026')
 canvas.drawRightString(w-40,27,str(doc.page));canvas.restoreState()

doc=SimpleDocTemplate(str(OUT),pagesize=A4,leftMargin=43,rightMargin=43,topMargin=45,bottomMargin=52,
                     title='HBN validation execution audit — no raw signal access',author='Research-development assistance for Abhijith Sunil')
story=[P('HBN EEG validation: execution audit','titleX'),P('Certificate-aware optimization versus random-dropout optimization | 12 November 2026','dekX'),
 P('Status: algorithms implemented and tested; independent HBN evaluation NOT executed.','noteX'),
 P('This report records work actually completed, provides an independently checkable evaluation protocol and identifies a blocking data-access dependency. It deliberately does not report synthetic test outputs as HBN research results.'),H('1. What was executed'),
 tab([['Workstream','Verified outcome'],
 ['Public source assessment','HBN-EEG R10: NEMAR on005515 v1.0.0 (533 participants); R11: on005516 v1.0.0 (430 participants). These are distinct participants, same larger study.'],
 ['Acquisition','Raw EEG download attempted via HTTPS and NEMAR/GitHub direct-file routes. The runtime could not retrieve remote raw EEG bytes. No real HBN signal analyzed.'],
 ['Locked study definition','Independent development (R10) versus single held-out test (R11); protocol.json SHA256 locked before test-data access.'],
 ['Mathematical and software checks','64 disjoint EGI electrode pairs; 35 exhaustive exact-certificate unit cases; tolerance-rank checks; 2-second event-epoch and electrode-deletion invariance tested on generated raw EEG.'],
 ['End-to-end dry run','R10 fit/calibrate + R11 evaluate pipeline completed on synthetic-only fixture; no HBN estimates, no performance-superiority claim.']], [145,355]),
 H('2. Experimental question and precommitted comparison'),
 P('Can a certificate-aware EEG electrode-pair scoring policy improve detection guaranteed to survive any three additional channel failures, relative to a conventionally tuned random-dropout policy, when both are calibrated to the same 5% reference-alert target?'),
 P('<b>Information and clinical meaning:</b> HBN RestingState supplies actual instructed eyes-open (reference) and eyes-closed (positive physiological state) segments. These are not healthy-versus-patient labels, diagnoses or validated abnormalities. Only participant-level held-out EO/EC comparisons are planned.'),
 tab([['Shared design','Random-dropout selection','Certificate-aware selection'],
 ['Candidates','Same 64 spatially predefined disjoint bipolar electrode pairs','Same 64 pairs; no additional biomarkers'],
 ['Feature','Median 8–13 Hz log alpha power from pairwise voltage differences','Identical feature and pair-local QC'],
 ['Optimization','Greedy detection under 20 fixed 30% random dropout masks in R10 training','Greedy 0.75 witness-redundancy surrogate plus 0.25 random-dropout detection'],
 ['Report scoring','Maximum selected standardized edge score; 12 chosen pairs, minimum 4 usable','Identical report score, selected K, gate and calibration'],
 ['Calibration','Separate 95% one-sided tolerance cutoff with 95% confidence on R10 calibration participants','Same procedure; no R11 retuning']], [140,179,181]),
 H('3. Exact deletion certificate and its scope'),
 P('Let A be the number of observed, suprathreshold selected edges, V the number of observed selected edges, and g=4 the assessment gate. For a flagged report the exact minimum number of additional electrode deletions needed to eliminate its alert is <b>r = min(A, V − g + 1)</b>. The proof uses the fact that selected edges are vertex-disjoint: removing an electrode destroys at most one selected edge.'),
 P('EEG acquisition reference does not invalidate the result when the edge is computed from a fixed pair difference: (V_i − R) − (V_j − R) = V_i − V_j. However, ordinary average re-referencing, global interpolation, ICA re-fitting, cross-electrode artifact rejection, adaptive thresholds, and changes in recorded values <b>do</b> invalidate a generic deletion-invariance claim.'),
 H('4. What would count as a real result?'),
 P('After fitting and freezing on R10, one evaluation run on R11 will report the paired subject-level difference in detection with certificate radius greater than three, with a 5,000-resample participant bootstrap interval. Also report R11 eyes-open alert rate and exact interval, EC assessment coverage, ordinary EC detection, 30% random loss and 24 fixed spatial-patch masks. The predeclared positive criterion requires at least +5 percentage points with a positive CI lower bound, R11 EO alert estimate no greater than 5%, and EC coverage at least 90%.'),
 P('<b>Important:</b> calibration assurance is derived for exchangeable calibration and future reference reports from the same distribution. It is not automatically transported from R10 to R11. Its application to the new release requires a population-shift check. Multiple optimization goals are already established in robust sensor selection; claiming a new general theorem would be incorrect.'),
 H('5. Data-access blocker and reproducible next operation'),
 P('Both original HBN cohorts have publicly documented raw recordings and event annotations, but this isolated analysis environment cannot fetch their bytes. The next computational operation must therefore run in an internet-enabled environment: <b>nemar dataset download on005515 --tasks RestingState --datatypes eeg</b>. After extraction and freezing, fetch and evaluate <b>on005516</b>. The complete commands, software, frozen protocol and audit logs are packaged with this report.'),
 P('No HBN experimental improvement, validation effect size, scientific novelty acceptance claim or clinical diagnostic performance is asserted.','smallX'),
 H('6. Provenance'),
 P('Source dataset and methods pages: https://www.nemar.org/dataset/on005515 ; https://www.nemar.org/dataset/on005516 ; https://eegdash.org/api/dataset/eegdash.hbn.preprocessing.html . Background on non-novel robust sensor failure objectives: Krause et al., JMLR 2008, Robust Submodular Observation Selection.'),
 P('Protocol SHA256: ba7d460f559233280740eface7a8a8bc3a1fc3de0e5ccae89558668322b74d01','smallX'),
]
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
