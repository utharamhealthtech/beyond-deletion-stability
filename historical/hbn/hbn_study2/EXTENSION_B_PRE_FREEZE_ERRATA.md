# Study 2 Extension B — pre-freeze development errata (13 November 2026)

This is a scientific audit trail, not an alteration of either frozen Study 1 or original Study 2 material.

1. The preliminary, non-frozen `EXTENSION_B_PROTOCOL_PROPOSAL_NOT_FROZEN_2026-11-13.md` contains a typo in the Study 2 SHA: it shows a segment `...e0647...` instead of the true immutable SHA-256 `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af`. The executable code uses the correct checksum. The original Study 1 SHA is `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a`.

2. Preliminary R10 development V1 in `EXTENSION_B_R10_COMPARATOR_DEVELOPMENT.json` used 11 new fitting masks (seed 261703) for the nonspatial comparator; this would confound the spatial ablation by changing the fit-mask sample budget. The V2 development code corrects this: fit the ablated logistic model on **the exact same 7-mask seed 261401 R10 training observations** used by the original frozen full model; also verify the full frozen coefficients reproduce from those observations to numerical tolerance. The R10 calibration masks remain independent, 35 repeats seed 261704. V1 is superseded before R8 subject EEG access.

3. The final prospective extension seal, once created, must hash V2 development source/output, V2 protocol, metadata-only R8 manifest, extractor and evaluator, and neither R8 subject EEG nor R8 events may be read before the seal exists.

R10 analyses are developmental. Previously examined R11 and spent independent R9 are not fresh validations for new methods. No new external result should be claimed until sealed R8 evaluation.
