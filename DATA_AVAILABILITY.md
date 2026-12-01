# Data Availability and Reproducibility

This study used public-use data from the Study of Women's Health Across the Nation (SWAN), covering baseline through Visit 10, distributed by ICPSR.

The original datasets are available from ICPSR subject to its terms of use. Version-specific citations are provided in [DATA_SOURCES.md](DATA_SOURCES.md).

Participant-level data, individual predictions and original study documentation are not redistributed.

The repository provides analytical code, selected aggregate results and a synthetic-data demonstration. The demonstration illustrates the analytical methodology but does not reproduce the empirical SWAN results from the original source files.

## Code provenance

The analytical code derives from the study implementation, with additional input-validation safeguards added after the empirical analysis. Analytical consistency was checked using synthetic data and regression tests; these checks do not independently reproduce the empirical results.

## Acknowledgements

The author gratefully acknowledges the SWAN participants, investigators and research staff, and ICPSR for distributing the public-use datasets.

The original data collectors and distributing institutions bear no responsibility for the analyses or interpretations presented here.
