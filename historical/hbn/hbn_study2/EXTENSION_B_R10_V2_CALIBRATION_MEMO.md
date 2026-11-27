# Study 2 Extension B — R10 comparator development V2 (exploratory; 13 Nov 2026)

**Run:** `b4620755-677a-4d1e-9228-bad57300aa6d` — SUCCESS.
**Dataset used for new fitted model:** R10 training subset, 321 participants. R10 internal calibration: 153 participants. **R8 EEG not accessed; R9 and R11 subject data not used.**

Methodological repair before any prospective freeze: the nonspatial logistic challenger was refit with **exactly the original model's R10 training masks** (7 repeats, seed 261401); reconstruction of the full original model's risk coefficients/intercept was tested and passed. Calibration of report thresholds used 35 independent R10 masks (seed 261704) and **report coverage only**, not mismatch labels, with threshold choices stratified by deletion pattern. The frozen original hybrid policy remained unchanged.

At 30% electrode loss, R10 calibration descriptive results:

| Pattern | Original spatial hybrid REPORT coverage | Original spatial hybrid mismatch among REPORT | Nonspatial ablation REPORT coverage | Nonspatial mismatch among REPORT | Margin-only REPORT mismatch | Random REPORT mismatch |
|---|---:|---:|---:|---:|---:|---:|
| Random | 86.134% | 2.255% | 86.144% | 2.276% | 2.602% | 3.415% |
| Spatial cap | 69.178% | 1.336% | 69.178% | 1.350% | 1.512% | 1.701% |

The spatial full model's risk ranking was only **0.021 percentage points** better than nonspatial at random loss and **0.014 percentage points** at spatial-cap loss in this R10 calibration comparison. These differences are tiny, potentially unstable and not independent external findings. It is entirely possible the R8 external comparison will be null or reversed; this must be allowed without retuning.

The primary R8 test will compare spatial full vs nonspatial at observed coverage within ±1.0 percentage point and use two-sided 97.5% subject-bootstrap risk-difference intervals for each co-primary pattern. Other baselines are secondary. A full EO alert, risk control, calibration and spatial-mask heterogeneity report is also required.

**Development result SHA-256:** `fb60852b26b0916fb77c8471e75034cf40d2ccd059ee2fb1f01f44f1030904e2`.
**Immutable Study 1 SHA-256:** `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`.
**Immutable original Study 2 SHA-256:** `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af`.

The analysis remains surrogate EEG decision-stability research, not clinical diagnosis or proof of patient safety.
