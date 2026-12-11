# Rainfall and retail maize prices in Kenyan markets

## Overview

This project asks whether rainfall shocks raise retail maize prices in Kenyan markets, and
with what delay. I match monthly WFP retail maize prices (2006–2026) for markets with long
price histories to CHIRPS satellite rainfall at each market's coordinates. I turn rainfall
into a standardised anomaly (wetter or drier than usual for that month of the year) and
estimate a distributed-lag panel regression with market and month fixed effects. A wider
sample and (planned) a second price source are used as robustness checks. The repository
rebuilds every table and figure in the paper from the raw data with one command.

## Requirements

- Python 3.12 (update to the version you actually run; give it in `submission.txt` too)
- Packages: see `requirements.txt` (pandas, numpy, matplotlib, statsmodels, rasterio,
  requests, jinja2). Exact versions: **TODO – replace the lower bounds in
  `requirements.txt` with `pip freeze` output after the first full run.**
- No proprietary software. An internet connection is needed for the CHIRPS download
  (about 250 files, roughly 1 GB in total, cached in `data/raw/chirps_cache/`).
- Tested on: **TODO** (operating system, Python version).

Setup (example with `uv`):

```
uv venv
uv pip install -r requirements.txt
```

## Data

| Source | What | Where stored | Access |
|---|---|---|---|
| WFP Food Prices for Kenya, via HDX: https://data.humdata.org/dataset/wfp-food-prices-for-kenya | Market-level prices for many commodities, Jan 2006 – Oct 2026. Provided by the World Food Programme; underlying sources include the Ministry of Agriculture and the National Drought Management Authority. | `data/raw/wfp_food_prices_ken.csv` (committed snapshot) | Accessed 2 December 2026 (**confirm date**). The live file is updated monthly; the committed snapshot is what the paper uses. |
| CHIRPS v2.0 monthly rainfall, Africa: https://data.chc.ucsb.edu/products/CHIRPS-2.0/ (Climate Hazards Center, UC Santa Barbara) | 0.05° gridded monthly rainfall in mm. Funk et al. (2015), https://doi.org/10.1038/sdata.2015.66. Public domain (CC0). | Downloaded by `code/00_download_data.py` into `data/raw/chirps_cache/` (git-ignored); the extracted values are in `data/derived/rainfall_monthly.csv` | Accessed: **TODO – date of your first download** |

CHIRPS files are not committed because of their size. The `data_included` field in
`submission.txt` is therefore `download`. The download URL pattern in `config.py` should be
checked on your first run: **TODO – confirm it works and delete this note.**

## How to run

From the repository root:

```
python run_all.py
```

Expected run time: **TODO** (the first run is dominated by the CHIRPS download; later runs
reuse the cache and take about a minute). `python run_all.py --skip-download` skips the
download step if all files are already cached. No paths need to be edited: everything is
relative to the repository root.

## Output map

| Paper item | Produced by | Saved to |
|---|---|---|
| Table 1: Sample construction (price data) | `code/01_clean_prices.py` | `output/tables/sample_construction.tex` |
| Table 2: Merge with rainfall | `code/03_build_panel.py` | `output/tables/panel_construction.tex` |
| Table 3: Summary statistics | `code/04_descriptives.py` | `output/tables/summary_stats.tex` |
| Table 4: Markets in the sample | `code/04_descriptives.py` | `output/tables/market_list.tex` |
| Table 5: Main results | `code/05_estimate.py` | `output/tables/results_main.tex` |
| Figure 1: Markets reporting per year | `code/04_descriptives.py` | `output/figures/fig1_markets_per_year.png` |
| Figure 2: Prices and rainfall anomalies, three longest series | `code/04_descriptives.py` | `output/figures/fig2_price_rain_examples.png` |
| Figure 3: Lag coefficients | `code/05_estimate.py` | `output/figures/fig3_lag_coefficients.png` |

Numbering and the final list must match the paper exactly: update this table as the paper
changes.

## Use of AI tools

I used Claude (Anthropic) to help plan the project and to draft the initial repository
structure and scripts. **TODO – edit this to be accurate and specific once you finish: say
which parts you changed, how you tested each script, and confirm you understand every line
(the brief makes you responsible for all submitted code).**

## Repository structure

```
run_all.py            single entry point
code/                 00 download, 01 clean prices, 02 extract rainfall, 03 build panel,
                      04 descriptives, 05 estimation; config.py holds all settings
data/raw/             original data (WFP snapshot; CHIRPS cache is git-ignored)
data/derived/         created by the code
output/tables/        all tables (.csv and .tex)
output/figures/       all figures
paper/                paper source and compiled paper.pdf
```

## Project status (delete this section before submission)

Working: download, cleaning (with observation-count log), rainfall extraction, panel
construction, descriptives, baseline estimation. Tested on the real WFP file; rainfall
steps were tested on synthetic rasters only, so no real results exist yet.

To do:
1. Run `code/00_download_data.py` for real and check the CHIRPS URL pattern and file sizes.
2. Inspect the rainfall extraction for a couple of markets against known wet/dry months.
3. Replace clustered standard errors with a wild cluster bootstrap (15–19 clusters).
4. Robustness: alternative label rule (mean instead of priority), robustness sample,
   dropping pre-2015 years, second price source (FEWS NET).
5. Write the paper and finalise this README (Output map, versions, AI-tools section).
