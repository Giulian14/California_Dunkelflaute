# California Dunkelflaute

Graduate research for EN 530.637, Energy Meteorology, Johns Hopkins University.

How often does California experience prolonged periods of low wind and solar output, and how often do they coincide with extreme temperatures? The [study protocol](docs/study_protocol.md) defines a 2005–2024 analysis using a fixed reference fleet to isolate weather effects.

## Where the study stands

Full-grid results cover **January 2020**. The pilot uses hourly ERA5 weather data at 695 California grid centers, including state waters. A separately attributed five-cell rehearsal exercised adjacent-month and seasonal processing. Statewide event frequency and temperature overlap remain open.

| January result | Evidence |
| --- | --- |
| The original solar proxy flagged 545 of 743 hours below both 20% thresholds. There were 31 observed runs, 30 fully observed. The longest observed run was 19 hours. | [Pilot figures and tables](results/README.md) · [Raw-data reproduction](docs/full_workflow_verification.md) |
| Using modeled fixed-tilt PV, the hourly count fell to 502. The 50/50 wind–PV portfolio had no complete 48-hour average below 6%. | [Event-definition and capacity-mix sensitivity](docs/event_comparison.md) |
| The matched January wind subset had an observed nominal monthly capacity factor of 16.92%. The nearest-grid IEC II model was bounded at 9.85–11.06%. | [Wind-site comparison](docs/wind_site_diagnostics.md) |
| The matched fixed-tilt PV subset had an observed monthly capacity factor of 15.00%, versus 18.53–19.74% modeled. These wind and solar bounds reflect missing-hour uncertainty. | [PV comparison and seasonal rehearsal](docs/pre_expansion_checks.md) |

The next step is to check the expanded ERA5 inputs and compare wind and PV models against matched generation in winter and summer, with January and July 2021 generation reserved for evaluation. See the [limited validation downloads](docs/limited_validation_download.md) and [readiness checklist](docs/expansion_readiness.md). The full 2005–2024 request plan is still a draft.

## Run the project

Use Python 3.11.11 from the repository root. The complete dependency set includes the earlier pilot dependencies.

```bash
python -m pip install -r requirements-terrain.txt
python -m unittest discover -s tests -v
```

The committed processed CSVs are enough to rerun the original event detection and the modeled-PV event comparison:

```bash
python scripts/05b_align_hourly_resources.py
python scripts/06_detect_trial_periods.py
python scripts/08_compare_event_definitions.py --headless
```

See the [environment and raw-pilot instructions](docs/environment.md) to run the original workflow from NetCDF inputs. Keep raw data, archives, and Copernicus credentials outside Git.

## Find code, outputs, and methods

| Where | What it contains |
| --- | --- |
| [Scripts](scripts/) | Scripts 02–06 reproduce the original pilot, 07–17 cover model comparisons and observed-generation checks, and 18–23 cover continuity and validation preparation. Script 00 prepares the wind reference inventory. Unnumbered modules contain shared calculations. |
| [Processed data](data/processed/README.md) · [Reference inputs](data/reference/README.md) | Hourly series for replay, fleet inventories, turbine curves, and source records. |
| [Results](results/) · [Original pilot index](results/README.md) | Figures, tables, sensitivity scenarios, and run metadata. |
| [Research log](docs/research_log.md) · [Paper comparison](docs/paper_method_comparison.md) | Dated decisions, method differences, limitations, and links to detailed verification records. |

ERA5-derived outputs contain modified Copernicus Climate Change Service information (2026). Neither the European Commission nor ECMWF is responsible for any use of the Copernicus information or data. USGS 3DEP/EPQS supplies the terrain point reference. See [reference sources and attribution](data/reference/README.md).
