# Observed Dunkelflaute in CAISO, 2019–2025

How often did CAISO experience sustained low wind and solar generation, what weather accompanied those episodes, and did they coincide with high demand?

The study uses EIA hourly generation and demand, estimated monthly operating capacities, and ERA5 weather at the five highest-producing wind plants, five highest-producing solar plants, and five metro-area weather points.

| Event screen | Observed episodes |
| --- | ---: |
| Both wind and solar below 20% of estimated capacity for more than 24 consecutive hours | 2 |
| Combined 48-hour mean below 6% of estimated capacity | 1 |
| Lowest 5% of complete 48-hour combined capacity-factor averages | 50 |

Both episodes under the 20% rule occurred in December 2019. The episode under the 6% rule overlapped the first of those events. Neither reference catalogue overlapped CAISO's top 5% of hourly demand. The weather comparisons characterize observed episodes in CAISO's reporting footprint. They do not estimate future outage risk.

- [Figure gallery with 21 figures](results/figures)
- [Study methods, interpretation, and full reproduction commands](docs/observed_caiso_2019_2025.md)
- [Event catalogues, monthly capacity, and weather and demand comparisons](results/tables/caiso_observed)
- [Source and output checksums](results/tables/caiso_observed/checksums.sha256)

To run the computational checks with Python 3.11:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```
