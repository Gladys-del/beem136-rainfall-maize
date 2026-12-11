"""Step 2: read monthly CHIRPS rainfall (mm) at each market's coordinates.

Uses the single 0.05-degree grid cell containing the market (about 5.5 km). Rasters are
read from the cache filled by 00_download_data.py; nothing is downloaded here.
"""
import pandas as pd

import chirps_reader
import config

markets = pd.read_csv(config.DERIVED / "markets.csv")
coords = list(zip(markets["longitude"], markets["latitude"]))   # (x = lon, y = lat)
months = pd.date_range(config.RAIN_START, config.RAIN_END, freq="MS")
print(f"Raster reader: {chirps_reader.USING}")

frames, missing = [], []
for m in months:
    f = config.CHIRPS_CACHE / config.chirps_filename(m)
    if not f.exists():
        missing.append(m.strftime("%Y-%m"))
        continue
    vals = chirps_reader.sample_points(f, coords)
    frames.append(pd.DataFrame({"market_id": markets["market_id"], "month": m,
                                "rain_mm": vals}))

if not frames:
    raise SystemExit("No CHIRPS files found: run code/00_download_data.py first.")
rain = pd.concat(frames, ignore_index=True)
rain.to_csv(config.DERIVED / "rainfall_monthly.csv", index=False)
pd.Series(missing, name="missing_month").to_csv(
    config.DERIVED / "rainfall_missing_months.csv", index=False)
print(f"Rainfall: {len(rain)} market-months from {len(frames)} files; "
      f"{rain['rain_mm'].isna().sum()} NaN values; months without a file: "
      f"{missing if missing else 'none'}")
