# Study 2 Extension B — prospective matched-coverage comparator protocol

**Status: V2 pre-freeze finalization, NOT yet externally evaluated.**
**Date:** 13 November 2026. **Source for all fitting and thresholding:** R10 only (on005515).

## Provenance firewalls
- Study 1 R10 frozen SHA-256: `f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a` — immutable.
- Original Study 2 frozen SHA-256: `788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af` — immutable.
- R11 was already observed and is **not independent** of Study 2 conception. R9 was previously used as an independent evaluation but is now a **spent** holdout; it must not be re-used to fit, recalibrate or claim confirmatory improvements.
- R8 on005512 v1.0.0: metadata-only screening identified 223 RestingState subject identifiers, zero overlap with R9/R10/R11. Metadata SHA-256 `98394fabca6aace50f963ceea287c496506591851c15bcb691b27393f1c563ed`; subject/path mapping SHA-256 `f12a7c8bc6614cf9dff804dc2f357d9505d3754bd1cad62da678aa98dd2799a1`. R8 EEG/events/features must **not** be accessed before a new freeze of all methods, thresholds, evaluation and extractor code. The selection of R8 and design of Extension B occurred AFTER observing R9; although R8 may be prospective and independent for this new protocol, this is a sequential research program, not a single pristine preplanned experiment.

## Primary objective and candidate rules
Compare conditional *surrogate reference discordance* at comparable REPORT coverage using the **same frozen base 12-pair alert model**. Because all strategies use identical underlying binary predictions, a better result can only establish better case triage/selection, NOT a more accurate base predictor for the same cases. Each strategy reports all native-QC-eligible positive alerts (exact restoration stability), and negative calls with no lost selected pairs. Remaining eligible negative calls are ranked for REPORT; other eligible cases become QUALIFY and ineligible calls ABSTAIN.

- **Original frozen spatial hybrid:** original R10-trained logistic risk (fraction lost, q-minus-observed-max clipped, interaction, spatial lost-pair midpoint concentration, fraction-lost squared); original threshold `tau` unchanged. This is the prespecified reference triage, never refitted.
- **Nonspatial logistic ablation (primary challenger):** fit R10 training subjects using same logistic regularization and four features excluding spatial concentration. No external test data.
- **Margin-only:** negative-call confidence score from distance to threshold only.
- **Missing-fraction-only:** available pair fraction; tie-breaking with prespecified pseudorandom jitter only.
- **Random abstention:** independent deterministic pseudorandom assignment with prespecified seed; shared base decisions.
- **All eligible reports:** unfiltered descriptive upper-coverage baseline; not a matched-coverage control.
- **Exact-positive only:** only certified positives/no-loss negatives, descriptive lower-coverage conservative baseline.

## Masking, calibration and prospective freeze
- Development uses the original R10 subject-separated training/calibration partition (321/153), selected pair indices, training normalization, and EO threshold from the original frozen Study 2 artifact; no additional feature selection.
- New comparator fitting masks: **the exact same seven repeats and seed `261401`** used in the original frozen Study 2 R10 fitting. This isolates removal of the spatial feature without changing the training sample/mask budget. The initial V1 draft and V1 development artifact used 11 repeats at a different seed and are superseded before freezing; they must not enter external testing. New comparator calibration masks: 35 repeats, seed `261704` on R10 calibration subjects. Comparator randomized tie-break/calibration seed `261706`.
- At 30% deletion separately for RANDOM and SPATIAL_CAP, choose comparator risk-score cutoffs based **only on R10 calibration coverage**, matching the original full spatial hybrid REPORT fraction. No outcome-driven cutoff optimization. Cutoffs, ablation model coefficients and intercept, R10 source/hashes, test seeds, evaluation version and uncertainty procedure will be recorded in a new freeze file with its own SHA-256.
- R8 external mask seed `261801`; 100 masks per subject per deletion rate and mechanism. Random comparator score seed `261806`; subject-cluster bootstrap seed `261807`. All methods share the same R8 masks and base decisions.
- Prespecified simulated erasure: 0, 15%, 30%, 45% of 128 electrodes. RANDOM samples uniform independent electrode sets; SPATIAL_CAP removes the nearest electrodes to a random montage center. 30% RANDOM and 30% SPATIAL_CAP are the two co-primary scenarios. Simulations are NOT a measurement of naturally occurring channel failures.

## Analysis / multiplicity
Primary challenger: original frozen spatial hybrid versus nonspatial logistic at matched target coverage. For EACH primary context, report REPORT fraction, QUALIFY fraction, ABSTAIN fraction, conditional mismatches among REPORT, mismatches per originally eligible attempt (not an accuracy rate), coverage difference, risks and subject-level paired bootstrap CIs. Resample subjects, not mask-state rows. Use 2,000 paired subject resamples, two-sided **97.5% bootstrap CIs** for primary risk-difference claims to account conservatively for two co-primary contexts. These intervals condition on the fixed prescribed mask draws. Require **absolute observed REPORT coverage gap ≤1.0 percentage point**, or declare the primary comparison *not coverage-equivalent* and withhold claims of matched-coverage superiority. An exploratory risk-versus-coverage curve may be included but **never choose new thresholds on R8 outcomes**.

Additional controls: zero-deletion EO alert rate and 95% subject-cluster/Wilson CI compared with nominal ≤5% goal; R8 predicted-negative-vs-observed surrogate mismatch (means, Brier, 10 fixed bins ECE); secondary 15%/45% patterns and worst-mask-center summaries; native extraction exclusions and actual report/qualify/abstain rates. Both EO alert and 4% conditional REPORT risk are *empirical targets*, not proved finite-sample guarantees. Treat failure to reach either honestly.

## Holdout, eligibility, failure protocol
Raw R8 acquisition only after the new freeze. For each of 223 unique manifest IDs: restart-safe extraction, independently logged exclusions, no duplicate outputs, unchanged feature-extraction method. Fatal integrity violations (freeze hashes, atlas mismatch, duplicate IDs, mapping hash mismatch, protocol source hash mismatch) stop the evaluation. Run exactly one independent R8 evaluation after all 223 subjects are accounted for. If source processing fails, document exclusions and n; no test-informed retuning. No assertion of disease detection or clinical outcome, because the outcome is an unmasked same-recording surrogate, and EO/EC is a physiological state.

## Publication and interpretation
This extension is a response to acknowledged shortcomings in R9: comparator choice and matched coverage, false-alert and calibration transport failures. It is NOT preregistered externally and should not be marketed as such. Separate the original R9 results (original frozen hypothesis) from R8 extension (subsequent prospectively locked extension). Submission-ready status requires verifying all code/run/hash artifacts, figures, authorship, data licensing, and honest risk/coverage reporting.
