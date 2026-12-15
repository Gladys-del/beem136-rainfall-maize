"""Step 1: build the analysis price sample from the raw WFP file.

Sample: retail maize grain, KES per kg, one price per market-month. Every filter logs how
many rows and markets remain (output/tables/sample_construction), as the paper's Data
section needs these numbers.
"""
import numpy as np
import pandas as pd

import config
from utils import save_table

steps = []


def log(label, d):
    steps.append({"Step": label, "Rows": len(d), "Markets": d["market_id"].nunique()})


df = pd.read_csv(config.WFP_FILE, dtype=str)
df = df[~df["date"].str.startswith("#")]        # HXL tag row, present in fresh downloads
log("Raw WFP file (all commodities)", df)

df["date"] = pd.to_datetime(df["date"])
df["price"] = pd.to_numeric(df["price"], errors="coerce")
for c in ["latitude", "longitude"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df = df[df["commodity"].isin(config.MAIZE_LABELS)]
log("Maize grain labels only", df)
df = df[df["pricetype"] == config.PRICE_TYPE]
log("Retail prices only", df)
df = df[(df["unit"] == config.UNIT) & (df["currency"] == config.CURRENCY)]
log("Unit KG, currency KES", df)
df = df[~df["priceflag"].isin(config.EXCLUDE_PRICEFLAGS) & (df["price"] > 0)]
log("Positive, non-forecast prices", df)
df = df.dropna(subset=["latitude", "longitude"])
log("Market coordinates available", df)

# One price per market-month. Where labels overlap, keep the highest-priority label.
df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
df["priority"] = df["commodity"].map({c: i for i, c in enumerate(config.MAIZE_LABELS)})
n_dups = df.duplicated(["market_id", "month"]).sum()
# Alternative rule for the robustness check: average the prices of overlapping labels
df["price_mean_rule"] = df.groupby(["market_id", "month"])["price"].transform("mean")
df = (df.sort_values(["market_id", "month", "priority"])
        .drop_duplicates(["market_id", "month"], keep="first"))
log(f"One price per market-month ({n_dups} overlapping-label rows dropped)", df)
assert not df.duplicated(["market_id", "month"]).any()

df["n_months"] = df.groupby("market_id")["month"].transform("nunique")
df = df[df["n_months"] >= config.MIN_MONTHS_ROBUST]
log(f"Markets with >= {config.MIN_MONTHS_ROBUST} monthly prices (robustness sample)", df)
df["main_sample"] = (df["n_months"] >= config.MIN_MONTHS_MAIN).astype(int)
log(f"Markets with >= {config.MIN_MONTHS_MAIN} monthly prices (main sample)",
    df[df["main_sample"] == 1])

df["log_price"] = np.log(df["price"])          # prices are > 0 after the filter above
df["log_price_mean_rule"] = np.log(df["price_mean_rule"])

cols = ["market_id", "market", "admin1", "admin2", "latitude", "longitude", "month",
        "commodity", "priceflag", "price", "log_price", "price_mean_rule",
        "log_price_mean_rule", "n_months", "main_sample"]
config.DERIVED.mkdir(parents=True, exist_ok=True)
df[cols].to_csv(config.DERIVED / "prices_clean.csv", index=False)
(df[["market_id", "market", "admin1", "admin2", "latitude", "longitude", "n_months",
     "main_sample"]].drop_duplicates("market_id")
   .to_csv(config.DERIVED / "markets.csv", index=False))

save_table(pd.DataFrame(steps), "sample_construction", float_format="%.0f")
print(pd.DataFrame(steps).to_string(index=False))
