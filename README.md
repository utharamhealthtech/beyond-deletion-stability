# Beyond Deletion Stability

> **Current public release:** The code, manuscripts and documentation are available. Prepared participant-level data and fitted artifacts are pending explicit release confirmation. This public checkout therefore cannot yet run the full reproduction suite; the validation receipts describe the completed local package. See [public data scope and provenance checks](docs/PUBLIC_DATA_SCOPE.md).

## A Multi-Cohort Audit of EEG Alerting and Selective Reporting

**Abhijith Sunil · MetroMind, Kochi, India**  
Author manuscript: **21 November 2026** · Reproducibility package prepared: **27 November 2026**

This repository contains the actual analysis code, prepared EEG-derived inputs,
frozen models, original plans and amendments behind the paper. Its replay scripts
recompute the numerical results and compare them with the preserved outputs.
The public-data cohorts are Dortmund, LEMON and the Healthy Brain Network (HBN).

**Start here:** [Paper](paper/Unified_EEG_Submission_Manuscript.pdf) ·
[Supplement](paper/Unified_EEG_Supplement_S1.pdf) ·
[Reproduction guide](docs/REPRODUCING_RESULTS.md) ·
[Claims and evidence](docs/CLAIMS_AND_EVIDENCE.md) ·
[Protocol history](docs/PROTOCOL_CHRONOLOGY_AND_AMENDMENTS.md)

## What the study asks

When electrodes are lost, a reference score can change, an existing alert can
disappear, and a reporting rule can improve agreement by issuing fewer definitive
reports. These are different reliability questions. We evaluate a repair for
zero-filled covariance scoring, fixed-support EEG alerts, and a three-way
REPORT / QUALIFY / ABSTAIN policy. The independent tests include mixed and
negative findings; those results are retained here.

![Archived risk–coverage results](paper/figures/risk_coverage.png)

## Reproduce the results

Use **Python 3.12** in a virtual environment. After cloning or downloading this
repository, run from its root:

```bash
python -m pip install -r requirements-lock.txt
python reproduce.py --suite all
```

The calculation is offline after installing dependencies. It needs no account,
API key, Deepnote access or raw EEG download. New outputs go to a timestamped
folder under `reproduced/`; original files are checked before and after the run.
A numerical mismatch causes a nonzero exit and a failed JSON report.

Use `python reproduce.py --suite main` for the current paper's spectral and HBN
evaluation results. The `omission` and `mcws` suites are also available separately.
The `all` command includes both and preserves their design labels.

### What is checked

| Analysis | Checks against the archived evidence |
| --- | --- |
| Dortmund / LEMON | All **36** main-table rates, **14** canonical tables, participant-level outputs, score arrays, masks, flags and confidence intervals |
| HBN R9 | **243** numerical fields from the original frozen evaluator |
| HBN R8 | **1,982** numerical fields from the original frozen evaluator |
| HBN R11 | **108** original numerical fields and **11** targeted-audit values; both strategies retain **12/274** detections under the targeted-three-deletion endpoint |
| Supplemental MCWS development | **16** displayed supplementary rates, variance-floor sensitivity, exact-deletion results and the original mathematical checks |
| Later alert-omission extension | **849,814** state/mask/policy rows, **42** condition groups and **10,000** participant-bootstrap resamples; a separate implementation checks all **1,008** omission-count cells |

A [fresh-environment run](validation/CLEAN_ENVIRONMENT_REPLAY.json) passed all six
steps on 27 November 2026 in **52.6 seconds** on the preparation machine (runtime
will vary). Detailed receipts are in [`validation/`](validation/). The GitHub workflow
repeats the calculations on a clean runner; its status must be read from the
actual Actions run, not inferred from this README. Timestamps and documented
floating-point tolerances are treated separately from scientific outcomes.

## Included evidence

| Folder | Contents |
| --- | --- |
| `paper/` | Preserved author manuscript, supplement, source and figure |
| `historical/spectral/` | Dortmund/LEMON prepared references, original scoring programs, results, source provenance, plans and amendments |
| `historical/hbn/` | Frozen HBN source, models, masks/geometry, results, exclusions and **1,234** prepared feature records: R8 221, R9 265, R10 474 and R11 274 |
| `historical/hbn_proposal/` | Original locked HBN protocol and prototype, preserved as a historical proposal |
| `historical/mcws/` | Complete exploratory MCWS package reported in the supplement |
| `historical/submission/` | Original submission arithmetic and targeted-endpoint audit |
| `extensions/alert_omission/` | Separately labelled retrospective extension, original report, plan and archived estimates |
| `scripts/` | Portable replay wrappers; archived scientific implementations remain unchanged |
| `docs/`, `provenance/`, `validation/` | Interpretation, chronological evidence, byte hashes and observed verification results |

The prepared inputs are EEG-derived features, not hospital clinical records. HBN
records retain the source release's public pseudonymous identifiers to preserve
participant grouping and verify release separation. Repeated masks and eye
states are not additional participants.

## Scientific boundaries

- The verified route starts from **prepared data and frozen fitted artifacts**.
  Raw EEG acquisition/extraction and full R10 model redevelopment were not rerun
  for this release. Original acquisition/development code and provenance are
  provided for inspection.
- The manuscript's alert/disagreement outcomes are model-reference and
  perturbation outcomes. They do not establish clinical diagnostic accuracy or
  reliability under naturally occurring electrode failures.
- The R11 targeted comparison was null and completed post hoc. The proposed
  R11 spatial secondary experiment has no executed output in the recovered
  record. R8/R9 spatial evaluations were executed and reproduced.
- The November 18 omission extension is **not part of the preserved November 21
  manuscript**. It finds that most eligible positive-to-negative omissions still
  become definitive REPORT outputs. Its denominator differs from selective
  disagreement; the repository documents both.
- Internal plan locks and recovered timestamps are historical records, **not
  public preregistration**. Publishing them now does not backdate their public
  availability.

Read [Scientific scope and limitations](docs/SCIENTIFIC_SCOPE_AND_LIMITATIONS.md)
and [Protocol chronology and amendments](docs/PROTOCOL_CHRONOLOGY_AND_AMENDMENTS.md)
for the complete interpretation, including source corrections and timing limits.

## Citation, licensing and reuse

Use [`CITATION.cff`](CITATION.cff), cite the exact repository version/commit, and
cite the original datasets. The paper is identified as an **unpublished author
manuscript**; no acceptance or DOI is asserted.

Original study code and repository documentation use the MIT licence. Prepared
HBN derivatives retain **CC BY-SA 4.0**; other inputs retain their source terms.
See [DATA_LICENSES.md](DATA_LICENSES.md) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The software licence does not
relicense the manuscript or upstream resources.

[Contributions and reproducibility issues](CONTRIBUTING.md) are welcome.
AI assistance in analysis, writing and release preparation is disclosed in
[docs/AI_ASSISTANCE_AND_AUTHORSHIP.md](docs/AI_ASSISTANCE_AND_AUTHORSHIP.md).

