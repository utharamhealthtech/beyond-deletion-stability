# Independent frozen replay and uncertainty audit

Status: **PASS**. This review uses no fitted model, raw EEG extraction, archived script execution, or main-analysis function import. It independently reconstructs the frozen masks, transforms the stored selected-pair features, applies the frozen decision policies in log-odds space, and sums participant outcomes.

## Count and provenance checks

- All 42 cohort/state/policy/condition groups and 1,008 integer count cells match the main analysis exactly.
- All 315 checked historical metric cells match, and 200 retained historical spatial masks reproduce all 1,000 checked mask-level fields.
- Immutable source hashes, participant manifest accounting, native eligibility and positivity denominators, the five-way positive partition, zero-loss controls, and risk-score numerical stability all pass.
- The final main count CSV SHA-256 is `811f60f5ccb1912f56a679d90871e4a98e54acc8c7ddb294d2624b1a030b0eac`.

## Targeted bootstrap check

Participant indices were drawn directly and participant counts gathered and summed, independently of the main engine’s multiplicity-weight matrix. The counts were accumulated by this independent mask replay, not read from main participant outputs. Sampling retains all 221 loaded R8 participants (including the participant with no selected-pair eligible state) and all 265 R9 participants. The seeds are 20261118 and 20261119 respectively, with 10,000 resamples each. The same draw is reused across both states and policies. Percentile endpoints are calculated by direct linear interpolation of sorted finite replicate ratios.

All 28 requested metric/control intervals and four paired policy intervals match the main results. The six zero-loss interception controls have denominator zero and remain undefined in all 60,000 relevant replicates; no zero substitution occurs. At the checked 30% loss conditions all 10,000 replicates are defined.

### Original hybrid at 30% random loss

All values below are percentages, with pointwise participant-bootstrap 95% intervals. Silent/P means negative REPORT omissions divided by native positive cases. Interception/O means withheld eligible omissions divided by all eligible omissions. Gate cost/reference means eligible cases withheld by the gate divided by native reference-eligible cases.

| Cohort | State | Quantity | Estimate | 95% interval |
|---|---|---|---:|---:|
| R8 | EO | Silent/P | 27.5417% | 21.2915% to 33.5000% |
| R8 | EO | Interception/O | 9.5759% | 4.2132% to 16.2976% |
| R8 | EO | Gate cost/reference | 1.6091% | 1.0183% to 2.2896% |
| R8 | EC | Silent/P | 14.1250% | 10.9901% to 17.4024% |
| R8 | EC | Interception/O | 25.7800% | 20.0801% to 32.2769% |
| R8 | EC | Gate cost/reference | 4.3000% | 3.2694% to 5.4455% |
| R9 | EO | Silent/P | 20.2500% | 11.9412% to 28.8892% |
| R9 | EO | Interception/O | 21.5496% | 11.4606% to 34.8455% |
| R9 | EO | Gate cost/reference | 1.3057% | 0.8453% to 1.7925% |
| R9 | EC | Silent/P | 15.7300% | 12.7222% to 18.8500% |
| R9 | EC | Interception/O | 22.8922% | 18.1243% to 28.0559% |
| R9 | EC | Gate cost/reference | 3.5623% | 2.8150% to 4.3699% |

### R8 paired spatial-minus-nonspatial difference in silent/P

| State | Loss mechanism | Difference (pp) | 95% interval (pp) |
|---|---|---:|---:|
| EO | random | 0.12500 | -0.35294 to 0.86371 |
| EO | spatial_cap | -0.08333 | -0.37500 to 0.15000 |
| EC | random | 0.25000 | 0.04396 to 0.46429 |
| EC | spatial_cap | 0.02083 | -0.08333 to 0.13265 |

These are descriptive post-hoc, pointwise intervals. The R8 EC random-loss contrast favors the simpler gate by a small amount on this newly defined omission estimand; its interval excludes zero. The other three paired intervals include zero. This does not establish prospective superiority or equivalence, nor does it change the frozen policy or original historical analysis.

## Analytic interpretation check

For the frozen original hybrid, eligible negatives have f ≤ 2/3, b ≥ 0 and c ≤ 1. The frozen coefficient signs give a conservative logit upper bound of 0.9309874753245010, hence risk ≤ 0.7172755798775950 < 0.80. Eligible risk-driven ABSTAIN is therefore unreachable over the admissible feature domain, not merely absent in this sample. Within native reference-eligible states, ABSTAIN coincides with mechanical masked ineligibility. The separate proof note contains the full derivation.

## Scope and limitations

- Bootstrap inference is over people with the original fixed, shared mask set. It does not include uncertainty from independently sampling mask sets, model fitting, policy selection, or new raw-signal feature extraction.
- Native positive EO denominators are small: R8 24, R9 16; the intervals reflect substantial between-person uncertainty.
- The geometry was regenerated under MNE 1.13.2 because the original environment was not version-pinned. Historical aggregate and retained spatial-mask reproduction provide the material compatibility checks; this is not a claim that the old environment was identically reconstructed.
- The new analysis remains post-hoc. Frozen original parameters and preserved historical outcome files do not turn the newly chosen omission endpoints into preregistered hypotheses.

Machine-readable evidence: `audit/independent_omission_verification.json`. Reproducible independent implementation: `verify_omissions.py`.
