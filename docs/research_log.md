# Research log

## December 1, 2026

Completed the 2019–2025 observed CAISO analysis using EIA-930 hourly generation and demand, EIA-860 capacity estimates, EIA-923 plant ranks, and 15 ERA5 weather series. The [study methods and results](observed_caiso_2019_2025.md) document three event screens and the weather and demand comparisons. The [source manifests and output checksums](../results/tables/caiso_observed) identify inputs and outputs.

The CAISO extract has 61,368 hourly positions. Independent direct rolling-window calculations reproduced the 48-hour event-support flags. The wind, solar, and demand values for the reference-rule events matched the original EIA reports. The event counts describe observed output under the estimated capacities.

## December 2, 2026

Organized the repository around the observed CAISO analysis. Consolidated the window coverage calculation into the event analysis script, reduced the runtime dependencies, and verified that the published results reproduced from the same inputs.
