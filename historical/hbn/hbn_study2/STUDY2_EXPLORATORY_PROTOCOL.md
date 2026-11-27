# Study 2: Reliability-Aware EEG Decisions — exploratory protocol v0.1 (2026-11-12)

## Status and firewall
This is a SEPARATE, exploratory Study 2. Frozen Study 1 Release-10 model SHA-256: `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`. Do not alter it, Study 1 scripts or Study 1 endpoints. Release 11 was viewed before this study was designed: **never designate Release 11 as untouched independent validation of a Study-2-derived rule**.

## Research question
Can an EEG decision layer distinguish `REPORT`, `QUALIFY`, and `ABSTAIN` under missing electrodes while controlling discordance from an unmasked, fixed-channel reference, eyes-open false alerts, and sample-level assessment coverage?

## Estimands and caveats
Primary: selective **reference discordance** P(partial binary assessment differs from complete-selected-12 reference | REPORT) across subject-level simulation of deletion. The reference is a pre-deletion surrogate EEG decision *on the same 12 selected pairs* and is not ground truth disease diagnosis. Secondary: report/qualified/abstain coverage, state-specific EO-positive alerts and EC-positive detection, qualitative alert stability and spatial loss failure curves. "CERTIFICATE" is used ONLY for an exact one-sided implication: an observed above-threshold pair is still present when erased electrodes are restored; hence a positive partial call cannot be changed to negative by restoring *the already chosen* set of pairs. It does NOT imply the EO call is clinically correct or that the method is invariant to signal corruption.

## Leakage protection
For each deterministic outer held-out fold of the 474 R10 records, train 12-pair ranking, EO normalization, EO alert threshold and logistic missingness-risk estimator on its inner training subjects. Use separate inner calibration subjects to choose any reliability threshold and score risk-control bounds; evaluate once on outer subjects. No tuning using outer results, no Study-1 R11 use. All simulations grouped by subject; repeats are NOT independent subjects. Fix seeds and candidate grids in script. This is internal cross-fitted exploratory evidence on previously known R10, **not fresh prospective external validation**.

## Mechanisms
No erasure; 15%, 30%, 45% electrode loss, both independent uniformly random and contiguous angular-cap loss (128-channel GSN-HydroCel geometry). Real missing features retain native QC missingness. Fixed 12 disjoint atlas pairs per training fold.

## Candidate decision policy
Baseline: report every eligible (>=4 paired features) call. Proposed: exact-invariant positive calls REPORT; negative calls assigned logistic estimated risk of contradicting pre-erasure surrogate; low-risk negative calls REPORT when calibrated, intermediate negatives QUALIFY, remaining ABSTAIN. Ineligible calls always ABSTAIN. Evaluate conditional error and coverage, separately quantify EO and EC, and show split-wise bounds. Finite-sample Hoeffding candidate grid bounds are conservative and may be vacuous with small calibration samples; no guarantee will be asserted if vacuous. "QUALIFY" is a flagged preliminary assessment, not a clinical conclusion.

## Essential limitations
EO vs EC is a physiological surrogate, not clinical diagnosis; selected-12 full-reference is not an independent oracle. Random and contiguous deletion do not simulate electrode displacement, nonstationarity, artifacts or all clinical failure modes. The same release has been explored previously; outer-fold results are exploratory out-of-fold estimates only. A *genuinely unexamined* separate release or institution cohort, with method frozen in advance, is required for independent claim and publication-grade validation.

## Related literature
Selective Conformal Risk Control (Xu, Guo, Wei; 2025/2026), Conformal Risk Control (Angelopoulos et al.; 2024), selective prediction/abstention literature. The general idea of selective risk control is NOT claimed as novel. Any novelty must come from precise electrode-missingness-specific guarantees and empirical evidence, not vocabulary.
