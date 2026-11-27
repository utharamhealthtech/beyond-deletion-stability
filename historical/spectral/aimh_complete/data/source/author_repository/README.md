# Long-term Reliability of Aperiodic and Periodic EEG Features

Reanalysis of the [Dortmund Vital Study](https://doi.org/10.18112/openneuro.ds005385.v1.0.2) resting-state EEG dataset examining the five-year test-retest reliability of aperiodic and periodic EEG measures across the adult lifespan.

## Overview

Raw EEG data are preprocessed (resampling, ICA artefact removal, epoch rejection) and paramatarized into aperiodic (exponent, offset) and periodic (alpha frequency, alpha amplitude) components using FOOOF. Spatial clusters are derived via PCA and k-means, and reliability is assessed with intraclass correlation coefficients (ICCs). Hierarchical linear models test effects of age, sex, and time.

## Structure

- `notebooks/IfAdo_preprocessing.ipynb` -- EEG preprocessing, FOOOF parameterisation, and spatial clustering (Python)
- `notebooks/IfAdo_analyses.Rmd` -- hierarchical linear models and statistical analyses (R)
- `src/` -- Python modules for preprocessing, utilities, and visualisation
- `Results/` -- processed FOOOF parameters, cluster-level CSV files for HLM, and ICC results
- `notebooks/` -- also contains the outputs of diagnostics and data cleaning steps.

## Requirements

- Python 3.12+ (see `pyproject.toml` for dependencies)
- R (for hierarchical linear models)
