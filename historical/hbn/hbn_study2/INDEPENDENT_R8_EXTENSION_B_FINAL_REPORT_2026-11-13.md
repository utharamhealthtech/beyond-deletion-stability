# Study 2 — Independent Release 8 Extension B: Final Technical Report

**13 November 2026 · Final experimental report, not a clinical validation or publication acceptance claim**

**Bottom line.** The independent prospective Extension B test was executed once, after a documented pre-access freeze, in **221 usable Release 8 recordings (223 accounted; two prespecified-source exclusions)**. Its **co-primary hypothesis that spatially informed risk triage outperforms an otherwise identical nonspatial risk estimator at matched coverage was NOT supported**. Both versions were substantially better than simple missing-fraction gating in this surrogate exercise, but a spatial descriptor did not add verified value. Further, the original hybrid violated the 4% conditional-report disagreement objective under random deletion and the zero-loss EO alert fraction was 10.91%, above the 5% nominal goal. The correct result is a **mixed/negative reliability-transport finding**, not a spatial-novelty breakthrough.

## 1. Scientific question and precommitments

The frozen binary algorithm evaluates fixed alpha-power-derived selected EEG electrode-pair signals and checks agreement against the **same recording's unmasked 12-pair decision**. It does **not** predict a clinical diagnosis or adjudicated adverse outcome. An eligible masked positive has exact restoration stability by max-statistic monotonicity; an eligible masked negative may miss an unobserved positive selected pair. The triage layer decides **REPORT, QUALIFY or ABSTAIN** without changing the underlying binary alert rule. Thus selective-reference disagreement is conditional on which assessments are definitively reported; it is not clinical accuracy.

The Extension B question was specified after the earlier Release 9 results: at approximately matched REPORT coverage, does the original spatial-risk hybrid outperform a logistic risk estimator using the **same R10 training masks, same regularization and all features except spatial concentration**? Both methods use the same fixed base model and frozen thresholds; the newer nonspatial comparator was trained and calibrated on Release 10 alone. Release 11 was already inspected and is only exploratory; Release 9 was used for previous evaluation and cannot be treated as a fresh holdout for Extension B.

**Release 8 (NEMAR on005512 v1.0.0)** was screened at the metadata level and contained 223 resting-state subject IDs with zero ID overlap against R9/R10/R11. Before any R8 EEG access, its protocol, extractor, evaluator, comparator coefficients, R10 thresholds, test mask seeds and bootstrap plan were frozen under SHA-256 `d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f`. The V2 protocol source itself was sealed as `71779262d30538d5a5de6bb675d3bf41654e75e85f4acf2628bd40adc2690e08`. This is a prospective **internal computational freeze**, **not** an independently registered preregistration.

The primary conditions were 30% *uniform random* and 30% *spatially concentrated cap* electrode loss, with 100 fixed mask draws per condition. A success required, separately in **both** primary conditions, an observed absolute REPORT-coverage gap ≤1 percentage point and the **upper bound of the paired subject-bootstrap 97.5% confidence interval for spatial minus nonspatial report discordance below zero**. Secondary conditions included 0%, 15% and 45% loss. An observed coverage gap ≤1 point is a pragmatic descriptive gate, **not a formal equivalence test**. The bootstrap used 2,000 resamples of subjects; repeated mask rows were not treated as independent subjects.

## 2. Execution and immutable provenance

The guarded extraction controller **`6f3ff559-4d44-4c1f-8937-4fc782fea3dd`** completed successfully: 223/223 manifest subjects accounted for, **221 saved** and two exclusion records (missing eyes-open/eyes-closed event markers). The one-shot independent evaluator **`a826df1b-1afe-4ee2-8425-4d1af2964ff7`** completed successfully, saved `hbn_study2/EXTENSION_B_R8_INDEPENDENT_RESULTS.json`, and passed a separate read-only post-run numerical audit **`b5f237d5-6007-4fcc-9e75-29982c02a8d2`**.

One frozen evaluation-script reference accidentally used an older **protocol pathname**, although the freeze had hashed the final V2 protocol. The evaluation was executed with an **isolated temporary pathname alias to the identical frozen V2 bytes**, without modifying the original evaluator or either protocol version, any source hash, fit, cutoff or scientific rule. This technical correction occurred after R8 acquisition and is transparently disclosed; it is not a scientific method revision. Provenance file: `hbn_study2/EXTENSION_B_R8_EXECUTION_PATH_ADAPTER_AUDIT.json`.

| Immutable item | SHA-256 |
|:--|:--|
| Study 1 frozen R10 | `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a` |
| Original Study 2 frozen policy | `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af` |
| Prospective Extension B freeze | `d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f` |
| Independent R8 results | `69d1b44537f5ab4195c109283ff57759ba177d61e767ee51b02709589e873c0f` |

There was **no model refitting, threshold update, R8-assisted policy selection or repeat of the one-shot R8 evaluation**.

## 3. Co-primary matched-coverage results

| 30% electrode loss | Spatial-hybrid REPORT discordance | Nonspatial REPORT discordance | Spatial minus nonspatial | Paired 97.5% subject-bootstrap CI | REPORT coverage: spatial vs nonspatial | Spatial-superiority criterion |
|:--|--:|--:|--:|:--|:--|:--|
| Random | 5.65% | 5.59% | 0.066 pp | [-0.008 pp, 0.144 pp] | 81.08% vs 80.94% | **No** |
| Spatial cap | 2.10% | 2.10% | -0.001 pp | [-0.043 pp, 0.042 pp] | 75.13% vs 75.11% | **No** |

**Interpretation:** At 30% random loss, the spatial model's discordance was **slightly higher** (worse) than the nonspatial comparator, with uncertainty spanning zero. Under concentrated spatial loss, the difference was essentially zero, also with uncertainty spanning zero. The two coverage gaps were small and passed the nominal descriptive gate. **Neither co-primary superiority requirement passed.** R10-only developmental effects cannot overturn this independent result.

At 30% random loss, the spatial-hybrid action mix was REPORT **81.08%**, QUALIFY **2.95%**, and ABSTAIN **15.97%**. At 30% spatial loss, it was REPORT **75.13%**, QUALIFY **2.45%**, and ABSTAIN **22.42%**. The methods' identical underlying binary predictions make this a reporting-allocation comparison rather than an intrinsic classifier accuracy comparison.

## 4. Secondary benchmarks and sensitivity analyses

Prespecified secondary comparator differences (spatial hybrid minus comparator; a negative risk difference favors the spatial hybrid):

| 30% loss mechanism | Comparator | Risk difference | Paired 97.5% CI | Coverage difference | Observed 1-pp coverage gate |
|:--|:--|--:|:--|--:|:--|
| Random | margin only | -0.112 pp | [-0.501 pp, 0.290 pp] | 0.748 pp | Pass |
| Random | missing fraction | -1.109 pp | [-1.544 pp, -0.742 pp] | -0.948 pp | Pass |
| Random | random | -1.222 pp | [-1.651 pp, -0.798 pp] | -0.502 pp | Pass |
| Spatial cap | margin only | -0.965 pp | [-1.390 pp, -0.557 pp] | -1.193 pp | Fail |
| Spatial cap | missing fraction | -1.059 pp | [-1.447 pp, -0.695 pp] | -0.293 pp | Pass |
| Spatial cap | random | -1.290 pp | [-1.719 pp, -0.907 pp] | -1.505 pp | Fail |

The original spatial hybrid outperformed missing-fraction-only selection in both primary settings, and random reporting allocation in the random-loss scenario, with confidence intervals excluding zero and observed coverage gaps no greater than 1 percentage point. **These are secondary analyses**, not rescue evidence for the failed hypothesis that the *spatial feature* adds value. The spatial-cap comparison with random allocation and margin-only gating failed the precommitted coverage gate, so we make **no matched-coverage superiority claim** for those comparisons.

The complete 15%/30%/45% sensitivity analysis is descriptive: these secondary conditions reuse R10-calibrated 30% cutoffs and therefore need not match coverage across strategies.

| Deletion | Loss pattern | Spatial REPORT risk | Nonspatial REPORT risk | Spatial REPORT coverage | Nonspatial REPORT coverage |
|--:|:--|--:|--:|--:|--:|
| 15.00% | Random | 3.06% | 3.04% | 98.30% | 98.30% |
| 15.00% | Spatial cap | 1.71% | 1.72% | 97.21% | 97.22% |
| 30.00% | Random | 5.65% | 5.59% | 81.08% | 80.94% |
| 30.00% | Spatial cap | 2.10% | 2.10% | 75.13% | 75.11% |
| 45.00% | Random | 5.90% | 5.69% | 38.20% | 37.97% |
| 45.00% | Spatial cap | 3.07% | 3.01% | 67.43% | 67.31% |

Extreme spatial patterns also matter. Across the 100 prespecified 30% spatial masks, minimum REPORT coverage was **0.00%**, even though median mask-specific coverage was **97.27%**; the highest mask-specific conditional REPORT disagreement with reportable cases was **7.63%**. At 45% loss, minimum coverage was **0.00%** and highest conditional disagreement **7.89%**. These mask-specific rates are not independent estimates (the same subjects are reused) and illustrate possible localized failure rather than population-level worst-case certification.

## 5. Risk transport, calibration and false-alert targets

The hybrid's nominal **4% conditional REPORT disagreement** goal failed in the independent R8 30% random condition (**5.65%**) but passed in the 30% spatial-cap condition (**2.10%**). Its 30% random conditional risk also exceeded the earlier R9 value of 4.08%. This does not justify changing a cutoff on either held-out release.

At zero deletion, **24/220 reference-eligible eyes-open states produced an alert: 10.91%** (exact 95% binomial interval **7.12%–15.80%**). This **fails** the nominal 5% EO alert goal. The EO alert fraction is a physiological threshold surrogate, **not a clinical false-positive rate**.

For available eligible **negative** 30% masked decisions:

| Loss pattern | Predicted negative disagreement | Observed disagreement | Brier score | 10-bin ECE |
|:--|--:|--:|--:|--:|
| Random | 6.08% | **8.69%** | 0.0679 | 2.73% |
| Spatial cap | 4.64% | **4.51%** | 0.0338 | 0.32% |

Random-loss risk was appreciably **underpredicted** on R8, and the spatial condition was closer to calibration. These diagnostics involve repeated correlated masks and are not subject-independent calibration observations. Neither the 4% risk target nor the 5% EO target can be characterized as prospectively guaranteed or externally controlled.

## 6. Implications for novelty and publication

**Verified methodological contribution:** an operational separation of exact, narrowly defined positive-restoration invariance from empirical negative omission risk and explicit REPORT/QUALIFY/ABSTAIN decisions; frozen external-release experiments; transparent coverage costs and failure reporting. **Not supported:** a claim that adding this particular spatial-concentration feature improves risk selection over its otherwise-identical nonspatial logistic ablation. Broad abstention and selective prediction are established ideas, including recent EEG work on conformal gating. This paper is potentially publishable as a rigorous, transparent *negative/mixed methodological validation and reliability audit* but is weaker as a claim of a new spatial-robustness algorithm.

The two independent tests have different scientific roles: R9 tested the original R10-frozen policy; R8 was held out for a **subsequent protocol designed after observing R9**. That sequential design should be stated explicitly. Neither R9 nor already inspected R11 is usable for new confirmatory tuning. A stronger future study needs naturally corrupted recordings, independent clinically meaningful endpoints, prospectively attainable false-alert control and new dataset-level replication.

**Scientific limitations:** same-recording full-information surrogate; an elementary max-statistic invariance rather than clinical proof; simulated electrode absence not measured failure; fixed 12-pair montage; internal rather than externally registered freeze; nonformal observed-coverage gate; fixed-mask-conditional bootstrap; two missing-event exclusions; R8 zero-loss EO reference sample `n=220` slightly below the full `n=221` because of native reference-QC eligibility. We make no disease-detection, diagnostic safety, treatment or clinical-effectiveness claims.

## 7. Reproducibility and editorial closeout

The complete evaluation artifact contains every per-deletion-rate action mix, predicted-risk calibration bin, per-spatial-mask descriptive result and all paired comparator intervals. It is stored with an immutable output checksum. The R8 summary is a **post hoc read-only representation of the one-shot output**; it does not alter the precommitted analysis.

Author identities/affiliations, the final ethics/data-access statement, journal formatting, and author approval remain editorial requirements before submission. The data are from NEMAR HBN (Release 8 DOI [10.82901/nemar.on005512](https://doi.org/10.82901/nemar.on005512)), documented CC BY-SA 4.0, with attribution and any required derivative-license obligations to be checked by the team.

### Selected related work and data attribution

- Banville et al. *Robust learning from corrupted EEG with dynamic spatial filtering*. NeuroImage 2022. https://doi.org/10.1016/j.neuroimage.2022.118994
- Xing & Nagarajan. *From confidence to caution: conformal gating for cross-session motor imagery brain–computer interfaces*. Journal of Neural Engineering, 23 Oct 2026. https://doi.org/10.1088/1741-2552/aead26
- Kumar & Jha. *Coverage collapse and deceptive calibration in EEG fatigue monitoring*. Journal of Neural Engineering, 5 Nov 2026. https://doi.org/10.1088/1741-2552/aebe6a
- Shirazi et al. *Healthy Brain Network EEG — Release 8*. NEMAR v1.0.0, 2026. https://doi.org/10.82901/nemar.on005512
- Alexander et al. *Healthy Brain Network cohort*. Scientific Data 2017. https://doi.org/10.1038/sdata.2017.181

**Final experimental verdict:** Frozen independent Extension B evaluation complete; primary superiority hypothesis **not supported**; secondary triage benefits and calibration/alert-control failures documented; original Study 1 and Study 2 scientific protocol/freeze files intact.
