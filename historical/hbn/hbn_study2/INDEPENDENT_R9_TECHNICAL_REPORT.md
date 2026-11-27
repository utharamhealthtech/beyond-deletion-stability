# Study 2 — Frozen independent R9 validation and secondary calibration

**Completed:** 2026-11-12T23:12:52.656412+00:00 (UTC). **Source:** HBN Release 9 on005514 v1.0.0. **Study 1 R10 immutable hash:** `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`; **Study 2 freeze:** `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af`.

## Result
269 R9 IDs accounted; 265 extracted, 4 explicitly excluded and 265 eligible. No R9 fit, threshold selection or recalibration. The new Study 2 policy was frozen before accessing R9 subject EEG. The previously examined R11 data are not an independent Study 2 test.

At 30% random deletion, REPORT-only disagreement against the unmasked same-12-pair surrogate was **4.082%** versus **5.136%** for all available cases (difference **-1.054 pp**, paired subject bootstrap 95% CI [-1.341 pp, -0.792 pp]). At 30% spatial-cap deletion, **2.057%** versus **2.756%** (difference **-0.700 pp**, paired 95% CI [-0.937 pp, -0.492 pp]). This comparison changes the reporting subset and does not measure improvement on an identical set of cases. Bootstrap clusters subjects rather than dependent masks.

| Loss % | Mechanism | Baseline discordance | REPORT discordance | REPORT | QUALIFY | ABSTAIN | Exact REPORT |
|---:|:--|---:|---:|---:|---:|---:|---:|
| 0 | none | 0.000% | 0.000% | 100.000% | 0.000% | 0.000% | 100.000% |
| 15 | random | 2.648% | 2.586% | 99.685% | 0.134% | 0.181% | 20.019% |
| 15 | spatial_cap | 2.516% | 1.750% | 97.334% | 2.017% | 0.649% | 48.262% |
| 30 | random | 5.136% | 4.082% | 87.674% | 2.434% | 9.892% | 15.268% |
| 30 | spatial_cap | 2.756% | 2.057% | 77.877% | 1.457% | 20.666% | 30.892% |
| 45 | random | 7.000% | 4.557% | 47.449% | 2.985% | 49.566% | 7.702% |
| 45 | spatial_cap | 3.509% | 2.506% | 61.726% | 1.611% | 36.662% | 21.113% |

At 30% random, QUALIFY cases had 43.101% surrogate disagreement; at 30% spatial-cap, 40.155%. These are narrow, high-risk subsets, not clinical conditions.

## Calibration audit (secondary, fixed bins)
A separate fixed-bin calibration script and analysis plan were saved before inspecting R9 primary performance. It tests frozen miss-risk probabilities only for reference-eligible, available **negative** masked decisions. The target is surrogate disagreement, not disease probability. No R9 parameter fitting.

| Loss scenario | Mean predicted | Observed | 10-bin ECE | Unique subjects |
|:--|---:|---:|---:|---:|
| 0.15:random | 2.156% | 3.280% | 1.124 pp | 263 |
| 0.15:spatial_cap | 3.385% | 3.125% | 0.325 pp | 262 |
| 0.3:random | 5.015% | 6.184% | 1.169 pp | 265 |
| 0.3:spatial_cap | 3.264% | 3.413% | 0.329 pp | 262 |
| 0.45:random | 7.111% | 8.261% | 1.167 pp | 265 |
| 0.45:spatial_cap | 4.015% | 4.308% | 0.455 pp | 262 |

**Warning:** At 30% random deletion, mean predicted disagreement was 5.015% versus 6.184% observed. The frozen risk model underestimates risk in the random-loss scenarios. ECE is descriptive, not independently replicated per mask.

## Scientific boundary and failure criteria
- The **4% empirical REPORT disagreement objective was not uniformly transported**: 30% random 4.082%; 45% random 4.557%.
- At 0% loss, EO alert rate 6.038%, above the nominal 5% alert objective.
- The exact-positive invariance property and zero empirical reference disagreements in the exact action subset are consequences of fixed maximum statistic under deletion, not proof of clinical correctness.
- The baseline reference is a **pre-erasure same-12-pair surrogate**, not human-adjudicated EEG or psychiatric diagnosis. Mask repetitions are correlated within subject. The result does not show diagnostic, therapeutic, or real-world monitoring utility.
- R9 is now spent as an independent holdout. Any redesign requires an additional untouched dataset or nested development protocol, not new tuning on R9.

## Reproducibility
- Primary run: `853a8b38-df55-4266-81e0-18ac691af033`; primary result: `hbn_study2/R9_INDEPENDENT_EVALUATION_RESULTS.json`
- Supplementary run: `21d54542-d8e2-4307-be76-5dfce6baa78d`; result: `hbn_study2/R9_SUPPLEMENTARY_CALIBRATION.json`
- Calibration plan saved before reading primary results: `hbn_study2/R9_CALIBRATION_ANALYSIS_PLAN_BEFORE_PRIMARY_RESULTS.md`
- Study1 lock and Study2 frozen SHA checks passed without modifications.

## Related literature and originality caution
Banville et al. 2022: https://doi.org/10.1016/j.neuroimage.2022.118994; Xing & Nagarajan 2026: https://doi.org/10.1088/1741-2552/aead26; Kumar & Jha 2026: https://doi.org/10.1088/1741-2552/aebe6a. EEG channel corruption, EEG conformal gating and cross-dataset calibration have precedents. Defensible novelty is the specific **exact-positive-invariance plus empirical negative-risk triage** framework and its independent spatial-missingness/coverage evaluation. Novelty should not be overstated.

**Assessment:** Independent evidence supports a selective reference-stability improvement with measurable coverage cost. Risk calibration does not fully transfer under random missingness, and an independent clinical endpoint is absent. A methodology paper is feasible with narrow claims, but the study is not yet evidence of clinical utility or guaranteed alert/risk control.
