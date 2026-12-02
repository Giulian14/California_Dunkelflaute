# CAISO Dunkelflaute figure gallery

Figures cover CAISO's 2019–2025 record. The joint 20% rule, combined 6% rule, and exploratory lowest-5% screen are evaluated individually. Their episodes can overlap. ERA5 is used for the meteorological comparisons. Event timing is identified from reported generation and estimated capacity.

![ERA5 wind and sunlight during the two strict December 2019 events](13_weather_during_both_strict_events.png)

## Generation and demand

| Figure | What it shows |
| --- | --- |
| [01 · Weather sampling map](01_weather_site_map.png) | ERA5 grid points for the five wind plants, five solar plants, and five metro-area temperature points. The California outline is from U.S. Census Bureau TIGERweb's 2026 States layer, generalized for display. |
| [02 · Monthly operating capacity](02_monthly_capacity.png) | The wind and solar nameplate capacity estimates used as denominators. |
| [03 · Annual generation and share of demand](03_annual_energy_and_demand_share.png) | Wind and solar TWh and combined generation as a share of CAISO demand, using hours with all three series present. |
| [04 · Monthly capacity factors](04_monthly_capacity_factors.png) | Seasonal and year-to-year changes in average wind and solar capacity factors. |
| [05 · Demand and generation heatmaps](05_demand_and_generation_heatmaps.png) | Median gross demand, net load, and wind and solar generation by month and Pacific hour. |
| [06 · Seasonal net load profiles](06_seasonal_net_load_profiles.png) | Median net load and the middle half of hourly observations by season and Pacific hour. |

## Event detection and timing

| Figure | What it shows |
| --- | --- |
| [07 · Event timeline](07_event_timeline.png) | When the three event rules identified episodes across the seven-year record. |
| [08 · Annual counts and hours](08_annual_counts_and_hours.png) | How often the episodes started and how many hours they covered each year. Each panel has its own vertical scale. |
| [09 · Month of event onset](09_month_of_event_onset.png) | The concentration of identified lulls in the cooler months. |
| [10 · Event duration](10_event_duration.png) | The observed duration of every episode under each definition. |
| [11 · Rolling capacity factor distribution](11_rolling_capacity_factor_distribution.png) | The full 48-hour mean distribution and an expanded view of the low-output tail. |
| [12 · Joint wind and solar output](12_joint_wind_solar_output.png) | Where observed hours fall relative to the joint 20% thresholds, with daylight and nighttime shown separately. |

## ERA5 weather

| Figure | What it shows |
| --- | --- |
| [13 · Weather during both strict events](13_weather_during_both_strict_events.png) | Wind speed and daylight irradiance at major plants during each December 2019 event, relative to matched non-event hours. |
| [14 · Weather during the exploratory lulls](14_weather_during_exploratory_lulls.png) | Matched wind and irradiance differences across the 50 episodes from the lowest-5% screen. |
| [15 · Event weather time series](15_event_weather_time_series.png) | Hour-by-hour mean and range of wind speed and irradiance across the five plants per technology. |
| [16 · Temperature at demand peaks](16_temperature_at_demand_peaks.png) | Matched 2 m temperature differences for all-year, summer, and winter high-demand hours. |
| [17 · Temperature and demand](17_temperature_and_demand.png) | The summer and winter distributions of hourly demand and simultaneous mean temperature across five metro-area points. |

## Grid exposure and case studies

| Figure | What it shows |
| --- | --- |
| [18 · Demand during renewable lulls](18_demand_during_renewable_lulls.png) | The distribution of demand in identified lulls compared with all observed hours and the top-5% threshold. |
| [19 · Demand duration curves](19_demand_duration_curves.png) | Ranked demand before and after subtracting wind and solar. The two series are ranked independently. |
| [20 · Duration and peak net load](20_duration_and_peak_net_load.png) | The peak residual demand and duration of every event. |
| [21 · December 2019 case studies](21_december_2019_case_studies.png) | Wind and solar capacity factors, demand, and net load during both strict events and the overlapping 72-hour episode. |

## Reproduce

First run the [study data and analysis commands](../../docs/observed_caiso_2019_2025.md#reproduce). Then run:

```bash
python scripts/plot_gallery.py --hourly /tmp/caiso/hourly_input.csv --capacity /tmp/caiso/capacity.csv --weather /tmp/caiso/weather --weather-sources /tmp/caiso/weather_sources.csv --tables /tmp/caiso/results --output /tmp/caiso/figure_gallery
```

Source data and event definitions are documented in [study methods](../../docs/observed_caiso_2019_2025.md). The map outline is a simplified derivative of the [U.S. Census Bureau TIGERweb States layer](https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0), California (GEOID 06), January 2026 vintage.
