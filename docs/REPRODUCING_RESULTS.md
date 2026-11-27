# Reproducing the reported results

## Entry point and complete archive

The Git checkout contains the launcher, manuscripts, documentation and selected
source code. All frozen participant inputs, models, protocols, configuration
JSON files, archived outputs and original scientific scripts are preserved in
the **complete v1.0.0 release archive**. The launcher verifies this versioned
snapshot and delegates to its unchanged original reproduction runner.

From the repository root, using Python 3.12:

```bash
python -m pip install -r requirements-lock.txt
python reproduce.py --suite all
```

On first use this command downloads:

[Beyond_Deletion_Stability_Reproducibility_v1.0.0.zip](https://github.com/utharamhealthtech/beyond-deletion-stability/releases/download/v1.0.0/Beyond_Deletion_Stability_Reproducibility_v1.0.0.zip)

| Archive property | Pinned value |
| --- | --- |
| Release | `v1.0.0` |
| Exact size | `41,596,024` bytes |
| SHA-256 | `29f8cb75d97fb7033c38105568f0a5fcd00e715ac6f578aa2975b543d950770f` |
| Files | `1,645`, including the integrity manifest |
| Manifest entries | `1,644` |

The downloaded ZIP is cached under `reproduction_bundle/cache/`. Its complete
tree is extracted to `reproduction_bundle/beyond-deletion-stability/`, outside
tracked Git files. The launcher checks the exact archive bytes, validates
extraction paths and entry types, and verifies the manifest and all listed file
hashes. An existing extracted bundle is verified before reuse; a modified bundle
is rejected rather than overwritten. The numerical suite also checks its
original files before and after running.

The initial archive fetch needs internet access. Reusing a verified local bundle
or cache requires no network. To supply the exact ZIP yourself, use the public
checkout's launcher:

```bash
python reproduce.py --archive /path/to/Beyond_Deletion_Stability_Reproducibility_v1.0.0.zip --suite all
```

This option works offline once the Python dependencies are installed. The same
size, SHA-256 and extraction checks apply to a supplied archive. `--help` does not
download anything. A relative `--archive` path is resolved from the directory
where the command is invoked.

`--archive` is an option of the public checkout's launcher. If invoking the
preserved runner directly from the archive root, use
`python -B reproduce.py --suite all --output /path/to/new-output-directory`.
Choose an output directory outside the extracted tree and keep `-B` to prevent
Python bytecode files from changing the pinned inventory.

Use a dedicated virtual environment. On Linux/macOS, create one with
`python -m venv .venv` and activate it with `source .venv/bin/activate`.
On Windows PowerShell, use `.venv\Scripts\Activate.ps1` after creating it.
The verified platform is Linux with Python 3.12.14. Other platforms are not
claimed to have been tested by this release.

`requirements-lock.txt` pins the complete dependency set used for the clean
replay. `requirements.txt` identifies the direct numerical dependencies.
`requirements-reports.txt` additionally supplies the optional Word-report
dependency; report editing is not required for numerical reproduction.

The original development environment was not fully locked. In particular, its
MNE requirement was a range. The present MNE 1.11.0 geometry was checked against
the recovered normalized-coordinate hash and reconciled with the archived
evaluation results. This is a tested reproduction environment, not a retroactive
claim that the original environment had identical package versions.

## Available suites

| Command | Scientific scope |
| --- | --- |
| `python reproduce.py --suite main` | Original Dortmund/LEMON scoring evaluation, HBN R8/R9/R11 evaluation, R11 targeted audit and paper arithmetic |
| `python reproduce.py --suite omission` | Later retrospective omission estimands, participant-bootstrap intervals and independent implementation |
| `python reproduce.py --suite mcws` | Supplemental exploratory MCWS development and exact-deletion checks |
| `python reproduce.py --suite all` | All of the above, without merging their scientific status |

With the public launcher, outputs are written to the checkout's
`reproduced/<UTC timestamp>_<suite>/`. The optional `--output PATH` selects a new
directory; relative paths are resolved against the checkout root. An existing
output directory is refused so that a run cannot silently overwrite an earlier
receipt. Archived inputs are
protected by file hashes and are never used as output directories.

The top-level `REPRODUCTION_REPORT.json` records package versions, commands,
durations, status and log paths. Component reports contain the actual
comparisons. A failure stops the suite, preserves the logs and returns a nonzero
exit code. Investigate the mismatch rather than changing expected values to
obtain a pass.

## Where results come from

The paths below are relative to the **extracted archive root** at
`reproduction_bundle/beyond-deletion-stability/`. That root contains the complete
scientific snapshot; the smaller Git tree does not need to duplicate every data
or configuration file. Its original README and audit records remain unchanged.
The current document describes the public launcher's download and delegation
steps in addition to that preserved numerical workflow.

### Dortmund and LEMON

`scripts/reproduce_spectral.py` executes the original `run_repair.py` programs
with explicit paths to prepared reference arrays and frozen configurations.
Reference regressions and covariance fits are not changed. The original
calibration order statistics, including the specified matched-mechanism
thresholds, are recomputed from the preserved calibration observations.

The wrapper compares new scores, masks, flags, participant outcomes, 14 tables
and all 36 rounded main-table entries against the archived evidence. Confidence
intervals are regenerated by the original algorithm. It does not manufacture
the new output by copying the expected table.

### HBN R8 and R9

`scripts/replay_hbn.py` copies the original source into a temporary directory,
executes the original evaluators and compares every non-timestamp result field.
R9 uses its frozen spatial hybrid. R8 compares that model with the frozen
nonspatial gate. Reproduction does not make these previously used releases new
holdouts.

R8's historical evaluator referred to an obsolete protocol filename. The wrapper
applies the already recorded, identical-byte V2 protocol alias only in the
temporary copy. The original draft and V2 files both remain unchanged in the
complete archive. This adapter and its hash are written into the replay report.

### HBN R11

`scripts/reproduce_r11.py` executes the original random-loss evaluation and then
the preserved targeted-three-deletion audit. It compares the original numeric
fields plus the targeted counts, paired interval, bootstrap settings and
discordant-participant counts. The targeted endpoint remains post hoc.

The original proposal also specified a spatial secondary analysis. No executed
R11 spatial output was found in the recovered records. The runner does not
invent or silently perform that missing experiment. See the protocol chronology
for the difference between proposed and executed masks/bootstrap settings.

### Alert-omission extension

`scripts/reproduce_omission.py` stages the 550 source files listed in the original
omission manifest, plus the manifest itself (551 staged files). This preserves
its strict manifest even though the archive also contains R10/R11 records. It
then runs the unchanged
analysis and a separately implemented verifier.

The engine checks frozen model/source hashes, reconstructs the original RNG
order, reconciles historical outputs, and calculates 10,000 participant-cluster
bootstrap resamples. The independent verifier checks original metrics and every
omission-count cell. The original report and archived estimates remain under
`extensions/alert_omission/`; the current paper is not silently rewritten.

New outputs are under `omission/main/` and `omission/independent/` within the
selected run folder. The large row-level table is regenerated there rather than
duplicated in the release.

### MCWS development

`scripts/reproduce_mcws.py` runs the original exploratory programs in a temporary
copy and compares every archived table and primary boolean/mask array. It
checks Supplement Table 3, variance-floor sensitivity, exact deletion robustness
and the original small-instance mathematical verifier. Candidate selection was
developmental; these replay checks do not remove that selection history.

## Numerical tolerance and integrity

Each wrapper states its tolerances in code or its JSON report. Integer counts,
categorical decisions and masks must match exactly. Tiny floating-point
differences are allowed only by explicit tolerances; timestamps are excluded
from scientific equality. Preparation checks observed exact spectral arrays and
R9/R11 values, with only rounding-scale R8/omission differences.

After the bundle has been extracted, run `python scripts/verify_integrity.py`
from the public checkout to verify it without rerunning the calculations. This
check does not download a missing bundle. The manifest excludes generated runs
and the manifest itself. SHA-256 checks identify byte changes; they do not prove
independent historical timestamping,
preregistration, source-study consent or clinical validity.

## Deeper reproduction

Prepared-data replay is the verified route. Original acquisition, extraction,
reference-fitting and model-development source is retained with versioned source
identifiers. Those stages can require substantial upstream downloads, additional
dependencies and scrutiny of the historical plans. They were not freshly rerun
end to end for this repository release.

The retained LEMON mean-PSD/features and Dortmund derived arrays in the complete
archive support deeper inspection without pretending that raw EEG is bundled.
Raw EEG must be obtained
from the original licensed sources. Do not substitute current upstream versions,
different participant selection, new masks or refitted thresholds and describe
the resulting analysis as a reproduction of this frozen paper.

