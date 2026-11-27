# HBN EEG missing-channel research — independent Release 11 evaluation
**Status:** Fixed held-out evaluation complete, 2026-11-12 UTC. Research protocol HBN-MCWS-R10R11-v1-2026-11-12 preserved.

## Provenance and freeze
- R10 development dataset: on005515 v1.0.0, 479 candidate subjects, 474 saved records. Split: train 284, calibration 190.
- Frozen R10 artifact: `hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json`, SHA-256 `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`.
- R11 held-out data: on005516 v1.0.0, 283 manifest subjects with no subject-ID overlap with R10; 274 validated feature files, 9 documented exclusions. All 283 manifest entries reconciled by validation script.
- Extraction completed by resumed run `692b51ad-2ed5-4365-9a46-1d0d896a4efd` (after earlier preempted run `db511913-e5b3-4c69-97ab-a6f1b69297b1`).
- Independent validation notebook `b7cc4fafcd9147afb4583adc2764d7dc`, run `3804c39b-445e-4085-a886-f827d6e1c1c4`: **success**; evaluation script `r11_validate_frozen.py`.
- Machine: existing resource profile; no scientific refitting, reselection or threshold recalibration using R11.
- Threshold (both methods): **2.425273240171972**, frozen from R10. Comparisons use the same seeded deletion masks (`261114`). Subject-cluster bootstrap uses seed `261115`, 2,000 replicates.

## Fixed independent results
The endpoint is EEG eyes-closed (EC) positive alert/detection against an eyes-open (EO) false-alert measure based on a standardized EEG feature, **not detection of psychiatric disease**. Erasures are random simulated deletions of the 128 electrode channels, with 100 masks at each nonzero deletion level; a case requires at least 4 usable selected pairs to be covered. Detection rates include cases without coverage as nondetections.

| Random channels erased | EC detection random (%) | EC detection certificate-aware (%) | Difference (certificate minus random), percentage points | Subject-bootstrap 95% CI (pp) | Coverage random / certificate (%) | EO false alerts random / certificate (%) |
|---|---:|---:|---:|---|---|---|
| 0% | 35.401 | 35.766 | +0.365 | [0.000, 1.095] | 100.000 / 100.000 | 4.015 / 4.380 |
| 15% | 30.759 | 31.029 | +0.270 | [-0.029, 0.832] | 99.916 / 99.920 | 3.274 / 3.544 |
| **30% (prespecified primary)** | **21.726** | **22.029** | **+0.303** | **[0.004, 0.741]** | **89.478 / 89.434** | **2.288 / 2.482** |
| 45% | 8.420 | 7.763 | -0.657 | [-0.865, -0.456] | 38.960 / 34.828 | 0.916 / 0.894 |

At the prespecified 30% deletion, EC detection conditional on assessment coverage was 24.281% (random) versus 24.632% (certificate-aware). The certificate-aware gain of 0.303 pp is extremely small and its paired bootstrap interval barely excludes zero; it is accompanied by a 0.194 pp higher EO false-alert rate and 0.044 pp lower assessment coverage. **Do not claim broad superiority**. At 45% deletion the certificate-aware method is **inferior** by 0.657 pp with lower coverage. Baseline/no-erasure differences also exist, so this study cannot attribute the small primary gain specifically to deletion robustness.

## Methodological interpretation and limits
1. The R11 result is an independent, subject-disjoint *release-level* test within the HBN ecosystem. It is not independent-site, independent-device, or clinical deployment validation.
2. The physiological EC-versus-EO endpoint is a surrogate. No psychiatric diagnosis, clinical treatment effectiveness, patient outcome, or medical-device performance claim is established.
3. Subject bootstrap resamples individuals, not deletion masks. Thus its intervals reflect participant sampling conditional on these fixed simulated mask sets; they do not independently quantify uncertainty over all possible missing-channel patterns.
4. The tests concern **random 30% deletion**, not worst-case adversarial 30% electrode deletion. No worst-case 30% certificate is established. In the R10 descriptive diagnostics, 3-electrode certification covered 5/190 (random policy) versus 7/190 (certificate policy): limited reach.
5. Nine R11 subjects failed the unchanged extraction/QC rules and were excluded. Results are conditional on extraction success; exclusion bias remains possible.
6. Both frozen methods select 12 disjoint electrode pairs, 11 shared; their modest differences are unsurprising. The study compares frozen policies at a common operating threshold, not a fully characterized ROC or matched externally validated clinical operating point.
7. The mean detection rate at 30% deletion is only ~22% under this surrogate decision rule; a small relative gain does not establish useful absolute sensitivity. With higher deletion, the gain reverses.

## Conclusion
**Narrow affirmative finding:** The certificate-aware selection has a +0.303 percentage-point EC alert/detection advantage in the prespecified 30%-random-erasure independent R11 condition, paired subject-bootstrap 95% CI +0.004 to +0.741 points.

**Broader finding:** There is no general evidence that certificate-aware optimization consistently outperforms random-dropout optimization: its coverage is virtually identical at 30%, EO false alerts are higher, and it loses at 45%. Worst-case certification and clinical relevance are not established. This is a completed, reproducible evaluation, but not sufficient evidence for a broad clinical or robustness-superiority claim.

**Files:** `hbn_r11_stream/independent_validation_results.json` (canonical machine-readable results), `r11_validate_frozen.py` (locked evaluator), `hbn_r10_stream/r10_development_diagnostics.json` (nonindependent internal descriptive contrast). Original R10 frozen artifact is unchanged.

**Validation note:** No post-hoc tuning, refitting, threshold changes, or alternative model selection occurred on R11.
