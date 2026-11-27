# Prospective Study 2 Extension B — PROPOSED protocol, not yet frozen, no external EEG accessed

**Prepared:** 13 November 2026. **Status:** methodological design only. Do not claim external preregistration, a frozen extension, or new independent results.

## Why an extension is justified
The original Study 2 policy did show selective surrogate stability on untouched R9, but its conditional risk was estimated on different reporting subsets than the baseline, it missed 4% risk and 5% EO false-alert operational goals, and its predicted negative omission risk underestimated actual R9 risk. These failures must remain part of the main manuscript. R9 is now a *spent* holdout and cannot be retuned then reused to assert external performance.

## Candidate untouched testing source
Candidate: **HBN EEG Release 8 on005512 v1.0.0**, NEMAR DOI https://doi.org/10.82901/nemar.on005512. NEMAR catalog reports 257 participants and a RestingState paradigm; **resting-state count and participant-ID disjointness are not yet verified**. Access only the metadata index and participant identifiers for readiness, not EEG/event/feature data. Compare identifiers against already-used R9/R10/R11 subject IDs; if overlap exists exclude overlaps *using a prespecified rule*, and document before any EEG test. Freeze ALL extension code, thresholds, mask seeds, comparator definitions, and target metrics before first R8 subject EEG access.

## Methodological objective
Does an explicitly spatial, reliability-aware EEG triage policy obtain **lower surrogate discordance at the SAME REPORT coverage** than stronger, conventional selective baselines? Can its negative-risk probabilities and EO alert fraction retain their intended targets across releases?

## Development and comparators (R10 ONLY; any R9 examination is descriptive history)
1. Eligible-all reference rule with no selective abstention. Primary comparator to interpret absolute risk, not matched coverage.
2. Randomly selected eligible reports at coverage matched to the proposed method, with random selection fixed by external-test seed, no outcome access.
3. Confidence/margin-only gating using observed maximum and missing fraction, trained/calibrated only on R10 with a frozen candidate grid.
4. Full reliability-aware gating using spatial lost-pair midpoint concentration, trained/calibrated only on R10.
5. Spatial-feature ablation of (4), identical training/calibration and budget.
6. Exact-positive/complete-pairs stability-only conservative rule; its coverage will not generally match.
7. If sample size supports it, a subject-cluster selective-risk bound as an additional *exploratory* conservative rule. Report vacuity; do not assert 4% finite-sample control if the bound is vacuous.

**Matched-coverage analysis:** Determine target REPORT coverage on R10 calibration, separately for 30% random and spatial-cap masks, and freeze thresholds. On the untouched R8 test, report actually achieved coverage and compare risk at both actual coverage and interpolated fixed target coverage using predeclared non-outcome ranking. Do not choose test thresholds to hit desired R8 coverage post hoc. A strict statement of comparable coverage requires reporting any deviations from target coverage.

## Evaluation and uncertainty
Primary: deletion of 30% of 128 electrodes; 100 prespecified masks per subject, shared across methods; random and angular-cap spatial deletion treated as two co-primary contexts. Same fixed-pair surrogate reference and original QC. Predeclare mask seed before R8 access, separate from any previously used. At each context report: surrogate discordance conditional on REPORT; REPORT coverage; QUALIFY and ABSTAIN; total issued disagreements per originally eligible attempt; EO alert fraction; EC positive fraction; calibration of available negative cases. Subject-level paired bootstrap 2,000 replicates; the unit is the person, not the state-mask row. Prefer confidence intervals for both difference in risks AND coverage difference, and be explicit that post-hoc subgroup exploration is not confirmatory. A formal superiority criterion requires predeclared acceptable coverage difference (e.g. ±1 percentage point), so an apparent risk improvement cannot be bought merely through much greater abstention.

Secondary: deletion 0%, 15%, 45%; observed native QC failures separated from simulated loss; spatial cap centers; worst-group and mean risk; calibration Brier/ECE with 10 predefined bins; EO false-alert fraction; stability-only theorem remains mathematical, not validated safety. If metadata allows, preregister broad age/site strata with minimum independent participant thresholds; do not make claims from tiny subgroups.

## Preserve firewalls
- Study 1 SHA-256 **f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a**.
- Original Study 2 freeze SHA-256 **788da5347428c64c04cd68e0647a2c790ca882cb4fd701523598035bea5e7af**.
- Do NOT alter the two frozen assets, R9 primary result or original report. Extension scientific code and frozen outputs must have new paths/IDs and versioned SHA manifests.
- The current R9 primary evidence is complete. A new R8 held-out test is only independent if extension definitions are frozen before access and previously selected by metadata only.
- No clinical endpoint is provided by a same-recording surrogate. Any clinical accuracy paper requires adjudicated diagnostic/outcome data; absence cannot be solved through statistics alone.

## Stop/go
Before launching EEG acquisition: (i) metadata-only nonoverlap and resting-state eligibility confirmed, (ii) method/comparators frozen, (iii) all R10 exploratory analyses finished without R9 tuning, (iv) run plan and fixed masks reviewed, (v) separate audit trail records untouched state. If any criterion fails, do not call the external test independent.
