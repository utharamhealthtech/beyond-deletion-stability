# Executed EEG methods novelty exploration — 12 November 2026

**Verdict:** A promising new exact robustness-certificate framework and a useful negative result, but **not yet evidence for a submission-ready Q2–Q3 clinical or methods paper**. The original AIMH manuscript remains unchanged.

## What was actually done

- Located and reused the earlier complete research package rather than substituting generated numbers.
- Constructed **11 fixed-support, mask-closed scoring variants**, including scalp neighborhoods and homologous alpha contrast witnesses.
- Used original Dortmund (n=561, train/cal/test 180/199/182, 63 channels) and LEMON (n=198, 60/79/59, 61 channels), in their existing partitions and 115 saved deletion scenarios each.
- Tested 17 reference/synthetic targets, 20 primary random deletion orders, spatial and low-fit deletion patterns, and real Dortmund eyes-open EEG.
- Derived **erasure-radius** formula: min{smallest electrode set intersecting every active alert witness, number of deletions that violate the report-availability gate}.
- Calculated exact MILP robustness radii for every evaluation participant and primary target; tested 300 exhaustive small hypergraph examples, reverified original scoring tables and 600 additional score monotonicity cases.
- Produced an eight-page working manuscript, four generated figures, derived input arrays and fully replayable code/results.

## Key findings

| Main endpoint | Dortmund: original → alpha-priority MCWS | LEMON: original → alpha-priority MCWS |
|---|---:|---:|
| Reference alerts after ~30% random deletion | 1.46% → 0.66% | 0.00% → 1.69% |
| Synthetic diffuse alpha detection | 59.15% → 69.62% | 4.79% → 65.04% |
| Synthetic sparse alpha detection | 44.96% → 83.32% | 0.59% → 84.58% |
| **Synthetic diffuse exponent detection** | **77.50% → 1.10%** | **14.87% → 3.69%** |

**Against any three additional targeted channel deletions**, exact worst-case detection of a positive sparse alpha probe falls to just **1.6% Dortmund / 1.7% LEMON** despite high average success under random ~30% channel removal. That failure-mode inversion is the strongest research finding.

**Ablation:** Merely increasing the homolog-pair standard deviation floor from 0.75 to 1.0 lowers sparse detection from **83.32% to 72.39%** in Dortmund and **84.58% to 47.46%** in LEMON. The design requires independently fixed hyperparameters.

**Real physiological check:** Eyes-open Dortmund recordings scored against eyes-closed reference: 10.44% reference-state flags at natural masks, 7.34% after 19 random extra deletions; these are **not diagnostic cases**.

**Joint framework check:** At k=3, all three compared score families fail an illustrative requirement of ≥50% worst-case detection on diffuse alpha, sparse alpha and diffuse exponent simultaneously, despite ≥98.9% worst-case assessment coverage and <2.2% natural-mask alerts in both cohorts. This is a tested *candidate-set limitation*, not a theorem that joint feasibility is impossible. Full decision frontier: `results/joint_decision_frontier.csv`.

## What is mathematically established

1. For scores computed as a maximum of fixed witness functions over groups with **fully observed channel supports**, deleting more channels (with measurements/threshold unchanged) cannot introduce a new alert.
2. The exact minimum electrode-loss budget needed to extinguish an alert is **minimum hitting-set size among currently active supports**, capped by the loss that fails minimum assessment coverage.
3. On a fixed finite evaluation set, worst-case probe retention against k additional targeted deletions is exactly the proportion of report certificates greater than k. It is not distribution-free disease sensitivity.

Established ingredients: rank calibration, maximum over subsets, set-cover/hitting set and spatial electrode grouping. Originality here is the **integrated EEG certificate, reproducible evaluation and failure-mode contrast**. Whether that is sufficient for Q2–Q3 requires a broader prior-art search and independent validation.

## Scientifically necessary next validation

- Precommit score dictionary, feature-family weights and variance floor **before** fresh evaluation.
- Obtain an untouched third EEG cohort/site; separate model development, calibration and final test.
- Delete electrodes **before** re-referencing, artifact correction, and feature extraction using raw EEG, not only finished feature triples.
- Compare all important EEG feature families and meaningful labelled or clinician-validated endpoints; benchmark against alpha-only and all-family scores, marginal covariance, matched calibration and abstention.
- Demonstrate a prespecified operational benefit of using the certificate to select/reject alert policies, with assessment coverage and honest subgroup limitations.

**Publication decision:** Keep the existing AIMH paper as a near-term conference option. Develop MCWS as a separate journal-methods project with the above prospective validation. No reliable acceptance percentage for Q2–Q3 can be derived from this exploratory pilot.
