# Independent literature and dataset-attribution verification — 2026-11-13

This is a **non-scientific bibliographic check**, not part of the frozen Study 1, Study 2, or Extension B EEG analysis. It does not use any R8 outcomes and must not be cited as prospective preregistration.

## Verified sources

1. **Healthy Brain Network EEG — Release 8 (NEMAR on005512)**: public dataset page https://www.nemar.org/dataset/on005512 ; DOI https://doi.org/10.82901/nemar.on005512. Page lists v1.0.0, release dated 25 May 2026, 257 overall participants, RestingState among included tasks, license **CC-BY-SA 4.0** with share-alike condition for derivatives. The **223 RestingState EEG IDs** in the analysis are a metadata-derived subset, *not* the overall release size. Source dataset attribution must be included in manuscript and any shared derivative dataset. Data are in a pediatric/transdiagnostic cohort, not a clinical-diagnosis test standard.
2. **Banville H, Wood SUN, Aimone C, Engemann D-A, Gramfort A.** Robust learning from corrupted EEG with dynamic spatial filtering. NeuroImage. 2022;251:118994. DOI https://doi.org/10.1016/j.neuroimage.2022.118994 ; PubMed https://pubmed.ncbi.nlm.nih.gov/35181552/ . Citation and existence verified. The paper directly addresses EEG missing/corrupted sensors; do not claim that sensor robustness itself is new.
3. **Xing S, Nagarajan A.** From confidence to caution: conformal gating for cross-session motor imagery brain–computer interfaces. J Neural Eng. Published 23 October 2026. DOI https://doi.org/10.1088/1741-2552/aead26 ; PubMed https://pubmed.ncbi.nlm.nih.gov/42805221/ . Existing EEG abstention/decision gating and risk–coverage comparisons limit the novelty claim.
4. **Kumar S, Jha VK.** Coverage collapse and deceptive calibration in EEG fatigue monitoring: a cross-dataset audit under within-session and cross-subject shift. J Neural Eng. Published 5 November 2026. DOI https://doi.org/10.1088/1741-2552/aebe6a ; PubMed https://pubmed.ncbi.nlm.nih.gov/42987430/ . Existing EEG calibration-under-shift studies limit claims of first demonstration.

## Editorial requirements

- Provide NEMAR citation (v1.0.0) for **all** used releases, CC-BY-SA attribution, and review any published derivative material for license compliance.
- No claim that the 223 R8 resting IDs are all 257 Release 8 participants.
- Clearly separate original R9 prespecified evaluation from newly frozen Extension B on R8 **designed after** R9 results; not a single initial preregistered sequence.
- Neither EO/EC alert rate nor fixed full-information surrogate concordance proves clinical specificity or diagnosis.
- Conditional selective risk with different report sets cannot be described as a paired same-case improvement; Extension B's observed 1pp coverage-gap threshold is a descriptive fairness gate, not formal equivalence testing.
- No editing of the prospectively frozen evaluation, feature extractor or model; append corrections as post-hoc caveats only if required.
