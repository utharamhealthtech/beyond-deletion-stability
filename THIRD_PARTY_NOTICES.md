# Third-party notices

## Dortmund spectral derivatives

Files copied from `MindSpaceLab/Aperiodic_Test_Retest_5year` retain the upstream
MIT licence and copyright (c) 2026 Douglas Angus. The complete notice is preserved
beside the retained source files under
`historical/spectral/aimh_complete/data/source/author_repository/`.
The exact commit and file hashes are identified in the provenance records.

## HBN EEG releases

Prepared EEG features, frozen data-derived parameters and derivative results from
NEMAR `on005512`, `on005514`, `on005515`, and `on005516` retain CC BY-SA 4.0.
See [DATA_LICENSES.md](DATA_LICENSES.md) for the versioned sources, credits,
transformation description and licence link.

## MNE Python and HydroCel geometry

The original HBN code calls
`mne.channels.make_standard_montage('GSN-HydroCel-129')`. The omission extension
preserves the standard-montage resource and normalized E1–E128 coordinates so
that inference can be replayed without reconstructing the geometry. Original
software attribution: the MNE-Python contributors; BSD licence. See
https://github.com/mne-tools/mne-python and the included
[MNE 1.11.0 licence notice](LICENSES/MNE-BSD-3-Clause.txt).

The original environment specified `mne>=1.8,<2` rather than an exact version.
The November 18 geometry export used MNE 1.13.2. The present full-evaluator replay
uses MNE 1.11.0, whose normalized coordinates were verified byte-identical to that
export (SHA-256 `46d72c6fb0096d179f69d2bd60916fe3850b83cfa48296d684961c3892d0d7dd`).
This is a verified reproduction environment, not a claim of an identical original
software environment.

## Springer conference class

`paper/manuscript/llncs.cls` is the unchanged conference-supplied Springer class
version 2.22, dated 5 September 2022. Original notices remain inside the file.
The [official release announcement for version 2.22](https://ctan.org/ctan-ann/id/mailman.324.1662476558.3715.ctan-ann@ctan.org?lang=en)
identifies its licence as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The study's MIT licence does not relicense this template. The archived manuscript uses this class to preserve its layout;
no publisher acceptance is implied.

## Other dependencies

NumPy, pandas, SciPy, scikit-learn, Matplotlib and optional report-building
dependencies are installed from their own distributions under their own licences.
Their implementations are not vendored or relicensed by this repository.
