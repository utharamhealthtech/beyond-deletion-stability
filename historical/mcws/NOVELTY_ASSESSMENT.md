# Independent-critical novelty assessment — MCWS

## Strongest publishable hypothesis

**Hypothesis:** Explicit support-level erasure certificates improve selection of EEG alert policies under channel failures compared with optimization of average alert/detection tradeoffs under random dropout alone.

The scientific contribution is *not* that maximums are non-increasing under restriction, that binomial tolerance bounds are new, or that a hitting-set solver is novel. It is that a single EEG report can carry a precise explanation of what physical electrodes sustain its flag and a provable minimum loss budget that causes the warning to disappear, and that this criterion can reverse apparent model preference. The best current empirical example is >80% average synthetic sparse-alpha detection under random substantial loss but <2% worst-case detection under merely three targeted additional electrode losses.

## The reviewer most likely to reject it would say

"These are known combinatorial and conformal ideas assembled around synthetic EEG features. You tuned eleven choices to two public cohorts, then reported your favorite. The score ignores major features, has no clinical endpoints, and deletes features after preprocessing. The theorem is a trivial corollary and does not imply clinical safety."

**That criticism would be substantially correct at this stage.** A journal revision should not camouflage it with a complicated adaptive covariance or new acronym.

## Study decisions recommended

1. **Primary contribution:** exact worst-case electrode-loss certificate and use in choosing/abstaining among alert report policies; keep one reproducible unified objective over false-alert risk, target retention and assessment coverage.
2. **Method comparison:** true all-family multiscale dictionary versus family-specific score menu; report harmful cross-target transfer prominently rather than making an alpha-only method appear universal.
3. **Theory:** state elementary monotonicity and exact hitting-set radius transparently; aim for a nontrivial *new* learning/selection result only after establishing an algorithm to optimize certificate-aware policies without sacrificing risk control.
4. **Validation:** untouched site, waveform-stage deletion, actual labelled or biologically realistic outcomes, multiple calibration splits and prior-fixed choices.
5. **Submission:** do not paste exploratory numbers into the near-complete AIMH paper and call them independent validation; conduct a controlled separate journal project. No credible Q2–Q3 acceptance-rate estimate is possible yet.

## Literature overlap to read before a novelty claim

- Braun et al., *Multivariate standardized residuals for conformal prediction* (2026; https://arxiv.org/abs/2507.20941): fixed missing-output covariance alternatives.
- Zaffran et al., *Conformal prediction with missing values* (2023; https://proceedings.mlr.press/v202/zaffran23a.html).
- Fan et al., *Mask-conditional conformal prediction* (2026; https://proceedings.mlr.press/v300/fan26a.html).
- *Spatially Masked Regression Reveals Local and Distributed Predictability in Electrophysiological Recordings* (2026; https://pmc.ncbi.nlm.nih.gov/articles/PMC13286020/).
- Established rank-calibration, set-cover/hitting-set and Neyman–Pearson risk-constrained classification literatures.

**Scope of novelty checking:** These sources are relevant examples, not an exhaustive novelty clearance or patent search. The observed gains are developmental, not independent confirmatory testing.
