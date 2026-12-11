"""Step 3: merge prices with rainfall and construct the regression variables.

Rainfall anomaly z = (rain - market's mean for that calendar month) / (market's sd for that
calendar month), using each market's own 2005-07..2026-10 climatology. Standardising by
calendar month removes the two-rainy-seasons cycle, so z measures 'wetter or drier than
usual for the time of year'. Lags are taken on the complete monthly grid so a missing month
gives a missing lag, never a wrong one.
"""
import pandas as pd

import config
from utils import save_table

prices = pd.read_csv(config.DERIVED / "prices_clean.csv", parse_dates=["month"])
rain = pd.read_csv(config.DERIVED / "rainfall_monthly.csv", parse_dates=["month"])

rain["moy"] = rain["month"].dt.month
grp = rain.groupby(["market_id", "moy"])["rain_mm"]
rain["z"] = (rain["rain_mm"] - grp.transform("mean")) / grp.transform("std")

grid = pd.date_range(rain["month"].min(), rain["month"].max(), freq="MS")
zw = rain.pivot(index="month", columns="market_id", values="z").reindex(grid)
zw.index.name = "month"

feats = rain[["market_id", "month", "rain_mm"]].copy()
for k in range(config.MAX_LAG + 1):
    lag = (zw.shift(k).reset_index()
             .melt(id_vars="month", var_name="market_id", value_name=f"z_l{k}"))
    lag["market_id"] = lag["market_id"].astype(int)
    feats = feats.merge(lag, on=["market_id", "month"], how="outer")

panel = prices.merge(feats, on=["market_id", "month"], how="left", indicator=True)
lagcols = [f"z_l{k}" for k in range(config.MAX_LAG + 1)]
panel["complete_lags"] = panel[lagcols].notna().all(axis=1).astype(int)

diag = pd.DataFrame([
    {"Step": "Price observations (robustness sample)", "Rows": len(panel)},
    {"Step": "...matched to a rainfall record", "Rows": int((panel["_merge"] == "both").sum())},
    {"Step": f"...with rainfall lags 0-{config.MAX_LAG} all available",
     "Rows": int(panel["complete_lags"].sum())},
    {"Step": "...of which in main sample",
     "Rows": int(((panel["complete_lags"] == 1) & (panel["main_sample"] == 1)).sum())},
])
save_table(diag, "panel_construction", float_format="%.0f")
print(diag.to_string(index=False))

panel = panel.drop(columns="_merge")
assert not panel.duplicated(["market_id", "month"]).any()
panel.to_csv(config.DERIVED / "panel.csv", index=False)
