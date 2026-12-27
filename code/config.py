"""Central settings: paths, sample rules, and parameters. Every script imports this,
so a change here (e.g. the minimum-months threshold) flows through the whole project."""
import os
from pathlib import Path

# All paths are relative to the repository root, so the project runs from any clone.
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DERIVED = ROOT / "data" / "derived"
TABLES = ROOT / "output" / "tables"
FIGURES = ROOT / "output" / "figures"
# Git-ignored; re-created by 00_download_data.py. Set the environment variable
# CHIRPS_CACHE_DIR to keep the ~1.5 GB of rasters elsewhere (e.g. local disk on Colab).
CHIRPS_CACHE = Path(os.environ.get("CHIRPS_CACHE_DIR", RAW / "chirps_cache"))

SEED = 20261202                            # used by anything stochastic (e.g. bootstrap)

# ---- Prices (WFP, via HDX) -------------------------------------------------
HDX_DATASET_ID = "wfp-food-prices-for-kenya"
WFP_FILE = RAW / "wfp_food_prices_ken.csv"  # committed snapshot, so results do not drift
                                            # when HDX updates the live file monthly

# Maize grain labels in the WFP file. When several labels exist for the same market and
# month, keep the first in this list (priority order; revisit as a robustness check).
MAIZE_LABELS = ["Maize (white)", "Maize", "Maize (white, dry)"]
PRICE_TYPE = "Retail"
UNIT = "KG"
CURRENCY = "KES"
EXCLUDE_PRICEFLAGS = ["forecast"]          # keep 'actual' and 'aggregate' observations

MIN_MONTHS_MAIN = 48                       # main sample: markets with >= 48 monthly prices
MIN_MONTHS_ROBUST = 36                     # wider sample used as a robustness check

# ---- Rainfall (CHIRPS v2.0, monthly, Africa) --------------------------------
# Source: Digital Earth Africa's public copy of CHC's CHIRPS-2.0 Africa monthly product on
# AWS S3 (anonymous access). The original CHC server (data.chc.ucsb.edu) timed out from
# Google Colab, which is why this mirror is used.
CHIRPS_BUCKET = "deafrica-input-datasets"
CHIRPS_PREFIX = "rainfall_chirps_monthly/"
CHIRPS_REGION = "af-south-1"
# Start 6 months before the first price month so lags exist for the earliest prices.
RAIN_START = "2005-07"
RAIN_END = "2026-10"                       # months not yet published are skipped and logged


def chirps_filename(month) -> str:
    """File name of one month's raster, e.g. chirps-v2.0_2020.01.tif."""
    return f"chirps-v2.0_{month.year}.{month.month:02d}.tif"


MAX_LAG = 6                                # rainfall anomaly lags 0..MAX_LAG months

# ---- Inference and robustness ------------------------------------------------
BOOT_REPS = 9999                           # wild cluster bootstrap replications
BOOT_BATCH = 500                           # replications processed at a time (memory)
POST_START = "2015-01-01"                  # robustness: drop the sparse early years
SITE_KM = 25                               # markets closer than this share one rainfall "site"
