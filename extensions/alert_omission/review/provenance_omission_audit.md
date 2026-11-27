# Read-only provenance review for the alert-omission extension

Reviewed 18 November 2026. No remote code was executed, no model was fitted, and no original scientific artifact was modified. This review reads the current submission package, frozen Deepnote scripts/results, and retained notebook histories. The proposed new omission analysis must be labelled post hoc on already-inspected releases.

## Authoritative project and inventories

Deepnote project: `2b66f11d-4cf6-497d-93c0-246c5af0d933`.

The submission package explicitly contains HBN aggregate transcriptions, not the complete participant archive. Its light numerical checks cover 36 spectral rates, tolerance ranks, one binomial interval, and elementary certificates; they do not reconstruct HBN participant-level omission.

Remote inventory contains 265 R9 participant JSON records plus 4 exclusion records and 221 R8 participant records plus 2 exclusions. These reside in:

- `hbn_study2/r9_participants/sub-*.json`
- `hbn_study2/r9_failures/sub-*.json`
- `hbn_study2/r8_participants/sub-*.json`
- `hbn_study2/r8_failures/sub-*.json`

Relevant original artifacts:

| Role | Project-relative path |
|---|---|
| Original Study 1 freeze, embeds pair atlas | hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json |
| Working pair atlas | hbn_r10_stream/atlas.json |
| Reporting policy freeze | hbn_study2/STUDY2_FROZEN_BEFORE_R9.json |
| Common scoring/mask/action functions | hbn_study2/study2_crossfit_v02.py |
| Original R9 evaluation | hbn_study2/evaluate_frozen_r9.py |
| R9 output | hbn_study2/R9_INDEPENDENT_EVALUATION_RESULTS.json |
| R9 original plan | hbn_study2/RELEASE9_PRE_SPECIFIED_VALIDATION_PLAN.md |
| R9 post-hoc bookkeeping audit | hbn_study2/POST_HOC_REPRODUCIBILITY_AUDIT.json |
| R8 extension freeze | hbn_study2/EXTENSION_B_FROZEN_BEFORE_R8.json |
| Final R8 protocol bound by freeze | hbn_study2/EXTENSION_B_PROTOCOL_V2_PRE_FREEZE.md |
| Superseded protocol still named by evaluator | hbn_study2/EXTENSION_B_PROSPECTIVE_PROTOCOL_DRAFT.md |
| R8 evaluator | hbn_study2/extension_b_evaluate_r8.py |
| R8 technical adapter audit | hbn_study2/EXTENSION_B_R8_EXECUTION_PATH_ADAPTER_AUDIT.json |
| Canonical R8 output | hbn_study2/EXTENSION_B_R8_INDEPENDENT_RESULTS.json |
| Read-only R8 summary | hbn_study2/EXTENSION_B_R8_VERIFIED_SUMMARY.json |
| Original closure record | hbn_study2/FINAL_STUDY2_REPRODUCIBILITY_CLOSURE.json |

## Hash anchors

The first eight values below were independently rehashed from the newly retrieved local bytes during this review. Remaining anchors were read from the original frozen artifact or its retained successful execution output and should also be checked against fetched bytes before analysis.

| Artifact | SHA-256 |
|---|---|
| Study 1 freeze | f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a |
| atlas.json | b855ac90da3a470e44bfdbafd9c9e02e089d8f16108a1bbd6ae0252e54dc5068 |
| Study 2 freeze | 788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af |
| Extension B freeze | d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f |
| Common source study2_crossfit_v02.py | 8aad53a7168649de641e4593189b456f1450e8d69ae10f9aee3a3b6e2219e3e0 |
| R9 evaluator | c9a98637e93932a637577750586991a6b7d5d22ef9146038bc2b25cc80fb18a0 |
| R9 result | 6b51b7a85c12438cad2694d61a2fa9e379136290bd096f784cc90d477728d382 |
| R8 evaluator | b3e15c8ae5813cfe102ef1f736c82d7cca5448acbf49b0d9128f5eae793f1c5a |
| R8 result | 69d1b44537f5ab4195c109283ff57759ba177d61e767ee51b02709589e873c0f |
| R8 verified summary | 8ad1295e9abdc7c9a93e51dd5b08635c8ef8a339f79e17bf004de24a1bfba516 |
| R8 V2 protocol | 71779262d30538d5a5de6bb675d3bf41654e75e85f4acf2628bd40adc2690e08 |
| R8 comparator-development V2 source | ec7d41553a80772a2640a0f2522023a960c30ce4e499ce04f6e6320d11ff98da |
| R8 extractor | 857856b6c2627db9521682a8772558bf5d71cadd00dcab85e64c68644fa5d3e5 |
| R8 comparator-development V2 result | fb60852b26b0916fb77c8471e75034cf40d2ccd059ee2fb1f01f44f1030904e2 |
| R8 manifest file | 3b5600fa04b830d95179879d7d4338dc4044359cc9dd997dc7d04a224fcf1be7 |
| R8 adapter audit | f25a6690d742590312855ea79031ac3bcb54bb1e178bcdb505a45d80b6182a18 |
| R9 supplementary calibration result | 792e86c59b1aa71b6cc85ec7ae40cc37c443b43244db32e8c863582870453f1b |

R8 verified summary and adapter audit were also independently rehashed locally, matching the values above. Atlas is embedded in immutable Study 1; compare its parsed value as well as hashing the working file.

## Frozen policy

Study 2 uses 321 R10 fitting and 153 R10 calibration people, with split salt `S2-FINAL-TRAIN-CAL`. Selected zero-based pair IDs are:

`[59, 15, 44, 10, 6, 38, 34, 11, 14, 55, 33, 25]`

Base threshold: `2.1616389178596007`. Use the exact stored means and SDs, without refitting. Native and masked eligibility require at least four valid selected pairs. The reference is the same recording's native-QC-valid selected-12-pair maximum before simulated erasure, not a diagnosis or clinical truth.

The original risk model has features `[fraction_lost, clipped_margin, interaction, spatial_concentration, fraction_lost_squared]`; coefficients `[4.244582982482399, -2.855281298619743, -0.4027528481085392, 2.2460914332476167, 2.114539157582271]`; intercept `-5.084621127392391`.

Eligible positive calls, and eligible calls with zero selected pairs erased, are mandatory REPORT. Other eligible negatives are REPORT at risk <=0.30, QUALIFY at risk <=0.80, otherwise ABSTAIN. Ineligible calls ABSTAIN.

The four-feature R8 comparator omits spatial concentration. Coefficients are `[4.454622750632292, -2.737973305380206, -0.5851307155447666, 1.809703325899574]`; intercept `-3.2712335458712474`. Its R10-calibrated cutoff is `0.304914919269156` for random masks and `0.2730461486243023` for spatial masks. Other comparator thresholds are frozen in Extension B.

**Action semantics differ:** R8 comparator code assigns every eligible nonreport to QUALIFY; it does not apply the original hybrid's >0.80 risk-based ABSTAIN rule. Therefore differences in QUALIFY versus ABSTAIN across gates do not have identical semantics. Retain separate unavailable and risk-withheld counts.

## Masks and exact replay hazards

- R9 test mask seed 261501, 100 repeats per nonzero condition; participant-bootstrap base seed 261502.
- R8 test mask seed 261801, 100 repeats; random comparison score seed 261806; participant-bootstrap base seed 261807.
- Mask rates are 0, 0.15, 0.30, 0.45 of 128 physical electrodes, hence 0, 19, 38, 58 erased electrodes. These are not pair-loss fractions.
- Iterator order is no loss, then for each rate 0.15/0.30/0.45: 100 random masks followed by 100 spatial-cap masks. Each mask is shared across all participants and both eye states.
- Spatial masks select a uniform electrode centre and remove the nearest k electrodes by spherical similarity. Duplicate centres/masks are possible and must be retained.
- Reconstruct the FULL iterator before filtering 30% conditions. Starting a fresh RNG at 30% does not replay the frozen masks.
- Row order is mask, then EO for every sorted participant, then EC for every participant. R8 jitter is generated for the entire dataframe, so filtering before drawing jitter also changes comparison decisions.
- Atlas stores names/pair indices but not numeric coordinates. Scripts rebuild coordinates from MNE's standard GSN-HydroCel-129 montage; original notebooks allowed `mne>=1.8,<2`, not an exact version. Verify coordinates/masks against original aggregates and preserve generated erasure arrays/hashes in the extension. Do not regenerate pair selection.
- Training masks and calibration masks are distinct. R8 V2 comparator used the original 7 training repeats with seed 261401; comparator calibration used 35 repeats, seed 261704. The superseded V1 used a different training-mask budget and is not the tested model.

## Denominators and omission-specific traps

The common function sets:

`mismatch = (pred != full) & reference_ok & available`

Consequently **mismatch is deliberately false for unavailable rows**. Summing mismatch cannot measure all lost alerts. Filter to native reference-eligible states first, and compute omitted alerts directly from `reference_alert`, `alarm`, `available`, and action.

Reference alert itself is computed from the maximum even when native selected-pair count is below four. Therefore `reference_alert` alone is not an admissible denominator; require `reference_ok`.

Published conditional report risk divides mismatches among REPORT by REPORT count. Baseline conditional risk divides eligible masked mismatches by available count. Coverage divides actions by all native reference-eligible state-mask cases. These are different denominators, and none equals omission among reference-positive cases.

R9 has 265 extracted people and 530 reference-eligible EO/EC states; each nonzero condition has 53,000 reference-eligible state-mask rows. Unmasked alerts: 16/265 EO and 100/265 EC, hence 116 native positive state observations. Those are repeated under masks, not independent participants.

R8 has 221 extracted people but zero-loss EO uses 220 reference-eligible states. Published fractional coverages imply 44,000 reference-eligible rows per condition (440 native state observations), rather than nominal 44,200; confirm exact EC/state counts from participant reconstruction and original full output before final reporting. Do not silently replace the original state eligibility with subject-level eligibility.

All gates share the same binary base predictor and mandatory positive REPORT. Thus **retained positive alerts and total alert loss should be identical across gates at a fixed mask**. The gate can route lost-positive negative calls to definitive negative REPORT, QUALIFY, or ABSTAIN; it cannot recover a physically erased positive alert.

A useful loss decomposition among native reference-positive attempts is: retained positive REPORT; erroneous negative REPORT; qualified; eligible risk-withheld; unavailable. These should exhaust the positive denominator. A second breakdown among suppressed positives may be useful, but must be labelled as a different conditional denominator. Do not call withheld/qualified cases correct predictions.

## Notebook histories and chronology

Each of the six requested notebooks listed exactly one successful run, with no additional history pages. Retained execution snapshot content hashes matched current block hashes in all five snapshots successfully retrieved. The R8 post-hoc summary snapshot retrieval was rate-limited; its current source and successful run metadata were retrieved.

| Stage | Notebook ID | Successful run ID | Completion UTC |
|---|---|---|---|
| R9 policy freeze | eadd5b6c8a094ff084b1356e71f82596 | fb10b6d1-a409-44a7-9daa-513cacdf5c72 | 2026-11-12 18:03:07.683 |
| R9 frozen evaluation | 2e32aebda50146ff93c50e4b31c3b619 | 853a8b38-df55-4266-81e0-18ac691af033 | 2026-11-12 23:12:53.607 |
| R9 immutable bookkeeping | 19091b320cdd4c549cd7906f6012a13e | bf189d54-de2e-4317-a2e6-e0056b3e37cd | 2026-11-13 00:29:45.731 |
| R8 extension freeze | fcf8d87c0aa1463dae9fd930db1f4b37 | fce20998-29b7-4bfa-8466-ab403f3b358c | 2026-11-13 01:54:17.429 |
| R8 adapter/evaluation | b9158eaec1c2464aa229ea9c92c74d5f | a826df1b-1afe-4ee2-8425-4d1af2964ff7 | 2026-11-13 08:45:56.602 |
| R8 post-hoc summary | f80067d4b4934a9dbffc7fc9a5deba20 | b5f237d5-6007-4fcc-9e75-29982c02a8d2 | 2026-11-13 08:47:39.273 |

Study 2 freeze payload timestamp is 12 November 18:03:05.170 UTC. Earliest current R9 participant-file mtime is 18:05:52, after the freeze. R8 extension freeze payload is 13 November 01:54:15.704; earliest current R8 participant-file mtime is 01:56:09. Current mtimes are supporting evidence, not independent immutable access logs or proof that no other access ever occurred.

The original R9 plan makes 30% RANDOM primary and spatial-cap secondary. R8 defines both 30% mechanisms as co-primary. Do not describe the original R9 spatial endpoint as co-primary merely because its output key groups both mechanisms under `primary_30pct`.

The project-list API returned null lastRunAt fields whereas get_notebook and retained run records supplied actual runs. list_notebook_runs returned snapshot notebook identifiers; get_run returned the canonical notebook IDs. Use canonical get_notebook/get_run identities and run IDs rather than treating these metadata discrepancies as duplicate scientific evaluations.

### R8 protocol-path issue

The original evaluator hardcodes `EXTENSION_B_PROSPECTIVE_PROTOCOL_DRAFT.md`, but its freeze binds the final V2 protocol hash. The executed adapter did not edit either scientific file. It created an isolated temporary directory, symlinked original inputs, and mapped the stale pathname to the already-frozen V2 bytes. It checked the evaluator, extractor, development source, manifest and all freeze hashes before execution. It wrote the result with exclusive binary creation, preserving the original result hash. The retained successful snapshot explicitly prints both matching expected/actual V2 hashes and evaluator exit 0. This is a documented post-acquisition execution repair, not new fitting.

A new read-only reconstruction should not run the original evaluator wholesale or repeat this adapter. It should verify frozen source functions and read frozen parameters without their top-level execution or output-writing side effects.

### Timestamp wording caveat

`R9_CALIBRATION_ANALYSIS_PLAN_BEFORE_PRIMARY_RESULTS.md` has current mtime 12 November 23:13:34 UTC, after the main R9 result and successful run completed at approximately 23:12:53. This may refer to preparation before inspecting results, but it cannot establish preparation before result generation. Its title must not be used as evidence of an untouched-data preregistration. The main R9 freeze itself precedes acquisition and is unaffected.

## Limits and required scientific interpretation

R9 and R8 are now spent holdouts. The new alert-omission endpoint is a transparent retrospective extension, not a fresh independent confirmation or a replacement for the originally failed spatial-superiority hypothesis. Do not refit policies, choose new cutoffs, pick favourable masks or repair failed operating targets.

Resample participants as clusters, retaining both eye states and every mask. Intervals condition on the fixed mask draws, fitted parameters, and selected cohort; do not treat 53,000 or 44,000 rows as independent sample sizes. If a new omission denominator is zero in a resample, handle it explicitly rather than silently substituting 1.

The original results remain physiological/same-model-surrogate evidence. Neither a restored positive invariant nor a lower definitive-negative omission fraction establishes clinical correctness.

Saved companion evidence: `notebook_history_readonly_audit.json` contains the retrieved current notebook sources, full run lists, and available retained execution snapshots. No original pipeline was run during this review.

