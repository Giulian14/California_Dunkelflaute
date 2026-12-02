# Observed wind and solar lulls in CAISO, 2019–2025

**Research question.** Did CAISO experience sustained periods of low wind and solar generation in 2019–2025, what weather accompanied them, and did they coincide with high demand?

## Design

- **Generation and demand.** EIA-930 adjusted hourly MW for respondent CISO, with UTC end labels and Pacific reporting dates. Missing generation breaks a run and invalidates a rolling window. Negative net generation remains as reported. For 2025, sum the numeric wind or solar categories with and without integrated storage and preserve a blank when neither category reports. Standalone storage is outside the wind–solar series. CAISO's reporting footprint and grid-visible generation define the study. Rooftop solar is typically outside the reported generation series.
- **Capacity estimates.** Reconstruct monthly nameplate MW from EIA-860 annual generator files for plants assigned to CISO, using records marked operating at year-end plus same-year retirements. Count a new unit starting in its reported commissioning month and omit it starting in its reported retirement month. Use the previous year's capacity before a documented uprate or derate when available. Use December for month-missing transitions. This is a proxy for the reporting fleet. It does not track hourly availability, monthly balancing-authority changes, metering differences or undated status changes. Repeat using each year's year-end inventory for all months as a sensitivity. Total solar includes solar thermal to match the reported technology category where possible.
- **Event definitions.** The Li et al. reference uses both source-specific capacity factors below 20% for more than 24 consecutive hours. For the Mockert-style reference, calculate the 48-hour trailing mean of combined output divided by installed wind plus solar capacity each hour. Merge the full hourly support of all windows below 6%. A separate exploratory screen uses the lowest 5% of complete 48-hour averages over all seven years, including ties. Report catalogues separately because they can overlap. Flag events whose boundaries are near missing data or record edges.
- **Weather.** Rank California plants reporting to CISO by total EIA-923 MWh in 2019–2025. Select the five highest wind plants and five highest PV plants using the appropriate prime mover and fuel. Obtain ERA5 100 m wind speed and preceding-hour irradiance via Open-Meteo at their nearest quarter-degree grid points. Use a 50 W/m² threshold on top-of-atmosphere radiation to select daylight hours for the irradiance comparison. These sites sample local weather during CAISO-wide events.
- **Demand.** Define high demand as the top 5% of all observed CAISO hourly demand and compare the temperature at five preselected metro-area weather points. A separate summer/winter split uses each season's 95th percentile. Los Angeles, San Diego, San Jose, Fresno and Sacramento are temperature proxies rather than separately metered demand series. Compare events or high demand to eligible non-target hours matching calendar year, month and Pacific clock hour. Require five comparison hours per stratum. Within an event, sum hourly demand minus wind and solar in MWh only when demand is available for every hour. This residual can be covered by other generation, storage or imports.
- **Interpretation.** Differences describe weather and demand that accompanied observed low renewable output. Curtailment, outages, plant siting and reporting changes can also affect generation. The analysis does not estimate failure probability or validate a weather-only forecast. Two strict events are too few to establish a general meteorological rule.

## Results

| Screen | Episodes | Event hours | Hours above the 95th-percentile demand threshold |
| --- | ---: | ---: | ---: |
| Both sources below 20% for more than 24 hours | 2 | 85 | 0 |
| Combined 48-hour mean below 6% | 1 | 72 | 0 |
| Lowest 5% of complete 48-hour means | 50 | 5,765 | 0 |

Both strict events occurred in December 2019. The first lasted 43 hours, from December 3 at noon to December 5 at 07:00 Pacific time. The second lasted 42 hours, from December 22 at 14:00 to December 24 at 08:00 Pacific time. The 72-hour event under the combined-output rule overlapped the first strict event. The lowest qualifying 48-hour mean was 4.55%. The annual end-of-year capacity sensitivity gave identical counts for both literature-based screens. The exploratory threshold was 13.19% combined capacity factor, with 46 episodes having complete boundary context. That screen produced 51 episodes in the year-end sensitivity.

During the two strict episodes, matched weather at all five wind sites was 0.57–1.03 m/s calmer at 100 m. Daylight irradiance at all five solar sites averaged 98–162 W/m² lower. At the five metro-area temperature points, the CAISO system’s highest demand hours were 1.76–4.23 °C warmer than matched hours. When the peak screen was run within winter only, all five locations were colder, by 0.28–1.51 °C. These are site-level descriptive comparisons.

The strict episodes’ peak net load was 29.05 GW. The amount of demand supplied from sources other than reported wind and solar summed to 1.046 and 0.997 TWh across the 43- and 42-hour episodes, respectively. Mean demand in the two strict episodes was 0.77 GW above matched December control hours, while all 85 hours stayed below the pooled high-demand threshold of 35.08 GW.

The lower-output hours all had wind and solar observations. EIA's reported and adjusted wind, solar and demand values agree for every hour in both reference-rule event catalogues. The CAISO input has 61,368 consecutive hourly positions, with 43 missing wind or solar pairs. An independent full-window calculation reproduced the union flags for the two 48-hour screens. The run used 15 audited ERA5 point series and selected weather data by UTC timestamp.

## Reproduce

The source manifest under [results/tables/caiso_observed](../results/tables/caiso_observed) provides hashes and URLs. Download EIA workbooks and balance files outside Git. Statewide ERA5 archives are unnecessary.

```bash
python -m pip install -r requirements-terrain.txt
python scripts/24_prepare_observed_caiso.py hourly --inputs /path/to/balance --output /tmp/caiso/hourly_input.csv
python scripts/24_prepare_observed_caiso.py capacity --inputs /path/to/inventories --output /tmp/caiso/capacity.csv
python scripts/24_prepare_observed_caiso.py sites --inputs /path/to/inventories --output /tmp/caiso/sites.csv
python scripts/26_fetch_caiso_site_weather.py --sites /tmp/caiso/sites.csv --output /tmp/caiso
python scripts/25_analyze_observed_caiso.py --hourly /tmp/caiso/hourly_input.csv --capacity /tmp/caiso/capacity.csv --weather /tmp/caiso/weather --weather-sources /tmp/caiso/weather_sources.csv --output /tmp/caiso/results
python scripts/27_plot_observed_caiso.py --series /tmp/caiso/results/hourly_caiso.csv --results /tmp/caiso/results --output /tmp/caiso/figures
```

Create the output directory before the first command. Use local inventory filenames `860_YYYY.zip` and `923_YYYY.zip`, and balance filenames `YYYY_Jan_Jun.csv` and `YYYY_Jul_Dec.csv`. The weather fetcher can replay data already stored under its output directory without network requests.

Sources include [EIA-930](https://www.eia.gov/electricity/930-content/about.html), [EIA-860](https://www.eia.gov/electricity/data/eia860/), [EIA-923](https://www.eia.gov/electricity/data/eia923/) and [Open-Meteo's Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api). Weather outputs contain modified Copernicus Climate Change Service information (2026). Neither the European Commission nor ECMWF is responsible for any use of Copernicus information or data. Open-Meteo data are available under [CC BY 4.0](https://open-meteo.com/en/licence). Event references are [Li et al. (2021)](https://doi.org/10.3390/en14206508) and [Mockert et al. (2023)](https://doi.org/10.1002/met.2141).
