# Data licences and attribution

The repository's MIT licence applies to original analysis code and repository
documentation. **It does not apply a blanket MIT licence to the data.**

| Material | Licence / treatment | Attribution and changes |
| --- | --- | --- |
| HBN R8–R11 EEG features, frozen data-derived parameters and derived result tables | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | Derived from the exact NEMAR releases below; EEG feature extraction, QC, reference fitting, simulated deletion and statistical summaries are study transformations. |
| Dortmund source EEG | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) as declared by OpenNeuro `ds005385` | Cite the Dortmund Vital Study and the exact source version recorded in the provenance. |
| Dortmund upstream spectral parameter files and copied upstream implementation | MIT, copyright (c) 2026 Douglas Angus | Preserve the original notice in `historical/spectral/aimh_complete/data/source/author_repository/LICENSE`. Pinned source commit: `e056acf5244f1b0becfc82591736031431f59ab3`. |
| LEMON source and derived spectral inputs | [PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/) as declared by MPI-LEMON | Cite Babayan et al. and the original MPI-LEMON release. This study applied the documented selection, PSD/features, reference fit and deletion experiments. |
| MNE montage geometry | MNE BSD licence; see `THIRD_PARTY_NOTICES.md` | Original standard montage and explicitly recorded normalization; regenerated coordinates have the archived hash. |
| Author manuscripts and reports | Author copyright; supplied as the author's research manuscripts | They are not publisher versions. A code licence does not relicense their text or third-party citations. |
| Conference template | Original Springer terms | Its provenance is separate from the study code. |

## Exact HBN sources

These are the public NEMAR EEG releases, **not** the separate HBN noncommercial
release or a phenotypic database export.

| Study group | Release | Version | Persistent source |
| --- | --- | --- | --- |
| R8 | `on005512` | `v1.0.0` | https://doi.org/10.82901/nemar.on005512 |
| R9 | `on005514` | `v1.0.0` | https://doi.org/10.82901/nemar.on005514 |
| R10 | `on005515` | `v1.0.0` | https://doi.org/10.82901/nemar.on005515 |
| R11 | `on005516` | `v1.0.0` | https://doi.org/10.82901/nemar.on005516 |

Credit the dataset authors Shirazi, Franco, Hoffmann, Esper, Truong, Delorme,
Milham and Makeig, the HBN participants and families, and the original HBN
publication, https://doi.org/10.1038/sdata.2017.181. See also the EEG dataset
descriptor identified by the source README,
https://doi.org/10.1101/2024.10.03.615261, and each release's citation metadata.
This repository does not imply endorsement by the source investigators.

HBN EEG features and their derivatives remain under CC BY-SA 4.0 when copied or
adapted. Give attribution, retain a licence link, identify changes, and preserve
ShareAlike terms for adaptations. Original source participant labels are public
pseudonyms needed to verify grouping and release separation; they are not
hospital patient records.

## Source terms checked for this release

The original [R8 source README](https://github.com/nemarDatasets/on005512) explains
that the separate `cmi_bids_NC` release is not hosted on OpenNeuro/NEMAR. The
[NEMAR R8 page](https://nemar.org/dataset/on005512) and the corresponding R9–R11
pages explicitly identify CC BY-SA 4.0 and the derivative-sharing condition.
The [official MPI-LEMON page](https://fcon_1000.projects.nitrc.org/indi/retro/MPI_LEMON.html)
identifies PDDL. The
[Dortmund derivative repository](https://github.com/MindSpaceLab/Aperiodic_Test_Retest_5year)
contains its MIT notice.

Detailed source identification, hashes, and distinctions between replay and raw
re-extraction are in [docs/DATA_SOURCES_AND_TERMS.md](docs/DATA_SOURCES_AND_TERMS.md).

