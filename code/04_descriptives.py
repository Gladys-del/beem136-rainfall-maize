"""Step 4: summary statistics and descriptive figures."""
import matplotlib
matplotlib.use("Agg")                      # no display needed
import matplotlib.pyplot as plt
import pandas as pd

import config
from utils import save_table

p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
config.FIGURES.mkdir(parents=True, exist_ok=True)

# ---- Table: summary statistics, by sample ----------------------------------
vars_ = {"price": "Retail maize price (KES/kg)", "log_price": "Log price",
         "rain_mm": "Monthly rainfall (mm)", "z_l0": "Rainfall anomaly (z-score)"}
rows = []
for label, d in [("Main sample", p[p["main_sample"] == 1]), ("Robustness sample", p)]:
    for v, name in vars_.items():
        s = d[v].dropna()
        rows.append({"Sample": label, "Variable": name, "N": len(s), "Mean": s.mean(),
                     "SD": s.std(), "Min": s.min(), "Median": s.median(), "Max": s.max()})
save_table(pd.DataFrame(rows), "summary_stats")

# ---- Table: markets in the sample --------------------------------------------
mk = (p.groupby(["market_id", "market", "admin1"])
        .agg(Months=("month", "nunique"), First=("month", "min"), Last=("month", "max"),
             Main=("main_sample", "max")).reset_index())
mk["First"] = mk["First"].dt.strftime("%Y-%m")
mk["Last"] = mk["Last"].dt.strftime("%Y-%m")
save_table(mk.sort_values("Months", ascending=False).drop(columns="market_id"),
           "market_list", float_format="%.0f")

# ---- Figure 1: how many markets report each year ------------------------------
by_year = (p.assign(year=p["month"].dt.year).groupby("year")
             .agg(all_markets=("market_id", "nunique")))
by_year["main"] = p[p["main_sample"] == 1].assign(year=lambda d: d["month"].dt.year) \
                    .groupby("year")["market_id"].nunique()
fig, ax = plt.subplots(figsize=(7, 3.5))
by_year["all_markets"].plot.bar(ax=ax, color="lightgray", label="Robustness sample")
by_year["main"].fillna(0).plot.bar(ax=ax, color="navy", width=0.4, label="Main sample")
ax.set_xlabel("Year"); ax.set_ylabel("Markets with at least one price"); ax.legend()
fig.tight_layout(); fig.savefig(config.FIGURES / "fig1_markets_per_year.png", dpi=200)
plt.close(fig)

# ---- Figure 2: price and rainfall anomaly in the three longest series ------------
top = p.groupby("market")["month"].nunique().nlargest(3).index
fig, axes = plt.subplots(2, 1, figsize=(7, 5), sharex=True)
for m in top:
    # asfreq inserts the missing months as NaN, so lines break at gaps instead of
    # being drawn straight across years with no data
    d = p[p["market"] == m].sort_values("month").set_index("month").asfreq("MS")
    axes[0].plot(d.index, d["price"], label=m, lw=1, marker=".", ms=2)
    axes[1].plot(d.index, d["z_l0"], lw=0.8, marker=".", ms=2)
axes[0].set_ylabel("KES per kg"); axes[0].legend(fontsize=8)
axes[1].set_ylabel("Rainfall anomaly (z)"); axes[1].axhline(0, color="k", lw=0.5)
fig.tight_layout(); fig.savefig(config.FIGURES / "fig2_price_rain_examples.png", dpi=200)
plt.close(fig)
print("Descriptives written.")
