# MCWS: exact missing-electrode alert robustness for public EEG-derived reference reports

**Version:** Exploratory research-development package, 12 November 2026.  
**Author of working manuscript:** Abhijith Sunil, MetroMind, Kochi, India.  
**Research and software assistance:** ChatGPT (OpenAI, GPT-6; November 2026).

## Research goal

Develop and test an EEG reference-alert score built from **fixed electrode-support witnesses** that remain valid only while all their required electrodes exist. For such a score, additional feature-stage electrode loss cannot cause a **new frozen-threshold alert**. We then derive and solve an **exact minimum-hitting-set erasure certificate** to quantify how many *additional* electrodes must be lost to suppress a flagged report.

This archive contains a completed **exploratory prototype** with numerical results on public EEG-derived features, not a clinically validated EEG product or a Q2/Q3-accepted article. The manuscript reports the full negative as well as positive findings. It was developed after seeing results from the preserved AIMH research and deliberately keeps the earlier conference manuscript unchanged.

## Main results

Under a previously defined tolerance-calibrated cutoff, scoring-stage deletion of 19 Dortmund or 18 LEMON electrodes, averaging 20 random deletion orders and both synthetic ±3-SD alpha perturbation signs within each person:

| Cohort | Original all-family maximum: reference / diffuse alpha / sparse alpha | Alpha-priority MCWS: reference / diffuse alpha / sparse alpha |
|---|---|---|
| Dortmund, test n=182 | 1.46% / 59.15% / 44.96% | 0.66% / 69.62% / 83.32% |
| LEMON, test n=59 | 0.00% / 4.79% / 0.59% | 1.69% / 65.04% / 84.58% |

**Critical contrary result:** Alpha-priority MCWS detects only 1.10% diffuse aperiodic-exponent changes in Dortmund, compared with 77.50% for the original all-family maximum. A broader all-family MCWS repairs some of this loss in Dortmund but loses almost all alpha-detection improvements in LEMON. Consequently, there is **no universal method win**.

**Exact vulnerability result:** From each participant's natural mask, under a *per-report adversary choosing any three further electrodes*, detection of the **+3-SD sparse alpha synthetic probe** is **1.6% Dortmund** and **1.7% LEMON**. The +3-SD diffuse-alpha probe retains **62.1%** and **61.0%**. This exact combinatorial evaluation is different from the random-mask experiment and has a different denominator/configuration.

**Real-state check:** Dortmund eyes-open EEG has 10.44% background alerts under the alpha-priority eyes-closed reference at its natural mask, or 7.34% after 19 random extra deletions. It is a real physiological state change, not a disease/clinical outcome.

## How to reproduce the released study

From this archive's root, with Python 3.11 or newer:

```bash
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python code/verify_study.py
OPENBLAS_NUM_THREADS=1 python code/run_study.py
OPENBLAS_NUM_THREADS=1 python code/run_joint_decisions.py
OPENBLAS_NUM_THREADS=1 python code/summarize_study.py
OPENBLAS_NUM_THREADS=1 python code/verify_study.py
MPLBACKEND=Agg python code/make_figures.py
python code/build_manuscript.py
```

If on Windows, omit the `OPENBLAS_NUM_THREADS=1` and `MPLBACKEND=Agg` environment prefixes or set them using the platform's syntax. `build_manuscript.py` writes editable DOCX; to reproduce the PDF, convert that DOCX with a compatible LibreOffice / Microsoft Word renderer.

`code/prepare_inputs.py` is **optional** and depends on a separately preserved source archive, `AIMH2026_Revised_Research_Package.zip`. If you want to *regenerate these intermediate derived arrays* from that archive, extract it and set environment variable `AIMH_REVISED_RESEARCH_ROOT` to the inner extracted `AIMH2026_Revised_Research_Package` directory. The released new experiments and verification can be replayed solely from `data/*.npz` without that source archive. Full raw EEG re-extraction is not part of this package.

## File inventory

- `manuscript/`: editable Word working manuscript and PDF reading copy.
- `data/`: frozen EEG-derived residuals, masks, covariance, split assignments and source/input hashes. All based on prior public research data; no private patient material.
- `code/mcws_core.py`: fixed-support scoring, rank calibration, and MILP exact electrode-loss certificate.
- `code/run_study.py`: 115 deletion scenarios/cohort, eleven candidate scores and seventeen targets, real eyes-open check, subject-level uncertainties, per-report certificates.
- `code/run_joint_decisions.py`: exact worst-case deletion comparisons for the original maximum, alpha-only maximum and MCWS; joint illustrative feasibility frontier.
- `code/summarize_study.py`: primary headline tables, paired contrasts, adversarial curves and real-state summaries.
- `code/verify_study.py`: archived source SHA checks; 300 exhaustively solved small hypergraphs; 600 random mask-subset monotonicity checks; full score/flag point-estimate replay and original maximum-score reproduction.
- `code/make_figures.py` and `code/build_manuscript.py`: output regeneration.
- `results/`: computed test metrics, conditional person-level bootstrap intervals, all scenario results, real-state responses, subgroup descriptives, exact robustness radii and verification JSON.
- `figures/`: four generated figures matching the manuscript.
- `RESULTS_BRIEF.md`, `NOVELTY_ASSESSMENT.md` and `MANIFEST_SHA256.txt`.

## Calibration/validity disclaimer

The frozen score supports a **structural monotonicity guarantee** for additional deletion under unchanged retained features. Calibration guarantees hold for a **precommitted** score and independent exchangeable calibration observations. The MCWS family, thresholds, family weights, pair floor and results were explored after observing previous Dortmund/LEMON outcomes. The current bootstrap intervals are descriptive only and do not correct selection or fitted covariance uncertainty. No Q2/Q3 acceptance or clinical performance has been established. The exact finite-probe adversarial certificate is deterministic, not a guarantee of disease sensitivity or clinical utility.

## Source licensing and ethical provenance

Dortmund Vital Study (OpenNeuro source; CC0) and LEMON (PDDL source release) were used via the earlier preserved public EEG research outputs. Source-archive file checksums and derived-input hashes are stored in `data/PROVENANCE.json`. Original research ethics approvals belong to the source cohorts; this secondary analysis did not obtain a new independent ethical review/exemption and does not imply that one is unnecessary for any future clinical study.
