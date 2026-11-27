# Reliability-aware EEG reporting under missing electrodes: external-release evaluation and a prospectively frozen spatial-ablation test

**Integrated scientific manuscript — Version 2, 13 November 2026.** **Status:** complete experimental results and independently checked citations; authorship, final ethics/declarations and submission formatting require author review.  
**Authors and affiliations:** to be confirmed by the research team.  
**Study type:** methodological feasibility and independent dataset-release validation of surrogate decision stability, **not** clinical diagnostic validation.

## Abstract

**Background.** Automated EEG models may silently change their decisions after loss of recording electrodes. Conventional performance under random deletion obscures whether a system should produce a definitive finding, qualify its conclusion, or abstain.

**Objective.** To develop and externally evaluate a transparent decision layer that separates an exact, assumption-limited positive-stability property from empirically estimated omission risk for negative EEG assessments.

**Methods.** We used resting-state Healthy Brain Network (HBN) EEG, a fixed 12-pair alpha-power alert, and a three-action report/qualify/abstain policy. Release 10 supplied 321 model-fit and 153 calibration recordings. The original R10-frozen policy was evaluated without refitting on 265 evaluable Release 9 recordings (269 identified). After inspecting R9, we designed and independently froze Extension B: an R10-trained nonspatial logistic risk ablation, margin-only, missing-fraction and random gating, with R10-calibrated target coverage. We then used a newly untouched Release 8 test (223 identified; 221 evaluable) once. At 30% deletion, both random and spatial-cap simulations used 100 prespecified masks per mechanism; the R8 co-primary comparison was spatial versus nonspatial risk at observed REPORT coverage within one percentage point, assessed with paired 97.5% subject-bootstrap intervals. Independent test outcomes were discordance with the same recording's unmasked fixed alert, coverage, calibration and eyes-open (EO) alerts; they were not clinical diagnoses.

**Results.** In the original Release 9 evaluation, at 30% random loss, all-eligible discordance was 5.14% versus 4.08% among definitive REPORT actions at 87.67% reporting coverage; under spatial-cap loss, corresponding rates were 2.76% and 2.06% at 77.88% coverage. These are different reported subsets, not a same-case classifier-accuracy gain. The R9 4% conditional-risk and 5% EO-alert objectives did not uniformly transport. In the new independently frozen Release 8 extension, spatial versus nonspatial REPORT discordance was **5.654% versus 5.588%** under 30% random loss (risk difference +0.066 percentage points; paired 97.5% CI −0.008 to +0.144) at 81.08% versus 80.94% coverage, and **2.102% versus 2.103%** under spatial-cap loss (difference −0.001 points; CI −0.043 to +0.042) at 75.13% versus 75.11% coverage. **Neither co-primary spatial-superiority criterion passed.** The hybrid showed secondary advantages over missing-fraction gating, but R8 random-loss REPORT risk exceeded 4% (5.65%); the no-loss EO alert fraction was 24/220 (10.91%, exact 95% CI 7.12–15.80%); and predicted negative-mismatch risk under 30% random loss was 6.08% against 8.69% observed.

**Conclusions.** The external results support explicit selective reporting and a narrow exact positive-restoration invariance, but **do not establish incremental benefit from the tested spatial-concentration feature** or reliable transport of 4% risk/5% EO-alert targets. The contribution is an empirically stress-tested reliability-audit framework with both favorable and negative external findings. It is not clinical diagnostic validation or a finite-sample risk certificate.

**Keywords:** electroencephalography; missing electrodes; abstention; selective classification; reliability; calibration; spatial channel loss; external validation; negative results.

## 1. Introduction

EEG is susceptible to missing, unusable, or corrupted channels. Assessments that simply return a binary answer after partial electrode loss may convey greater certainty than the available evidence warrants. Learning-based channel robustness methods such as dynamic spatial filtering (DSF) can improve predictive performance under corruption [1], but they do not by themselves establish when a decision should be withheld. Selective prediction and uncertainty-aware gating have also been applied directly to EEG, including cross-session motor-imagery brain–computer interfaces [2]. Recent EEG monitoring work has emphasized misleading calibration and coverage under distribution shift [3].

The question here is narrower than general robustness or diagnosis: **given a fixed multi-pair EEG alert computed from a particular recording, should the decision obtained after deleting electrodes be reported, qualified, or withheld?** Distinguishing preservation of a mathematical decision rule from truth of its clinical interpretation is essential.

We examined two complementary properties. First, a fixed maximum statistic has exact positive monotonicity: once an observed surviving pair exceeds the threshold, adding back deleted pairs cannot reverse the positive finding. Second, a negative masked assessment is not similarly certified: an unobserved pair could have exceeded the threshold. This asymmetry motivates probabilistic negative-omission risk estimation and an explicit triage action.

We hypothesized that a frozen hybrid policy would improve the **conditional surrogate reference agreement of definitive reports** compared with reporting every eligible masked call, while reporting how much coverage was sacrificed. A separate calibration hypothesis concerned transfer of model-predicted omission risks. We make no hypothesis concerning psychiatric diagnosis, clinical benefit, or real-world safety.

## 2. Methods

### 2.1 Data and separation of development and independent evaluation

The Healthy Brain Network EEG was obtained through NEMAR [4–6]. Resting-state eyes-open/eyes-closed (EO/EC) event markers were used to derive paired alpha-band log-power summaries. The unchanged extraction and native data-quality procedure retained 64 disjoint electrode-pair features built on the 128 EGI net electrodes (Cz was not among these 128). From this feature space the development algorithm selected 12 fixed pairs.

Release 10 (NEMAR on005515 v1.0.0) contained **474 feature-level recordings**: 321 used to fit the model and 153 reserved for internal calibration and threshold selection. A preliminary internally cross-fitted version was revised after examining Release 10 outcomes; these exploratory results are consequently **not confirmatory**. Release 11 (on005516), previously examined in the earlier missing-channel study, **was not** an untouched Study 2 validation cohort.

Release 9 (NEMAR on005514 v1.0.0) was selected by public metadata before any Release 9 subject-level EEG was accessed, with no overlapping subject IDs against Releases 10 or 11. A standalone freeze file recorded the selected pairs, per-feature normalization, EO threshold, model coefficients, probability and action thresholds, mask seed, simulation repeat count, and hashes of scientific sources. On the subsequent Release 9 extraction, 269 indexed resting-state subjects were accounted for: **265 evaluable** and **four documented exclusions**. All 265 evaluable subjects contributed both physiological states to the subsequent simulated-mask evaluation. The independent test was run once without fitting, reselection, or threshold adjustment.

The source HBN cohort is a developmental/transdiagnostic research resource, not a clinically diagnosed reference standard for the reported alerts. Cross-release validation here primarily tests **source-recording and cohort transfer**.

### 2.2 Fixed assessment and reference

Let \(z_j\) be a QC-valid, fixed-normalized statistic for selected pair \(j\), with the 12-pair selected set \(S\). Let \(q\) denote the frozen EO-derived alert threshold, and \(g=4\) the minimum count of valid selected pairs. The unmasked surrogate reference is

\[
D(S)=\mathbf 1\{\max_{j\in S}z_j>q\},\quad |S_{\mathrm{valid}}|\ge g.
\]

After simulated electrode removal, a pair remains observed only if both constituent electrodes survive. If \(O\subseteq S_{\mathrm{valid}}\) is the observed set, the masked assessment is \(D(O)\) when \(|O|\ge g\). The reference uses the **same original recording, same selected pairs, same normalization, and same threshold**, differing only by electrode deletion. There is no independent diagnostic label.

### 2.3 Exact one-sided stability and limits

**Proposition (positive restoration invariance).** For a fixed subject, fixed pair values, fixed threshold, and set inclusion \(O\subseteq S_{\mathrm{valid}}\), if \(D(O)=1\), then \(D(S)=1\).

**Proof.** \(\max_{j\in S_{\mathrm{valid}}}z_j\ge\max_{j\in O}z_j>q\). Thus restoring removed pairs cannot turn a masked positive into a negative. Eligibility can only improve as pairs are restored. \(\square\)

Conversely, an observed negative with a missing originally valid selected pair cannot be certified by this argument. The unobserved value can lie below or above \(q\). This is a **decision-stability proposition**, not a claim that the underlying alert is physiologically or clinically correct. It does not address corrupted values, changed normalization, interpolated electrodes, or montage shift.

### 2.4 Empirical negative-risk estimator and actions

A logistic model was fitted on **Release 10 only** to estimate the probability that an otherwise eligible masked negative would disagree with its unmasked reference. Features were fraction of missing selected pairs, clipped threshold margin, their interaction, spatial concentration of absent-pair midpoints, and squared missing-pair fraction. The frozen risk-estimator coefficients, intercept, and probability thresholds are stored in the Study 2 freeze artifact. The risk output is a **model score**, not a finite-sample guarantee.

Actions were defined as follows:

- **REPORT:** eligible masked positive (exact restoration-stable), an eligible no-deletion case, or eligible negative with frozen predicted omission risk \(\le 0.30\).
- **QUALIFY:** eligible negative not selected for REPORT and predicted risk \(\le 0.80\).
- **ABSTAIN:** otherwise, including fewer than four usable selected pairs.

The 0.30 and 0.80 probabilities are **policy thresholds**, not an allowed 30% or 80% clinical error rate. The separately intended empirical reporting-risk objective was 4%; it was neither theoretically guaranteed by this model nor achieved universally on Release 9. The set of exact-positive REPORT actions was also evaluated as a conservative secondary comparator.

### 2.5 Simulated loss and external evaluation

The prespecified simulation deleted 0%, 15%, 30% or 45% of 128 electrodes. At each nonzero rate there were 100 masks per mechanism. **Uniform random** masks sampled without replacement. **Spatial-cap** masks removed electrodes concentrated around a randomly selected montage location using the recorded GSN-HydroCel-129 geometry. Pair-level survivorship and the same derived-feature QC were applied throughout. The 0% scenario was evaluated without deletion.

The primary condition was 30% removal, separately for each loss mechanism. For each available reference-eligible state-mask row, baseline reports every eligible masked call; the hybrid policy may report, qualify or abstain. We computed:

\[
\widehat R_{\mathrm{report}}=
 \frac{\sum_i \mathbf 1\{A_i=\mathrm{REPORT}\}\,\mathbf 1\{D(O_i)\ne D(S_i)\}}
 {\sum_i \mathbf 1\{A_i=\mathrm{REPORT}\}},
\]

with baseline discordance defined analogously among **all available eligible calls**. REPORT coverage was the proportion of reference-eligible cases assigned REPORT; QUALIFY and ABSTAIN were likewise tabulated. The comparison therefore **does not condition both approaches on identical decisions being issued**. This is a *selective risk–coverage* comparison, not a conventional paired classification-accuracy comparison on identical cases.

At 30% loss, each mechanism contained **53,000 state-mask decisions** (265 subjects × 2 states × 100 repeated masks). Repeated masks from a participant were not independent sampling units. Uncertainty for differences in conditional rates was evaluated using **2,000 paired subject-cluster bootstrap replicates**. Bootstrap bounds are descriptive uncertainty intervals and do not establish a uniform finite-sample upper bound on selective risk. The two primary loss patterns and other rates are correlated and are not treated as independently replicated cohorts.

### 2.6 Calibration and failure checks

Before inspecting the independent results, a supplementary audit fixed ten equal-width risk bins (0.0–1.0) for reference-eligible, masked **negative** decisions. It compared mean predicted omission probability with observed surrogate disagreement, Brier score, and expected calibration error. No parameters or thresholds were updated from this audit.

We also checked zero-loss EO alert fraction against its nominal 5% objective, and assessed whether the empirical 4% REPORT disagreement objective survived all test scenarios. Failure of either objective was reported rather than corrected using the holdout.

### 2.7. Subsequent prospectively frozen Extension B and independent Release 8 test

After the original Release 9 evaluation had been inspected, we designed an **additional, separate** extension testing whether the original policy's spatial missing-pair concentration feature adds information beyond the same risk model without that feature. This was not part of the original R9 hypothesis, and R9 was treated as a **spent** holdout. An R10-only four-feature nonspatial logistic model was fitted on the exact same seven-seed training masks used to fit the original full spatial model. R10 calibration data alone selected comparator score thresholds to approximate original REPORT coverage at 30% deletion separately for random and spatial-cap loss. The fixed external comparator set was nonspatial logistic (co-primary challenger), missing-fraction only, margin-only, pseudorandom allocation and a prespecified alternate use of the original spatial risk; all arms shared the identical frozen base alert.

Release 8 (NEMAR on005512 v1.0.0) was screened using **metadata only**: 223 resting-state subject identifiers, with zero participant-ID overlap against R9, R10 or previously inspected R11. Before accessing any R8 EEG, we sealed the test manifest, code, policy, coefficients, threshold values, mask seeds and resampling plan under Extension B SHA-256 `d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f`. Of 223 accounted recordings, 221 were analyzable; two lacked required EO/EC event markers.

The co-primary conditions were **30% random and 30% spatial-cap electrode deletion**, with 100 fixed masks per mechanism. Success required, in **both** conditions, an observed absolute REPORT-coverage difference ≤1 percentage point and a paired subject-cluster bootstrap **97.5%** confidence interval for the spatial-minus-nonspatial conditional REPORT-discordance difference whose upper bound was below zero. There were 2,000 subject-level bootstrap replicates; fixed masks and the two states of a recording are correlated. The 1-point coverage criterion is a **descriptive gate**, not a formal equivalence interval. Secondary 15%/45% losses, risk calibration, EO alert rates and spatial-mask heterogeneity were evaluated without refitting or threshold adjustment.

The frozen evaluator initially referenced a superseded protocol **filename**. For its one-shot independent execution, a documented isolated temporary pathname alias mapped that filename to the **exact frozen final V2 protocol bytes**, without altering either scientific protocol, evaluator source, or its pre-access SHA-256. This post-acquisition execution-path compatibility fix is disclosed separately in `EXTENSION_B_R8_EXECUTION_PATH_ADAPTER_AUDIT.json`; it did not change the scientific methodology. Run ID was `a826df1b-1afe-4ee2-8425-4d1af2964ff7` and the independent result checksum was `69d1b44537f5ab4195c109283ff57759ba177d61e767ee51b02709589e873c0f`.

## 3. Results

### 3.1 Independent 30% deletion outcomes

| Electrode loss | Baseline discordance among eligible | Hybrid discordance among REPORT | Conditional difference, pp (95% subject-bootstrap CI) | REPORT | QUALIFY | ABSTAIN |
|:--|--:|--:|:--|--:|--:|--:|
| 30% random | 5.136% | 4.082% | −1.054 (−1.341, −0.792) | 87.674% | 2.434% | 9.892% |
| 30% spatial cap | 2.756% | 2.057% | −0.700 (−0.937, −0.492) | 77.877% | 1.457% | 20.666% |

The reduction is attributable to **selective reporting**, not increased success on the identical set of issued cases. In the random setting, baseline eligibility was **90.108%** while hybrid REPORT coverage was **87.674%**; the hybrid additionally flagged 2.434% as QUALIFY. At 30% spatial-cap deletion, baseline eligibility was **79.334%** and hybrid REPORT coverage was **77.877%**. Thus almost all the coverage reduction relative to the eligible baseline was reclassification of difficult eligible cases to QUALIFY, whereas most abstentions arose from inability to meet the minimum-pair requirement.

Within the high-risk QUALIFY subset at 30% deletion, surrogate disagreements were **43.10% (random)** and **40.16% (spatial cap)**. This suggests the small qualified subset is enriched for instability but makes it unsuitable for unqualified clinical reporting.

### 3.2 Loss-rate and spatial-pattern sensitivity

| Deletion | Mechanism | Baseline discordance | REPORT discordance | REPORT coverage | QUALIFY | ABSTAIN |
|---:|:--|---:|---:|---:|---:|---:|
| 0% | None | 0.000% | 0.000% | 100.000% | 0.000% | 0.000% |
| 15% | Random | 2.648% | 2.586% | 99.685% | 0.134% | 0.181% |
| 15% | Spatial cap | 2.516% | 1.750% | 97.334% | 2.017% | 0.649% |
| 30% | Random | 5.136% | 4.082% | 87.674% | 2.434% | 9.892% |
| 30% | Spatial cap | 2.756% | 2.057% | 77.877% | 1.457% | 20.666% |
| 45% | Random | 7.000% | 4.557% | 47.449% | 2.985% | 49.566% |
| 45% | Spatial cap | 3.509% | 2.506% | 61.726% | 1.611% | 36.662% |

The relative behavior of the two loss mechanisms is not monotonic. Spatial caps sometimes removed many of the selected pairs at once, causing greater abstention, but also left other pair groups intact; random deletion often damaged pairs more diffusely, leaving more apparently eligible but discordant decisions. Neither mechanism should be labeled a universally harder real-world adversary. They are controlled simulated failures.

The **exact** action rule—report only eligible positive or no-loss decisions—had zero surrogate mismatches in its REPORT subset by mathematical construction, but at 30% deletion its REPORT coverage was only **15.268%** under random loss and **30.892%** under spatial-cap loss. This is a deliberately restrictive stability guarantee, not a clinical performance result.

### 3.3 False-alert and positive-rate checks

At 0% deletion, the observed **EO alert fraction was 6.038%**, exceeding the intended 5% EO level; the EC positive fraction was **37.736%**. Under 30% random deletion, the unconditional EO alert and EC positive fractions were **3.909%** and **26.626%**, respectively; under 30% spatial-cap deletion they were **4.068%** and **26.472%**. Changes in these rates cannot be interpreted as improved diagnostic specificity or sensitivity. A reduction in positive calls with missing electrodes is not proof of safer detection.

The nominal empirical **4% conditional REPORT disagreement** threshold was not satisfied at 30% random deletion (**4.082%**) or at 45% random deletion (**4.557%**). It would therefore be incorrect to describe this policy as ensuring 4% risk control across releases or patterns.

### 3.4 Independent calibration

For available, negative masked assessments at 30% random loss, mean predicted omitted-positive risk was **5.015%** and observed surrogate discordance was **6.184%**, with ten-bin expected calibration error **1.169 percentage points**. At 30% spatial-cap loss, mean prediction was **3.264%**, observed discordance **3.413%**, and expected calibration error **0.329 percentage points**. At 45% random deletion, mean predicted risk **7.111%** also underestimated the **8.261%** observed. These results constitute a **negative external transport finding** for perfect risk calibration, especially under uniform deletion.

Calibration metrics average many correlated mask-level rows. Their sampling uncertainty is not provided by merely dividing by the number of masks; any future comparison needs subject-cluster intervals or a new independent cohort.

### 3.5. Prospectively frozen Release 8: spatial-ablation and secondary controls

The R8 independent extension had **223 accounted rest-state subjects, 221 usable and two excluded for missing EO/EC events**. The number of reference-eligible no-loss EO states was 220 because eligibility is state-specific. No additional model fitting, calibration or cutoff selection was performed using R8 results.

| 30% deletion | Spatial hybrid conditional REPORT discordance | Nonspatial logistic discordance | Spatial − nonspatial (paired 97.5% subject-bootstrap CI) | Spatial REPORT coverage | Nonspatial REPORT coverage |
|:--|--:|--:|:--|--:|--:|
| Random | 5.654% | 5.588% | +0.066 pp (−0.008 to +0.144) | 81.077% | 80.936% |
| Spatial cap | 2.102% | 2.103% | −0.001 pp (−0.043 to +0.042) | 75.127% | 75.109% |

Both observed coverage differences passed the prespecified ≤1 percentage-point descriptive gate, but **neither confidence interval excluded zero in the direction favoring the spatial hybrid**. Thus the spatial-feature co-primary superiority hypothesis **failed**. This is not evidence of strict equivalence; the study was not designed as a formal equivalence trial.

Against *missing-fraction-only* gating, the hybrid had less conditional discordance: at 30% random deletion, difference −1.109 percentage points (97.5% CI −1.544 to −0.742) with a −0.948-point coverage gap; under spatial-cap deletion, −1.059 points (CI −1.447 to −0.695) with a −0.293-point gap. These are **secondary risk-triage comparisons**, not evidence for incremental spatial-feature value. Its spatial-cap comparison with random reporting had a 1.505-percentage-point coverage difference, exceeding the precommitted 1-point gate; a matched-coverage superiority claim is therefore withheld.

At 30% random deletion, the spatial hybrid reported **81.08%**, qualified **2.95%** and abstained **15.97%**; under spatial-cap loss, the proportions were **75.13%, 2.45% and 22.42%**. The 4% conditional risk objective failed in the random condition (5.65%) and passed under spatial cap (2.10%). At 45% random loss, definitive REPORT risk rose to **5.90%** with **38.20%** coverage. Spatial heterogeneity was substantial: some prespecified spatial masks yielded **zero REPORT coverage**, even when the median across masks was much higher.

External calibration exposed additional instability. At 30% random loss, observed disagreement among eligible negatives was **8.693%** versus mean frozen risk prediction **6.080%** (10-bin ECE 2.733 percentage points). At 30% spatial-cap loss, rates were **4.507%** observed versus **4.641%** predicted (ECE 0.316 points). The unmasked EO alert fraction was **24/220 = 10.909%** (exact 95% binomial interval 7.116%–15.796%), failing the nominal 5% threshold. None of these surrogate physiological alert rates measures clinical diagnostic specificity.

The full 15%/30%/45% comparator table, per-mask spatial stress results, calibration bins, exclusion records, confidence intervals and source checksums are preserved in `EXTENSION_B_R8_INDEPENDENT_RESULTS.json` and the verified final technical report `INDEPENDENT_R8_EXTENSION_B_FINAL_REPORT_2026-11-13.md`.

## 4. Discussion

### 4.1 What the independent study establishes

In an independently untouched release, an immutable hybrid policy provided a **lower observed disagreement rate among its definitive reports** than the baseline risk among all otherwise eligible assessments. The appropriate utility interpretation is: the method can avoid definitive answers on an enriched set of unstable cases, while forcing a clinician or downstream system to accept additional qualified or missing assessments.

Two caveats matter for the effect estimate. First, these are **different denominators**: one method excludes cases the other reports. They cannot be sold as improvements in classification accuracy at fixed coverage or as proof that the underlying binary classifier becomes intrinsically more accurate. Second, because both predictors are evaluated against the *same complete-data model* rather than an independent endpoint, good agreement is a form of self-consistency, not a demonstration of real-world correctness.

### 4.2 Statistical guarantee versus learned score

The exact positive-invariance property follows directly from maximum monotonicity over a fixed set of pair statistics. It requires no model fitting and is fully conditional on fixed preprocessing and the original QC-valid pair values. It also cannot make a negative masked call safe: a deleted pair may contain an arbitrarily high value. Calling the positive property a "clinical reliability certificate" without qualifiers would be misleading.

The logistic negative-risk estimator adds the practically useful distinction between low and high expected disagreement, but its threshold does **not** carry a distribution-free selective-risk guarantee. In fact the independent cohort reveals empirical target violations and under-calibration. The principal methodological insight is **explicit separation of exact decision stability, empirical risk triage, and policy coverage**, not a universal new theorem or a validated clinical guarantee.

### 4.3 Relation to existing work and originality

Dynamic spatial filtering [1] addresses robustness of representations under noisy/missing EEG channels; the present layer instead triages a **fixed pre-existing assessment**. Conformal gating for motor-imagery decisions [2] already demonstrates abstention trade-offs in EEG, so the broader idea of refusing uncertain EEG predictions is **not novel**. A 2026 EEG fatigue-monitoring calibration audit [3] likewise documents risks of transporting confidence across people and data distributions. The potentially publishable contribution is the *specific combination* of a formally delimited one-sided max-statistic stability result, an empirical negative-risk classifier using spatial loss descriptors, a three-action policy, and prespecified two-mechanism external-release testing with explicit failures.

A reviewer may fairly regard this as an **incremental methodological integration**, because the positive monotonicity is elementary, the risk model is logistic regression, and the external comparison does not establish controlled risk. A stronger methods claim would require further comparisons with confidence-only abstention, random abstention matched by coverage, existing selective-risk procedures, improved deployment-appropriate calibration, and out-of-distribution stress tests on a *new* independent cohort.

### 4.4 Interpretation and generalizability

Several features limit translation. The EO/EC response is a physiological surrogate rather than a clinician-adjudicated condition. The 12 selected pairs, threshold, and risk features arise from this dataset and montage, potentially yielding release-specific behavior. Both deletion mechanisms remove electrodes but do not synthesize corrupted waveforms, electrode movement, changing montage, interference, or temporal drift. Spatial-cap geometry is a stylized failure model, not a patient-specific dropout distribution. Some QC and event-marker failures were excluded; the four excluded R9 records limit applicability to fully evaluable source files. EO alert and EC positive rates are not clinical specificity/sensitivity. Finally, the 100 masks and two states per person share the same recording; **265**, not 53,000, is the independent subject count per condition.

### 4.5 Implications and necessary follow-up

The present framework is most defensible as an **audit layer for whether a computed result is stable enough to communicate without qualification**. A deployment system could label mathematical positive-restoration stability separately from estimated negative omission risk. To make this clinically useful would require real channel failure distributions, adjudicated endpoints, a defined cost model for deferred cases, task-level clinical decisions, external probability calibration, and an additional untouched independent cohort. Release 9 is now **spent** for development: recalibration using its outcomes would forfeit a second clean test on that release.

### 4.6. Interpretation of the failed independent spatial-ablation hypothesis

The new Release 8 test answers an important alternative explanation for the original report/qualify/abstain improvement: **the spatial-loss descriptor may not be needed** to obtain most of the available case-selection benefit. Unlike comparing selective REPORT with all eligible calls, the R8 co-primary comparison held observed reporting coverage approximately fixed and used an otherwise-identical risk learner with the spatial feature removed. The observed differences were near zero, with intervals crossing zero. At the prespecified operating point, the data therefore do not support a spatial feature contribution. Any claim of a spatially superior method would be inconsistent with the frozen independent test.

The positive secondary comparisons with missing-fraction-only gating suggest that model-based omission-risk ordering can be useful for deciding which computed EEG assessments to communicate definitively. This is an incremental utility result about **triage selection**, not clinical accuracy, and secondary intervals must not substitute for the co-primary failure. The pattern also illustrates why conditional risk alone is insufficient: one can reduce error among reported cases by reporting fewer, which is why the R8 comparison imposed an observed coverage gate.

The more consequential deployment limitation is **control failure under distribution shift**. Both R9 and R8 showed target misses; R8 showed 5.65% definitive risk under random deletion and 10.91% unmasked EO alerts, despite fixed R10-derived operating thresholds. Negative-decision disagreement was also underpredicted under random masking. These results do not justify claims of a transferable risk ceiling. The exact positive-restoration invariant remains mathematically valid for fixed inputs and preprocessing but cannot certify physiological or clinical truth. Stronger guarantees would require a separate calibrated decision-control strategy and an independent prospective test.

## 5. Conclusion

On two separately structured external evaluations, a transparent report/qualify/abstain layer exposed—and in certain comparisons preferentially deferred—decisions unstable to simulated EEG electrode loss. The precise one-sided max-statistic invariant is narrow but exact; negative-decision risk is empirical and can be miscalibrated. The later **independently frozen Release 8 ablation failed to show incremental value from the tested spatial-loss feature** at near-matched reporting coverage. A simpler nonspatial logistic gating rule performed comparably, while model-based gating was better than some simpler secondary heuristics. Both the original R9 experiment and the subsequent R8 experiment detected departures from nominal 4% selective-risk or 5% EO-alert objectives. The paper therefore supports a conditional, **mixed/negative methodological finding about selective reliability**, not validated clinical decision-making or a guaranteed safety certificate.

## Transparency, limitations, and reproducibility

**Data:** Healthy Brain Network NEMAR Release 10, on005515 v1.0.0 (development); Release 9, on005514 v1.0.0 (first independent original-policy evaluation); Release 8, on005512 v1.0.0 (subsequent prospectively frozen extension, selected after inspection of R9). Release 11 was previously seen and was not a clean Study 2 validation cohort. R8's 223 ID-overlap-screened resting-state candidates yielded 221 usable records and two documented exclusions. The public R8 dataset records a CC BY-SA 4.0 license; manuscript reuse and derived-data obligations require compliance review. Public data license and original collection ethics apply; any article-level ethics declaration must be confirmed by the authors and target journal.

**Frozen provenance:** Study 1 R10 SHA-256 `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`; Study 2 freeze SHA-256 `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af`. Primary external run `853a8b38-df55-4266-81e0-18ac691af033`. Supplementary calibration run `21d54542-d8e2-4307-be76-5dfce6baa78d`. Source files: `hbn_study2/evaluate_frozen_r9.py`, `STUDY2_FROZEN_BEFORE_R9.json`, `R9_INDEPENDENT_EVALUATION_RESULTS.json`, `R9_SUPPLEMENTARY_CALIBRATION.json`, `RELEASE9_PRE_SPECIFIED_VALIDATION_PLAN.md`, and `R9_CALIBRATION_ANALYSIS_PLAN_BEFORE_PRIMARY_RESULTS.md`.

**Extension B provenance:** Final prospective extension SHA-256 `d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f`; one-shot independent R8 run `a826df1b-1afe-4ee2-8425-4d1af2964ff7` and result SHA-256 `69d1b44537f5ab4195c109283ff57759ba177d61e767ee51b02709589e873c0f`. A technical path compatibility alias is documented and source hashes remained intact. Post-hoc read-only audit run `b5f237d5-6007-4fcc-9e75-29982c02a8d2` independently verified summary metrics and provenance.

**Reporting restrictions:** The results are surrogate agreement and not disease classification. Calibration and bootstrap intervals are correlated-mask estimates, not independent row-level evidence. Study 1 scientific files were preserved. This manuscript has not been independently peer reviewed. Authorship, ethics/declarations and final target-journal formatting must be approved by the authors; no clinical efficacy or diagnostic performance conclusions are claimed.

## References

1. Banville H, Wood SUN, Aimone C, Engemann D-A, Gramfort A. Robust learning from corrupted EEG with dynamic spatial filtering. *NeuroImage*. 2022;251:118994. https://doi.org/10.1016/j.neuroimage.2022.118994
2. Xing S, Nagarajan A. From confidence to caution: conformal gating for cross-session motor imagery brain–computer interfaces. *Journal of Neural Engineering*. Published online October 2026. https://doi.org/10.1088/1741-2552/aead26
3. Kumar S, Jha VK. Coverage collapse and deceptive calibration in EEG fatigue monitoring: a cross-dataset audit under within-session and cross-subject shift. *Journal of Neural Engineering*. Published online 5 November 2026. https://doi.org/10.1088/1741-2552/aebe6a
4. Shirazi SY, Franco A, Hoffmann MS, Esper NB, Truong D, Delorme A, Milham M, Makeig S. Healthy Brain Network (HBN) EEG — Release 9 (v1.0.0). NEMAR; 2026. https://doi.org/10.82901/nemar.on005514
5. Shirazi SY, Franco A, Hoffmann MS, Esper NB, Truong D, Delorme A, Milham M, Makeig S. Healthy Brain Network (HBN) EEG — Release 10 (v1.0.0). NEMAR; 2026. https://doi.org/10.82901/nemar.on005515
6. Alexander LM, et al. An open resource for transdiagnostic research in pediatric mental health and learning disorders. *Scientific Data*. 2017;4:170181. https://doi.org/10.1038/sdata.2017.181

7. Shirazi SY, Franco A, Hoffmann MS, Esper NB, Truong D, Delorme A, Milham M, Makeig S. Healthy Brain Network (HBN) EEG — Release 8 (v1.0.0). NEMAR; 2026. https://doi.org/10.82901/nemar.on005512
