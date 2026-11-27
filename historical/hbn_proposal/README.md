# HBN certificate-aware vs random-dropout validation — executed software, not executed HBN trial

Date: **12 November 2026**. This folder contains a **precommitted research protocol, executable pipeline and passing software self-tests**, prepared to evaluate previously developed EEG electrode-loss certificates against conventional random-dropout optimization in previously unexamined **HBN-EEG** signals.

## Current evidence status

| Step | Status | Evidence |
|---|---|---|
| Source selection | VERIFIED | Public NEMAR / OpenNeuro dataset listings, pinned `on005515` and `on005516` v1.0.0 |
| Excluded prior-used datasets | CONFIRMED | Prior research packages use Dortmund, LEMON and PhysioNet EEGMMIDB; HBN not in them |
| Access to new raw EEG files | **BLOCKED** | Environment's public NEMAR file and GitHub download probes failed; this package has **zero HBN EEG samples** |
| Method and evaluation protocol | IMPLEMENTED | `protocol.json`, stable SHA256 in `PROTOCOL_LOCK.sha256` |
| Signal + event extraction implementation | IMPLEMENTED, SYNTHETIC TESTED | `code/extract_hbn.py`; EGI 129 montage, raw pair differences, HBN instructed EO/EC event markers |
| Random-dropout optimizer | IMPLEMENTED, SYNTHETIC TESTED | `code/fit_policies.py` |
| Certificate-aware optimizer | IMPLEMENTED, SYNTHETIC TESTED | same inputs/policy size/calibration; objective rewards four independent suprathreshold edges |
| Exact 3-deletion certificate | CODE VERIFIED | 35 brute-force positive cases, independently of label |
| Release 11 independent evaluation | **NOT PERFORMED** | No original HBN signal data accessible in this session |
| Clinical / Q2 journal claim | **NOT ESTABLISHED** | EO/EC condition discrimination is not a clinical diagnostic evaluation |

**No paper claim of HBN superiority is warranted yet.** The software QA using artificial arrays demonstrated that *the certificate-aware method can perform worse*, underscoring why actual independent validation is necessary. All synthetic exercise artifacts were kept out of this package and are not presented as EEG findings.

## Exactly how to run with network-enabled compute

Requirements: Python 3.11+, `pip install -r requirements.txt`, internet, storage for resting-state EEG subsets (full Release 10 is ~161 GB and Release 11 ~219 GB across all tasks), `npm install -g nemar-cli`. The provider recommends `nemar dataset download` and supports `--tasks` filtering. Do not rerun raw estimation using downloaded data from other release numbers.

1. `bash code/ACQUIRE_HBN.sh` (initially fetches only Release 10 because the fitted model has not yet been frozen). If the CLI puts data in an unexpected folder, locate the folder containing `sub-*/eeg/*task-RestingState*eeg.set` and companion `.fdt`/`.tsv` files.
2. `bash code/EXTRACT_AND_FREEZE.sh /absolute/path/to/on005515`
3. `bash code/ACQUIRE_HBN.sh` again, now enabled to fetch Release 11, **after confirming the freeze**.
4. `bash code/RUN_EXTERNAL_ONCE.sh /absolute/path/to/on005516`
5. Results appear in `results/external_r11_results.json` and `results/external_r11_person_level.csv` with integrity hashes. Never retune then re-evaluate as though the result remained untouched.

If NEMAR CLI changes option spelling, run `nemar dataset download --help` and use equivalent version-pinned task filtering; preserve the exact downloaded manifest and hashes. The dataset carries **CC BY-SA 4.0**, requiring attribution and share-alike treatment of derivatives. No raw EEG data are redistributed here.

## Primary scientific comparison

Both approaches select **12 edges** from the exact same atlas of **64 disjoint bipolar EEG channel pairs**, defined using MNE's named **GSN-HydroCel-129** geometry (128 electrodes, Cz excluded). Each feature is median log10 **8–13 Hz alpha-band spectral power** of an invariant pairwise voltage difference, estimated in pre-defined 2-second event-locked epochs.

- **Random-dropout policy** maximizes average real eyes-closed detection under 20 random ~30% electrode deletions in Release 10 development participants.
- **Certificate-aware policy** prefers *multiple distinct electrode-pair witnesses* that survive any three additional deletions; selects using a predefined 0.75 robustness surrogate + 0.25 random-dropout objective.
- Both use the same rank-based **5% false-alert limit with 95% calibration confidence**, on a disjoint Release 10 calibration split, with test-time threshold **frozen**.
- Primary outcome: difference in the **percentage of Release 11 participants with an eyes-closed alert mathematically certified to survive any three further targeted electrode deletions**, starting at natural channel availability. Positive detections count only if at least four selected pairs remain fully measurable. Participant-level paired bootstrap confidence interval reported.
- Secondary outcomes: naturally masked eyes-open alerts, eyes-open/closed coverage, random ~30% loss detection, 24 fixed spatial-patch ~30% loss masks, and ordinary eyes-closed detection.

## Why channel loss is *before* EEG feature extraction

Existing MCWS monotonicity assumes surviving feature values do not change. Recomputing an average reference after channel deletion violates that assumption. Our fixed-support bipolar features use **original voltage difference** `(V_i - V_j)`, which is invariant to the choice of *common* acquisition reference and is not recomputed from other available channels. An edge remains observable only when **both its electrodes survive**. Every 2-second quality gate uses solely those two channels. Hence pre-extraction deletion of a nonparticipating electrode cannot alter an existing edge feature. This yields mathematically meaningful certificate semantics **for this restricted extractor**; it is not a proof about arbitrary EEG preprocessing pipelines or diagnostic reference reports.

## Exact certificate

For selected disjoint edges and frozen cutoff `q`, let `A` = number of *observed* edges scoring above `q`, `V` = number of observed edges, and `g` = required minimum observed edges (4). Then the smallest additional electrode deletion count that can suppress an existing alert is

`radius = min(A, V - g + 1)`.

Because pairs share **no electrode**, every extra deleted electrode can invalidate **at most one** selected edge. This formula is exact for the declared model class and arbitrary worst-case electrode deletion. A report is certified against `b` deletions iff `radius > b`. It does **not** certify detecting an arbitrary biological abnormality.

## Data selection / safety

Only R10 can be used to tune. Release 11 must be treated as a one-shot independent participant batch of the same HBN collection, **not** a different hospital or acquisition system. Use no patient data. Exclude ambiguous EO/EC event markers and log missing data transparently. Do not assume HBN subjects are healthy controls; the EO condition is a *measurement state*, not a psychiatric diagnosis. Calibration assurance applies to a same-distribution reference population; its transport to Release 11 is not automatic.

## Software self-tests (completed)

`python code/test_algorithm.py` checks alpha event windows, actual pre-extraction erasure invariance on a generated raw EEG fixture, 64 disjoint atlas pairs, 35 brute-force exhaustive certificate instances, finite-sample rank algebra and stress-mask generation. For end-to-end synthetic-only optimizer QA, a separate isolated temporary workspace was used; **no synthetic QA outputs belong in scientific results**. See `results/qa_run_log.json`.

## Sources

- NEMAR HBN R10: <https://www.nemar.org/dataset/on005515> (DOI 10.82901/nemar.on005515)
- NEMAR HBN R11: <https://www.nemar.org/dataset/on005516> (DOI 10.82901/nemar.on005516)
- HBN EEG state event handling: <https://eegdash.org/api/dataset/eegdash.hbn.preprocessing.html>
- BIDS EEG specification: <https://bids-specification.readthedocs.io/en/latest/modality-specific-files/electroencephalography.html>
- Krause et al., Robust Submodular Observation Selection, JMLR 2008 (adversarial sensor failure objective is not new in general): <https://jmlr.csail.mit.edu/papers/volume9/krause08b/krause08b.pdf>

Research-development tools and text were developed with ChatGPT assistance. Author verification remains essential before publication.
