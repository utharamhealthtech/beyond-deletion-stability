# Unified EEG submission source and audit package

## Main paper
**Beyond Deletion Stability: A Multi-Cohort Audit of EEG Alerting and Selective Reporting**  
Abhijith Sunil · MetroMind, Kochi, India · 13 November 2026

Latest editorial revision: 21 November 2026.

The main PDF is 12 pages. Supplement S1 is nine pages. The DOCX is a fully editable companion, not a layout-identical replacement for the compiled submission PDF.

## Contents and scope
- `manuscript/`: final LaTeX source, manually numbered bibliography, editable bibliography source and conference template class.
- `supplement/`: supplementary methods/results/protocol-audit LaTeX source.
- `figures/`: the data-derived figure in vector PDF and raster PNG.
- `evidence/`: canonical Dortmund/LEMON aggregate CSVs copied from the previous research package; explicitly labelled HBN aggregate transcriptions; the authenticated R11 targeted-endpoint audit result; numerical-check provenance.
- `checks/`: lightweight numerical checks and the read-only R11 targeted-endpoint audit script. The latter requires the complete original Deepnote project, not just this ZIP.
- `SUBMISSION_CHECKLIST.md`: author decisions and venue-specific verification before submission.
- `SHA256SUMS.json`: file-integrity inventory for this delivery.

**This is a submission/source/audit package, not the complete original reproducibility archive.** It does not contain raw EEG or all HBN participant-derived records and frozen scripts. Those remain in Deepnote project `2b66f11d-4cf6-497d-93c0-246c5af0d933`. Existing Dortmund/LEMON and MCWS archives have not been overwritten. Do not interpret HBN summary CSVs as a local re-execution of the full pipeline.

## Build the PDFs
Use a LaTeX installation with `pdflatex`, `lmodern`, `amsmath`, `booktabs`, `microtype`, `hyperref`, `geometry` and `fancyhdr`.

```bash
cd manuscript
pdflatex -halt-on-error paper.tex
pdflatex -halt-on-error paper.tex
cd ../supplement
pdflatex -halt-on-error supplement.tex
pdflatex -halt-on-error supplement.tex
```

The main paper inputs `paper.bbl` directly; BibTeX is not required. Update both citation numbering and bibliography when editing references. The original `llncs.cls` supplied in the earlier conference archive is retained; no font binaries are distributed.

## Run the aggregate checks
With Python, numpy, pandas and scipy installed:

```bash
python checks/verify_submission.py
```

Expected checks: 36 original spectral rates, tolerance ranks 195/199, 79/79 and 186/190, exact binomial interval for 24/220, and 91 exhaustive disjoint-pair certificate cases. These are arithmetic/combinatorial checks; they do not certify raw-data provenance, external human review or clinical performance.

## Read-only targeted-endpoint audit
Run this only inside a copy of the complete archived research project:

```bash
python /path/to/checks/audit_hbn_targeted_endpoint.py --project-root /path/to/deepnote-project
```

The script verifies the original frozen model checksum, reads the 274 already-extracted Release 11 feature records, and recomputes the targeted-three-deletion endpoint without fitting. It refuses a different model checksum or record count. The result was completed after other R11 outcomes had been inspected and is explicitly described as post hoc in both manuscripts.

## Scientific boundaries
These are synthetic perturbations, physiological EO/EC responses and same-model reference-disagreement endpoints. They are not psychiatric diagnoses or clinical ground truth. The spatial ablation did not support its superiority hypothesis. Neither the empirical 4% selective-risk objective nor the nominal 5% EO-alert objective reliably transported across HBN releases. Source licensing and attribution must be respected; HBN releases declare CC BY-SA 4.0, while other sources retain their stated terms. No new blanket redistribution licence is assigned to third-party source data or template material by this package.

## Targeted revision of 16 November 2026

This revision strengthens the Dortmund/LEMON-to-HBN rationale and brings the supported engineering benefits into the abstract and introduction. It makes the four nonspatial gate features explicit and limits the deployment simplification to gate inference after pair identities are fixed. The R8 finding remains an observed comparison, not proof of statistical equivalence. Main Table 2 keeps triplets together with clearer spacing; Supplement Table 5 separates disagreement from action shares.

Reference 9 was verified against the official PubMed record (PMID 42987430): the complete DOI is `10.1088/1741-2552/aebe6a`. It was already complete in the retrieved source, so it has been preserved. All existing evidence tables, the figure, frozen audit scripts, mathematical equations and scientific results are unchanged. `checks/TARGETED_REVISION_QA.json` records the scope and checks.

## Confidence revision of 17 November 2026

The abstract, contribution paragraph, three results headings, discussion synthesis and conclusion now lead with demonstrated engineering value: the marginal-score repair, selective reporting benefit and compact nonspatial gate. Six prose passages and three headings changed. The original R11 targeted-deletion null result and post-hoc audit are now also explicit in the abstract. LEMON's weaker primary replication, R8's failed spatial-superiority hypothesis, reporting-coverage cost, non-equivalence qualification and failed transfer targets remain clear.

All numerical evidence, methods, equations, tables, the figure, bibliography and Supplement S1 remain unchanged. The main PDF remains 12 pages, and the editable Word companion remains nine pages. `checks/CONFIDENCE_REVISION_QA.json` records validation; `checks/confidence_editorial_changes.json` lists exact source replacements. No new experiment or statistical analysis was performed.

## Clinical interpretation revision of 21 November 2026

One approved 108-word paragraph was inserted in Discussion after its third paragraph and before the limitations paragraph. It connects the simulated-loss findings to interpretation of quantitative EEG differences across people or visits and to a possible recording-adequacy review workflow. It explicitly preserves the distinction between same-model decision reliability and clinical outcomes.

All pre-existing manuscript wording is preserved. No experiment, numerical result, reference, equation, table, figure, or scientific limitation was added or changed. Supplement S1 is the unchanged current supplement. The later HBN alert-omission extension is not part of this manuscript or package.

The TeX source is identical to the previous source after removal of this single inserted paragraph. The DOCX document XML is likewise exactly recoverable after removal of the insertion, and every other DOCX ZIP payload is byte-identical. `checks/CLINICAL_DISCUSSION_REVISION_QA.json` records the revision and checks; `checks/DELIVERY_QA.json` records this delivery. Prior dated audit files are historical evidence of their stated versions.
