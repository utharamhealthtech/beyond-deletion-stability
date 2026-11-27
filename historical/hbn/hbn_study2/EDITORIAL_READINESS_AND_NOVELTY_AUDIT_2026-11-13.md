# Study 2 editorial readiness and novelty audit — 13 November 2026

## Completed and independently verified
- Original Study 1 R10 freeze SHA-256: `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`. Unmodified.
- Study 2 freeze SHA-256: `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af`. Unmodified.
- Exploratory aggregate audit run `d4fb22e2-19e6-4e59-8ffc-e4fd30da808a`: success; previously examined R11 aggregate analysis is **not a new independent validation**.
- Independent R9 fixed-policy test run `853a8b38-df55-4266-81e0-18ac691af033`: success; 269 manifest, 265 evaluable and 4 documented excluded; R9 remained inaccessible to Study 2 fitting and threshold selection.
- Supplementary frozen-calibration test `21d54542-d8e2-4307-be76-5dfce6baa78d`: success.
- Separate post-hoc **bookkeeping/integrity** audit run `bf189d54-de2e-4317-a2e6-e0056b3e37cd`: success; newly written `POST_HOC_REPRODUCIBILITY_AUDIT.json`. This did not refit, resimulate, or test new hypotheses.
- First full scientific manuscript draft `MANUSCRIPT_DRAFT_V1_2026-11-13.md` prepared, including method, exact stability proposition, primary and secondary tables, calibration failure, novelty and complete candid limitations.

## Methodological conclusions and checks
1. Positive-masked alert under a fixed maximum over fixed pair values is exactly stable under electrode restoration. This is **elementary monotonicity** and cannot be claimed as a new general theorem, a negative guarantee, a diagnosis certificate or a conformal coverage guarantee.
2. The headline primary effect, 30% random: baseline eligible-case discordance 5.136% vs hybrid REPORT-only discordance 4.082%. **Different denominators** (90.108% eligible vs 87.674% reported); the observed conditional risk reduction is a selective triage gain, not more accurate predictions for the identical issued cases. 30% spatial cap: 2.756% vs 2.057%; 79.334% eligible vs 77.877% reported. The subject-cluster bootstrap differences are descriptive with masks fixed.
3. The 4% conditional risk goal and 5% EO false-alert goal were **not** universally achieved on independent R9. Underprediction of negative omission risk at 30% random deletion (5.015% predicted vs 6.184% observed) is a substantive limitation.
4. At 30% random deletion the rate of surrogate mismatches among *all attempts* was 4.628% if every eligible baseline call issued versus 3.579% among hybrid REPORT actions, **but this difference counts withheld cases as not issuing decisions, not as correct decisions**. Do not present it as sensitivity or overall accuracy. At 30% spatial cap the analogous 2.187% vs 1.602% shares also reflect deferred/qualified cases.
5. The primary reference is an **unmasked selected-12-pair model call on the same recording**, not clinical ground truth. EO/EC is a physiological manipulation, not a diagnosis.

## Novelty review against contemporaneous work
- Banville et al. 2022 *NeuroImage* 251:118994 (DOI 10.1016/j.neuroimage.2022.118994): dynamic spatial filtering explicitly addresses EEG sensor corruption, including missing channels.
- Xing and Nagarajan, *J Neural Eng*, published online 2026 (DOI 10.1088/1741-2552/aead26): already studies conformal EEG gating, selective command decision rates, and utility under session shift. Do **not** claim abstention in EEG is novel.
- Kumar and Jha, *J Neural Eng*, 5 November 2026 (DOI 10.1088/1741-2552/aebe6a): audits EEG coverage/calibration under dataset shift. Do **not** claim first to document EEG risk-calibration shift.
- Defensible distinct contribution: exact-positive vs empirical-negative stability decomposition with spatially informed loss descriptors, three-action triage and an **honestly failed** prospective independent holdout control objective. **Novelty is moderate/incremental**, not a clear breakthrough.

## Remaining acceptance blockers before calling manuscript submission-ready
1. **Comparators:** matched-REPORT-coverage random abstention and conventional confidence-only/uncertainty-based triage; ideally a strong selective-risk-control reference. Primary contrasts presently compare different decision subsets and do not quantify gains over the best existing abstention alternatives.
2. **Clinical endpoint:** none; no claims of psychiatric diagnosis, health utility, or patient outcomes. Either present clearly as engineering methodology or obtain independently adjudicated task labels in a new cohort.
3. **Transportable calibration:** frozen 4% and 5% operational objectives failed on R9. Do not patch R9. New algorithm proposals require a **new untouched cohort** or fully nested development and explicitly exploratory R9 post-hoc notes.
4. **Statistical reporting:** derive subject-cluster uncertainty for zero-loss EO false alerts and secondary calibration gaps; CI-based statements must avoid overconfident "significance" across correlated endpoints.
5. **Editorial:** confirm actual authors/contributions, ethics statement, licensing/attribution for HBN-derived artifacts (NEMAR CC-BY-SA 4.0), data/code availability, target-journal formatting and manuscript figures. Independent methodological peer review advisable.

## Immediate best next move
Preserve R9 as spent holdout. Without modifying Study 1 or the frozen Study 2 result, create **a new prospective extension protocol** comparing triage strategies at matched coverage, meaningful risk and false-alert targets, and external calibration on a further unseen release. The existing manuscript is an honest full draft, **not yet a scientifically complete submission-grade package**. Do not disable continuation simply because the first full draft exists.
