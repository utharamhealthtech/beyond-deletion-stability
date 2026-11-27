# Scientific scope and limitations

This repository concerns EEG scoring and selective reporting under simulated electrode loss. The evidence is about constructed perturbations, physiological eyes-open/eyes-closed responses, and disagreement with the same model's native decision. It does not establish psychiatric diagnostic accuracy, treatment response, patient benefit or the safety of a clinical device.

## Archived manuscript versus later omission analysis

The archived manuscript's latest editorial revision is dated **21 November 2026**. Its own README explicitly states that the later HBN alert-omission extension is **not part of the manuscript or submission package**. The omission analysis is dated 18 November. The fact that it predates the final prose revision does not mean it was integrated: the 21 November change was a single clinical-interpretation paragraph, with existing results preserved.

The two endpoints answer different questions:

- The main paper asks whether selecting a subset of calls for REPORT lowers disagreement within that subset, and at what coverage cost.
- The omission audit asks how often a native model alert disappears after electrode loss and whether the gate prevents the resulting eligible negative from becoming a definitive REPORT.

Their results can coexist. On R9 at 30% random loss, the main reporting analysis reduced conditional disagreement from 5.14% to 4.08% by reducing coverage. In the separate omission audit, the gate qualified only 89/413 eligible EO omissions (21.55%) and 467/2,040 EC omissions (22.89%). That left 324/1,600 EO native-positive evaluations (20.25%) and 1,573/10,000 EC evaluations (15.73%) as silent negative REPORT outputs. The denominators differ; the rates must not be interchanged.

Across all 24 original-policy conditions in the omission report, most eligible omissions still became REPORT. All intercepted eligible omissions used QUALIFY. ABSTAIN reflected fewer than four surviving valid pairs, not an observed risk-based rescue of eligible omissions. This limits any broad claim that the policy reliably preserves native alerts. It does not turn the same model's native positive call into clinical ground truth.

The repository preserves this separation. A future integrated manuscript should explicitly add the post-hoc endpoint, methods, complete results and limitations. It should not silently replace or strengthen the archived manuscript's conclusions. The report's phrase “40–43% disagreement” refers to the rate inside QUALIFY, not omission interception or percentage of all errors prevented.

**Evidence:** archived submission README, “Clinical interpretation revision of 21 November 2026”; main manuscript §§4.3–5; separate `HBN_Alert_Omission_Audit`, §§1–4, 8–9 and Appendix A.

## Limits of the study design

- **Adaptive programme.** Dortmund was reused for development; MCWS variants were explored on existing cohorts; the reporting policy followed the pair-selection screen; the R8 extension followed R9 results. Separate local freezes do not make the whole programme prospectively specified. The R11 completion and omission extension are post hoc.
- **Simulated erasure.** Dortmund/LEMON channels were removed after feature extraction. HBN pair-local processing keeps surviving features fixed. This does not model amplifier faults, movement artifacts, altered global reference, refitted ICA, interpolation or other processing changes induced by real missing sensors.
- **Reference is a model.** Native alerts and EO/EC responses are surrogates. Neither model agreement nor the disappearance of an alert establishes clinical normality or neurological improvement.
- **Transport is limited.** HBN releases are subject-disjoint within the same research programme, with shared montage and processing. This is not independent-site or deployment validation. LEMON used its own fitted reference and calibration.
- **Selection and exclusions.** Extraction failures include absent eye-state markers. R10 also excluded an oversized raw file for an engineering limit. Such exclusions can affect the analysed population. R8 has 221 extracted people but 220 reference-eligible states per eye condition.
- **Uncertainty is conditional.** Participant bootstrap procedures keep dependent states and masks together, but condition on the fitted models and fixed masks. They omit model-refitting uncertainty and uncertainty over real electrode-failure distributions. Omission-audit intervals are pointwise and unadjusted for multiple comparisons; EO positive counts are small (24 in R8 and 16 in R9).
- **Failed targets remain failed.** R11's targeted robustness superiority rule and R8's spatial-gate superiority test failed. The 4% selective-risk and 5% EO-alert objectives were empirical targets and did not reliably transfer. Comparable observed spatial/nonspatial performance is not equivalence.
- **Not every proposed endpoint has an executed result.** The recovered original R11 proposal included a 24-mask spatial-patch secondary comparison. Recovered R11 execution records contain random-loss evaluations and the later targeted-deletion audit, but no executed spatial-patch result. R8/R9 spatial experiments do not substitute for that missing R11 endpoint.
- **Coverage is part of the result.** Abstention or qualification can lower reported risk without repairing the base prediction. Some fixed spatial masks yielded no definitive reports. Reduced silent omissions can also accompany more unavailable assessments.
- **Novelty is bounded.** Schur complements, maximum monotonicity, tolerance calibration and logistic regression are established tools. The contribution is the linked construction and audit of their failure modes and reporting consequences, not a new general conformal theorem or superiority over all EEG models.

**Evidence:** manuscript §§2–5; Supplement S1 §§1–10; original development ledger and frozen policies; separate omission audit §8.

## What reproducibility does and does not establish

Aggregate-table checks verify arithmetic against included outputs. A frozen-feature replay additionally verifies decisions and selected aggregates from retained features and policies. A raw-EEG rerun also requires source access, exact extraction inputs, an adequate environment and validation against those saved features. These are separate levels and should be reported separately.

Computational checks performed with AI assistance are not independent human review. Successful hash checks establish matching bytes, not clinical validity or an external timestamp. Source datasets retain their own terms and attribution requirements; a repository's code licence does not override them. The archived declaration reports no new ethics approval or exemption determination for this secondary analysis; none should be invented during repository preparation.

Preserved historical files may contain statements about the absence of a public repository at their original preparation date. Current access and reproducibility status belong in the repository's present README and release record; preserve the historical statements as part of the audit trail.
