# Study 2: Independent Release-9 validation — prespecified analysis plan before subject data access

Dataset: Healthy Brain Network (HBN) EEG Release 9, NEMAR on005514 v1.0.0. Metadata-only preparation identified 269 RestingState subject IDs with zero ID overlap with R10 or R11. Index SHA-256: `d061b4b93371418e332d140f81b2cbb27e6a2de3d7af10b3f118f39a9c7c007f`. No R9 EEG/event/feature data read at protocol creation.

**Hard gate:** create a separate write-once `STUDY2_FROZEN_BEFORE_R9.json` using R10 only, log SHA-256, methods, model, normalizers, channel ranking, thresholds, coefficients, seeds and candidate grid. No R9 EEG data may be accessed before freeze success and SHA recorded. Do not change any Study-1 scientific artifacts. If no R9 usable recordings pass the unchanged extraction, report honestly; do not adjust extraction based on R9 outcomes.

The R9 source is a cohort/recording-site domain test, not a clinical diagnostic validation. Reuse exactly the original per-pair alpha log-power, source/event parsing and QC from `stream_extract_r10.py`. For each of the 269 manifest subjects, save a provenance-tagged derived feature JSON or explicit failure record. Check complete accounting. Same standard GSN-HydroCel-129 montage, 64 disjoint paired features; do not select electrodes based on R9.

### Fixed evaluation

- Primary: **30% of 128 electrodes uniformly erased**, exactly 100 independently seeded masks shared by both methods. Outcome: fraction of decision disagreements with pre-deletion fixed selected-12 EEG alert reference conditional on REPORT, with corresponding fraction of cases receiving REPORT. Compare hybrid versus eligible-baseline on the **same subject-mask-state rows**.
- Secondary: spatial angular-cap deletion of 30% of electrodes, then 0%, 15% and 45% deletion under random and spatial patterns. Report baseline and hybrid selective reference-discordance, reported coverage, qualified coverage and abstentions. Evaluate exact-certified REPORT-only variant separately.
- Additional: unconditional EO alert rate and EC detection rate, EO/EC state-specific report actions, receiver decision quality, subgroup results only if metadata supports unambiguous grouping and group sizes permit.
- Primary uncertainty: 2,000 paired bootstrap replicates resampling independent subjects as clusters. Mask repetitions and EO/EC measurements are dependent *within* subjects and must never count as new independent observations. Report bootstrap 95% intervals and actual effect sizes, without blanket significance claims.
- No R9 hyperparameter fitting, channel reselection, calibration updates, threshold tuning or post-hoc pattern changes. Any code execution correction must fix implementation only and be logged.
- A masked positive above frozen q is exactly invariant under restoring deleted selected pairs, conditional on immutable pair statistic and original QC. A masked negative with any erased usable pair is not certified absent further assumptions. Hence never confuse stability with truth.
- Separate simulated mask coverage from feature QC exclusion. Show denominators and all exclusion reasons.
- Scientific endpoints are EO/EC physiological surrogate comparisons, NOT psychiatric diagnosis, clinical utility, patient outcome or medical-device verification.

### Interpreting results
A meaningful result must improve *risk–coverage*, or demonstrate useful danger detection/abstention under spatial failures, not just reduce discordance by discarding most assessments. Require explicit reporting of false-alert cost and EC detection sacrifice. The hypothesis may fail. If independent benefit is small or absent, report it as such.
