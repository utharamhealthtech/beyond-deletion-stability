# Data sources, attribution and redistribution

Terms checked on **27 November 2026**. This record separates the sources used in the frozen analysis from broader datasets that share the same study name. The repository's software licence does not replace the licences of third-party data.

## Sources used in the paper

| Material | Frozen study source | Public source terms | Release treatment |
| --- | --- | --- | --- |
| Dortmund raw EEG | Dortmund Vital Study, OpenNeuro `ds005385`; the derivative source paper cites version `1.0.2` | CC0 for the raw EEG. The current NEMAR mirror points to OpenNeuro `1.0.3`; that is not evidence that a later version was used in this study. | Cite the original dataset and preserve the actual acquisition version in the frozen provenance. |
| Dortmund spectral derivatives | MindSpaceLab `Aperiodic_Test_Retest_5year`, the repository accompanying Politanskaia et al. (2026) | The repository publishes an MIT licence with copyright notice for Douglas Angus (2026). Its `Results/` directory contains processed spectral parameters. | Preserve the source licence notice with copied material and cite both the derivative publication and the underlying Dortmund data. Do not describe supplied spectral derivatives as raw EEG newly processed by this study. |
| LEMON EEG | FCP/INDI MPI-LEMON release | Open Data Commons Public Domain Dedication and Licence, PDDL v1.0 | Preserve the source identifier, acquisition manifest and attribution. Prepared derivatives can be shared. |
| HBN R8 | NEMAR `on005512`, version `v1.0.0` | CC BY-SA 4.0 | Share prepared EEG derivatives under CC BY-SA 4.0, with attribution and a description of changes. |
| HBN R9 | NEMAR `on005514`, version `v1.0.0` | CC BY-SA 4.0 | Same as R8. |
| HBN R10 | NEMAR `on005515`, version `v1.0.0` | CC BY-SA 4.0 | Same as R8. |
| HBN R11 | NEMAR `on005516`, version `v1.0.0` | CC BY-SA 4.0 | Same as R8. |

The study's Supplement S1 identifies these four HBN releases and versions. Each corresponding NEMAR release page explicitly identifies CC BY-SA 4.0 and the requirement to share derivatives under that licence. The retrieved extraction code also pins its data base URL to the corresponding `v1.0.0` NEMAR release. The numeric suffix does not itself determine the HBN release number.

This document records licence findings. File-specific manifests and checksums determine which bytes are actually included and verified in the reproducibility release.

### Pinned Dortmund derivative source

The recovered frozen acquisition manifest pins the source repository to commit
`e056acf5244f1b0becfc82591736031431f59ab3`. The following hashes were checked against
the recovered source bytes on 27 November 2026:

| Source file at that commit | SHA-256 |
| --- | --- |
| `Results/fooof_params_dict_EyesClosed_1_pre.npy` | `a8e97a52ca03349321e442b9f39a81d6777ed91bad37c9d6ad010a6ebb256a16` |
| `LICENSE` | `4c128caa0c82f71422fb5a1eb53649d5f5b40625c001f76de5a6a88212f0f76f` |

The source manifest also records the hashes and pinned URLs for demographic,
channel-quality and epoch-count metadata. The main frozen scoring input is
`dortmund_reference.npz`, SHA-256
`c1bf91750498d8396c691e11a848eeba76b671e89ebb7c1287d24ae6387dd00d`.
These are distinct stages: upstream spectral parameters, prepared features,
and the fitted reference used for scoring.

## HBN: why the exact release matters

The general Child Mind Institute HBN portal describes two classes of data: most imaging data under CC BY 4.0 and a noncommercial participant subset under CC BY-NC-SA 4.0. It identifies that subset through the public metadata's `Commercial_Use` field. This broader statement should not be confused with the more specific BIDS release actually used here.

The NEMAR HBN release repository explains that the **NC release is separate**, at `cmi_bids_NC`, and is not hosted on OpenNeuro/NEMAR. It identifies the hosted HBN-EEG releases as CC BY-SA 4.0. The frozen study used the named NEMAR R8–R11 releases, not the NC release.

The HBN FAQ separately says that EEG, MRI and eye-tracking can be accessed without the full phenotypic Data Use Agreement. Access to the full phenotypic dataset uses a different agreement. Public availability of EEG is therefore not permission to publish a private phenotype export or a merged clinical dataset.

For this release, use only the frozen EEG-derived features needed for the reported computations. Do not add full phenotypic tables, diagnosis records, private hospital data, or data from `cmi_bids_NC`. Retain public dataset subject identifiers where required to verify splits and reproduce deterministic subject ordering; do not call those identifiers anonymous or use them to identify people.

## What can be released

| Artifact | Treatment |
| --- | --- |
| Original analysis code, new wrappers and tests | A separate software licence may cover code authored for this project. Preserve notices on any copied third-party code. |
| Prepared HBN EEG feature records, mask-level or person-level derived outputs | Treat as CC BY-SA 4.0 derivatives of the named NEMAR releases. Include source release/version, feature description, changes, licence link and source citations. |
| Frozen HBN normalisation values, selected pairs, fitted coefficients and calibration artifacts | Publish as reproducibility artifacts. Conservatively keep these data-derived artifacts with the CC BY-SA 4.0 material; do not make an unsupported claim that model parameters erase all source obligations. |
| LEMON prepared features | Source PDDL permits reuse and redistribution. Retain attribution and the transformation record for scientific provenance. |
| Dortmund prepared inputs/results | Retain both the raw source's CC0 provenance and the derivative repository's MIT notice where its material is copied. Record any conversion or selection applied by this study. |
| Aggregate study results and figures | Publish with precise denominators and provenance. Mark HBN-derived result artifacts consistently with the HBN data licence. Publication of aggregates is not, by itself, a rerun of the underlying analysis. |
| Raw EEG recordings | No raw recordings are needed in the lightweight prepared-data repository. Direct researchers to the pinned upstream data and retain the extraction code. |
| Full HBN phenotype exports, NC-release data or identifiable hospital records | Outside this release. Their terms and privacy context cannot be replaced by the code licence. |

CC BY-SA 4.0 allows redistribution and adaptation, including commercial reuse, subject to its attribution and ShareAlike conditions. The derivative data must not be placed solely under MIT or a blanket noncommercial licence. Licence notices should also avoid implying endorsement by dataset authors. CC0 and PDDL do not remove unrelated privacy or personality rights.

## Attribution and change notice

Each prepared HBN data directory should carry a notice equivalent to:

> Derived from the Healthy Brain Network EEG NEMAR release identified in the adjacent source manifest, version v1.0.0, by Shirazi, Franco, Hoffmann, Esper, Truong, Delorme, Milham and Makeig (2026). These are extracted bipolar alpha-power and quality-control features and/or subsequent frozen-analysis outputs; they are not the source EEG recordings. Changes are described in the extraction code and protocol. Distributed under CC BY-SA 4.0. The source authors do not endorse this analysis.

Use the exact dataset DOI for each release:

- R8: <https://doi.org/10.82901/nemar.on005512>
- R9: <https://doi.org/10.82901/nemar.on005514>
- R10: <https://doi.org/10.82901/nemar.on005515>
- R11: <https://doi.org/10.82901/nemar.on005516>

Also cite Alexander et al., *An open resource for transdiagnostic research in pediatric mental health and learning disorders* (2017), <https://doi.org/10.1038/sdata.2017.181>, and the HBN-EEG dataset paper requested by the source README, <https://doi.org/10.1101/2024.10.03.615261>. The repository should record the cited version; do not silently replace a preprint citation with an unverified publication.

For Dortmund, cite Getzmann et al. (2024), <https://doi.org/10.1038/s41597-024-03797-w>, and Politanskaia et al. (2026), <https://doi.org/10.1093/cercor/bhag113>. For LEMON, cite Babayan et al. (2019), <https://doi.org/10.1038/sdata.2018.308>.

## Reproduction if prepared data are absent

A public code-and-aggregate repository remains possible if a prepared source file has not yet been recovered or its exact provenance cannot be confirmed. It should then identify the missing reproduction level and provide the upstream acquisition/extraction route. It must not describe comparison with archived tables as reproduction from participant inputs.

For the verified NEMAR R8–R11 sources, the published licence itself supports sharing the necessary EEG-derived feature records. A blanket decision to withhold all HBN derivatives is not required by the sources checked here.

## Official sources checked

1. [NEMAR HBN R8](https://nemar.org/dataset/on005512), [R9](https://nemar.org/dataset/on005514), [R10](https://nemar.org/dataset/on005515), and [R11](https://nemar.org/dataset/on005516): exact release and licence declarations.
2. [NEMAR R8 source repository](https://github.com/nemarDatasets/on005512): README, “Release NC” and “Copyright and License”; describes the NC release separately from hosted releases.
3. [HBN MRI and EEG data portal](https://fcon_1000.projects.nitrc.org/indi/cmi_healthy_brain_network/MRI_EEG.html): broader HBN licensing and public acquisition routes.
4. [HBN FAQ](https://fcon_1000.projects.nitrc.org/indi/cmi_healthy_brain_network/FAQ.html): distinction between open imaging and DUA-controlled full phenotypic access.
5. [LEMON official FCP/INDI page](https://fcon_1000.projects.nitrc.org/indi/retro/MPI_LEMON.html): PDDL declaration and upstream download instructions.
6. [Dortmund source repository](https://github.com/MindSpaceLab/Aperiodic_Test_Retest_5year) and its [MIT licence](https://github.com/MindSpaceLab/Aperiodic_Test_Retest_5year/blob/main/LICENSE): source derivatives/code and copyright notice.
7. [Dortmund NEMAR mirror](https://nemar.org/dataset/on005385): raw dataset CC0 declaration and link to OpenNeuro; current mirror metadata is not the frozen analysis provenance.
8. [CC BY-SA 4.0 legal text](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en), [PDDL v1.0](https://opendatacommons.org/licenses/pddl/1-0/), and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

No new participant consent, ethics approval, dataset-owner endorsement, or clinical validation is asserted by this release.
