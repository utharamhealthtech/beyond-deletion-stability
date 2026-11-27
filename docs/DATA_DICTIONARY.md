# Prepared-data dictionary

## HBN records

Prepared records are JSON files under the following original paths:

| Folder below `historical/hbn/` | Group | Extracted records |
| --- | --- | ---: |
| `hbn_study2/r8_participants/` | R8 evaluation | 221 |
| `hbn_study2/r9_participants/` | R9 evaluation | 265 |
| `hbn_r10_stream/participants/` | R10 development | 474 |
| `hbn_r11_stream/participants/` | R11 evaluation | 274 |

Each record contains the original pseudonymous source identifier, extraction/QC
information, and 64 fixed disjoint bipolar-pair alpha features for the eyes-open
and eyes-closed states. Frozen policies select 12 of these pairs. Exact field
names and null handling are preserved in the original extraction and loading
code; no schema conversion was applied to the released records.

A missing/null feature is not a physiological zero. The original native QC and
minimum-available-pair eligibility rules remain in force. Both eye states belong
to the same participant. The source's pseudonymous identifiers preserve that
relationship through masks, policies and participant-level bootstrap resampling.

R8 has 220 native-eligible selected-pair recordings per state despite 221
extracted records. R9 has 265 per state. Acquisition failures and native feature
ineligibility are separate reasons for not contributing to a denominator; consult
the original failure records and `cohort_accounting.json`.

## Spectral references

`historical/spectral/aimh_missing_channels/inputs/dortmund_reference.npz` and
`historical/spectral/aimh_external/data/lemon_fitted_reference.npz` contain the
fitted reference quantities, fixed split identifiers, standardized residual
features and availability masks used by the scoring evaluators. The loading
code names each array and its dimensions. They are read with `allow_pickle=False`.

The cohorts use three features per channel: aperiodic exponent, aperiodic offset
and alpha power in the original documented scale. Dortmund has 561 retained
participants split 180/199/182; LEMON has 198 split 60/79/59. The split counts are
training/calibration/evaluation, not separate source cohorts.

The MCWS package contains its own frozen residual/mask bundles with provenance
back to these spectral references. It uses the same underlying participants;
including those bundles does not increase sample size.

## Result tables

Each archived analysis retains its original column names. Before comparing
tables, establish the cohort, state, mechanism, amount erased, reporting policy,
eligibility definition and denominator. A percentage of all reference-positive
masked evaluations differs from a percentage of definitive reports.

The [claims matrix](CLAIMS_AND_EVIDENCE.md) documents the relevant denominators.
For omission outputs, `counts_by_condition.csv` contains mutually exclusive
fates and `metrics_by_condition.csv` contains ratio definitions and intervals.
Undefined zero-denominator fractions remain undefined, not zero.
