# Rainfall and retail maize prices in Kenyan markets

## Overview

This project asks whether rainfall shocks change retail maize prices in Kenyan markets, and
with what delay. I match monthly WFP retail maize prices (2006–2026) for markets with long
price histories to CHIRPS satellite rainfall at each market's coordinates. Rainfall is turned
into a standardised anomaly (wetter or drier than usual for that month of the year), and I
estimate a distributed-lag panel regression of log price on current and lagged anomalies,
with market and month fixed effects. Because only 15–19 markets are available, inference
uses a wild cluster bootstrap as well as ordinary clustered standard errors, and the result
is tested against a smoother lag structure, alternative sample and price definitions, and
dropping each market in turn. One command rebuilds every table and figure in the paper from
the raw data.

## Requirements

- **Python 3.14** (record the exact version with `python --version`; it is also in
  `submission.txt`). Developed and run on Windows.
- **Packages:** listed in `requirements.txt` (pandas, numpy, matplotlib, statsmodels,
  patsy, rasterio, boto3, tifffile, requests, jinja2). **TODO: replace the lower bounds in
  `requirements.txt` with exact versions from `python -m pip freeze`, then rerun once to
  confirm it still works.**
- `rasterio` reads the rainfall files. If it cannot be loaded (some locked-down Windows
  machines block its bundled libraries), the code falls back to `tifffile`, which gives
  identical values (the same cell-lookup rule is used by both readers).
- Regressions import `OLS` directly rather than through `statsmodels.formula.api`, because
  that module also loads a compiled component that Windows Application Control blocked on
  one machine; nothing in the project needs it.
- No proprietary software. An internet connection is needed on the first run to download
  the rainfall files: about 250 files, roughly 1.5 GB, cached in `data/raw/chirps_cache/`
  (git-ignored). Set the environment variable `CHIRPS_CACHE_DIR` to store them elsewhere.

Setup (from the repository root):

```
python -m venv .venv
source .venv/Scripts/activate        # Windows Git Bash; on macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Data

| Source | What | Where stored | Accessed |
|---|---|---|---|
| **WFP Food Prices for Kenya**, via the Humanitarian Data Exchange: https://data.humdata.org/dataset/wfp-food-prices-for-kenya | Market-level food prices, 15 Jan 2006 – 15 Oct 2026 (29,298 rows, 227 markets). Provided by the World Food Programme; underlying sources include the Ministry of Agriculture and the National Drought Management Authority. | `data/raw/wfp_food_prices_ken.csv` (committed snapshot, never modified) | 2 December 2026 **(confirm)**. The live file is updated regularly; the snapshot is what the paper uses. |
| **CHIRPS v2.0 monthly rainfall, Africa** (Climate Hazards Center, UC Santa Barbara), obtained from Digital Earth Africa's public AWS copy: `s3://deafrica-input-datasets/rainfall_chirps_monthly/` (region af-south-1, anonymous access); registry page https://registry.opendata.aws/deafrica-chirps/. Citation: Funk et al. (2015), https://doi.org/10.1038/sdata.2015.66. Public domain (CC0). | Monthly rainfall in mm on a 0.05° grid, files named `chirps-v2.0_YYYY.MM.tif`. Used: July 2005 – October 2026. | Downloaded by `code/00_download_data.py` into `data/raw/chirps_cache/` (git-ignored). Extracted values: `data/derived/rainfall_monthly.csv`. | **TODO: date of your first download** |

Notes on the data:

- The original CHC server (data.chc.ucsb.edu) timed out from the cloud environment used
  during development, so the Digital Earth Africa copy is used. It is the same CHIRPS
  product; I did not compare it file by file against the CHC original.
- Of the 256 months from July 2005 to October 2026, **252 are available**. Four months are
  missing from this source: July 2022, December 2023, July 2024 and August 2024. Because
  the model uses rainfall lags of up to six months, each missing month removes the
  following seven months of observations. The loss is reported in
  `output/tables/panel_construction.tex` (main sample: 1,364 to 1,252 observations).
- The `data_included` field in `submission.txt` is `download`, because the rainfall files
  are not committed.

## How to run

From the repository root, with the environment activated:

```
python run_all.py
```

Expected run time: about 1 to 7 minutes with the rainfall files already downloaded (1.2
minutes on the second test machine; 7.1 minutes in the first, newly created environment).
**TODO: re-time this in the fresh-clone test and put the final figure here and in
`submission.txt`.** The first run also downloads about 1.5 GB of rainfall files, so allow
extra time. `python run_all.py --skip-download` skips the download step. No file paths need
to be edited: everything is relative to the repository root. The WFP data is read from the
committed snapshot, so the results do not change when the live HDX file is updated.

Steps run by `run_all.py`:

| Script | Purpose |
|---|---|
| `00_download_data.py` | Obtain raw data (WFP snapshot check; CHIRPS download) |
| `01_clean_prices.py` | Build the retail maize price sample, with an observation-count log |
| `02_extract_rainfall.py` | Rainfall at each market's coordinates |
| `03_build_panel.py` | Merge, rainfall anomalies and lags |
| `04_descriptives.py` | Summary statistics and descriptive figures |
| `05_estimate.py` | Baseline distributed-lag regression |
| `06_bootstrap.py` | Wild cluster bootstrap p-values |
| `07_smooth_lags.py` | Smoother lag structure |
| `08_robustness.py` | Robustness specifications and leave-one-market-out |

Helper modules: `config.py` (all settings), `utils.py` (table export), `chirps_reader.py`
(raster reading), `models.py` (regression helpers), `wcr.py` (bootstrap).

## Output map

| Paper item | Produced by | Saved to |
|---|---|---|
| Table 1: Sample construction (price data) | `code/01_clean_prices.py` | `output/tables/sample_construction.tex` |
| Table 2: Merge with rainfall and lag availability | `code/03_build_panel.py` | `output/tables/panel_construction.tex` |
| Table 3: Summary statistics | `code/04_descriptives.py` | `output/tables/summary_stats.tex` |
| Table 4: Markets in the sample | `code/04_descriptives.py` | `output/tables/market_list.tex` |
| Table 5: Main results | `code/05_estimate.py` | `output/tables/results_main.tex` |
| Table 6: Wild cluster bootstrap p-values | `code/06_bootstrap.py` | `output/tables/results_bootstrap.tex` |
| Table 7: Smoother lag structure | `code/07_smooth_lags.py` | `output/tables/results_smooth.tex` |
| Table 8: Robustness specifications | `code/08_robustness.py` | `output/tables/results_robustness.tex` |
| Table 9: Leave-one-market-out | `code/08_robustness.py` | `output/tables/results_leave_one_out.tex` |
| Figure 1: Markets reporting per year | `code/04_descriptives.py` | `output/figures/fig1_markets_per_year.png` |
| Figure 2: Prices and rainfall anomalies, three longest series | `code/04_descriptives.py` | `output/figures/fig2_price_rain_examples.png` |
| Figure 3: Lag coefficients (main sample) | `code/05_estimate.py` | `output/figures/fig3_lag_coefficients.png` |
| Figure 4: Lag-6 coefficient dropping each market | `code/08_robustness.py` | `output/figures/fig4_leave_one_out.png` |

Each table is also saved as `.csv` in the same folder. **Table and figure numbers must match
the final paper: update this table whenever the paper changes.**

## Use of AI tools

I used Claude (Anthropic) during this project for: planning the project and timetable;
drafting the initial repository structure and analysis scripts (including the wild cluster
bootstrap); and debugging (the download source, the Windows library blocks, the cell-lookup
rule for markets on grid-cell edges). I ran every script myself on my own machine. I checked
the rainfall values against known drought and flood periods (2016–17 and 2018), and the
bootstrap implementation was checked against statsmodels and against brute-force refits.
**TODO: edit this paragraph so it is exactly true: say which parts you rewrote, which
checks you ran yourself, and add any further use (for example drafting text). The brief
holds you responsible for every line of submitted code, so make sure you can explain each
script.**

## Method in brief

- **Sample:** retail maize grain, KES per kg, one price per market-month. Where several
  maize labels overlap, the first in the priority list in `config.py` is kept. Main sample:
  markets with at least 48 monthly prices (15 markets); wider sample: at least 36 (19).
- **Rainfall anomaly:** CHIRPS rainfall in the grid cell containing the market, standardised
  within market and calendar month (z-score), so it measures "wetter or drier than usual for
  the time of year". Lags are taken on the full monthly grid, so a missing month gives a
  missing lag.
- **Model:** log price on anomalies at lags 0–6, with market and month fixed effects.
  Standard errors are clustered by market, with t(G−1) critical values.
- **Inference:** a restricted wild cluster bootstrap-t (Webb weights, 9,999 replications,
  seed in `config.py`) is reported next to the clustered p-values.
- **Robustness:** a smoother lag structure; overlapping labels averaged; actual (not
  aggregated) prices only; 2015 onwards; the wider sample; dropping each market in turn.

## Limitations to keep in mind

- Few markets: 15 in the main sample and 19 in the wider sample, and the set of reporting
  markets changes over time. Before 2015 only about four markets report per month.
- **Fewer independent rainfall locations than markets.** The five Kakuma and Kalobeyei
  markets lie within about 10 km of each other and the two Dadaab markets about 11 km apart,
  so the 15 main-sample markets cover roughly 10 independent rainfall sites. Clustering is
  by market; site-level clustering is listed under "Project status".
- **Many markets appear to be refugee-settlement markets** (Kakuma, Kalobeyei, Dadaab; judged
  from their names), where prices are shaped by aid and supply chains as well as local
  rainfall. Results may not generalise to maize-growing areas.
- The rainfall effect appears at a single lag (six months) and not as a smooth pattern; the
  sum of lags is imprecise and sensitive to dropping individual markets (Table 9).
- Missing rainfall months (see Data) reduce the usable sample by about 8% (main) and 10%
  (wider sample).
- Many market coordinates (rounded to two decimals) sit exactly on a cell edge of the
  0.05° rainfall grid. A fixed rule assigns them to the cell to the east and south
  (`code/chirps_reader.py`).
- WFP price flags include `aggregate` as well as `actual` observations; both are kept in
  the main analysis, and the actual-only subsample is a robustness check.

## Repository structure

```
run_all.py            single entry point
code/                 numbered scripts 00-08, plus config.py, utils.py, chirps_reader.py,
                      models.py, wcr.py
data/raw/             original data (WFP snapshot; rainfall cache is git-ignored)
data/derived/         created by the code
output/tables/        all tables (.csv and .tex)
output/figures/       all figures
paper/                paper source and compiled paper.pdf
```

## Project status (delete this section before submission)

Done: full pipeline runs end to end on the real data; rainfall values checked against the
2016–17 drought and 2018 wet season; baseline results; wild cluster bootstrap; smoother lags;
robustness checks and leave-one-out (Tables 5–9, Figures 3–4).

To do:
1. Site-level clustering (group markets within about 25 km) and rerun the bootstrap.
2. Longer lags (up to 12) to see whether the lag-6 effect is a single-lag spike.
3. Robustness excluding the refugee-settlement markets.
4. Optional: a second price source (FEWS NET).
5. Write the paper; finalise this README (exact package versions, access dates, run time,
   AI-tools section).
6. Fresh-clone test: clone into a new folder, install the requirements, and run it
   following only this README.