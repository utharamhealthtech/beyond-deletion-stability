# Public data scope and provenance checks

The prepared HBN records derive from the publicly accessible NEMAR EEG releases on005512, on005514, on005515 and on005516, all at v1.0.0. The source dataset pages specify CC BY-SA 4.0 and require derivatives to retain that licence. Attribution, transformations and source DOIs are recorded in DATA_LICENSES.md. The separately restricted cmi_bids_NC dataset is outside this package.

## Checks performed on 27 November 2026

| Release | Prepared records | Labels found in public source directories | Missing labels |
| --- | ---: | ---: | ---: |
| R8 / on005512 | 221 | 221 | 0 |
| R9 / on005514 | 265 | 265 | 0 |
| R10 / on005515 | 474 | 474 | 0 |
| R11 / on005516 | 274 | 274 | 0 |
| Total | 1,234 | 1,234 | 0 |

The public directory listings were fetched without authentication. Every prepared source_path is a relative BIDS path within its matching public subject directory. No local/private filesystem path was present in those fields. The field audit found only EEG features, EEG acquisition/processing counts, runtime and frozen-analysis hashes; no clinical, diagnostic, demographic or phenotype fields were present. Each feature record contains 64 open-eye and 64 closed-eye features and the corresponding clean-epoch counts.

For one representative R10 record, the exact EEG filename was found in the public directory, the publicly accessible raw file's HEAD response reported the same 103,140,256-byte size as its prepared metadata, and a 619-byte public RestingState events file had the exact stored SHA-256. Exact filename/size/event checks cover that representative record; the subject-directory and schema checks cover all 1,234 records. No raw EEG, participant-phenotype table or clinical record was downloaded during these checks.

These checks establish source provenance and the scope of the prepared payload. The labels remain public pseudonyms and retain linkage to the original releases; this is not a claim of irreversible anonymization. The checks do not create a new ethics approval, retrospectively register a protocol, or independently establish participant consent. Source-study governance and the documented data licences retain their own roles.

## Primary sources

- https://www.nemar.org/dataset/on005512
- https://www.nemar.org/dataset/on005514
- https://www.nemar.org/dataset/on005515
- https://www.nemar.org/dataset/on005516
- https://github.com/nemarDatasets/on005515

The versioned public listings use https://data.nemar.org/on005512/v1.0.0/?format=json and the corresponding release identifiers for R9-R11.

