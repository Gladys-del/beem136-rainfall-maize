"""Step 8: robustness of the baseline distributed-lag result.

Each specification re-estimates the step 5 model and reports the lag-6 coefficient and the
sum of lags 0-6 (clustered SEs; read together with the bootstrap p-values from step 6).
Also drops each market in turn from the main sample (leave-one-out).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import config
from models import contrast, fit_fe
from utils import save_table

p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
p = p[p["complete_lags"] == 1].copy()
lags = [f"z_l{k}" for k in range(config.MAX_LAG + 1)]
main = p[p["main_sample"] == 1]
last = f"z_l{config.MAX_LAG}"

specs = [
    ("Baseline (main sample)", main, "log_price"),
    ("Wider sample (>=36 months)", p, "log_price"),
    ("Overlapping maize labels averaged", main, "log_price_mean_rule"),
    ("Actual prices only (no 'aggregate')", main[main["priceflag"] == "actual"], "log_price"),
    (f"From {config.POST_START[:4]} onwards", main[main["month"] >= config.POST_START], "log_price"),
]


def summarise(res):
    tt = res.t_test(contrast(res, lags))
    return {"Lag-6 coefficient": res.params[last], "SE (lag 6)": res.bse[last],
            "Sum of lags": float(tt.effect.squeeze()), "SE (sum)": float(tt.sd.squeeze()),
            "Observations": int(res.nobs), "Markets": res.n_clusters}


rows = []
for name, d, yvar in specs:
    rows.append({"Specification": name, **summarise(fit_fe(d, lags, yvar))})
out = pd.DataFrame(rows)
save_table(out, "results_robustness", float_format="%.4f")
print(out.round(4).to_string(index=False))

# ---- Leave-one-market-out (main sample) ---------------------------------------
names = main.groupby("market_id")["market"].first()
loo = []
for mid, mname in names.items():
    res = fit_fe(main[main["market_id"] != mid], lags)
    lo, hi = res.conf_int().loc[last]
    loo.append({"Market dropped": mname, "Lag-6 coefficient": res.params[last],
                "CI low": lo, "CI high": hi,
                "Sum of lags": float(res.t_test(contrast(res, lags)).effect.squeeze())})
loo = pd.DataFrame(loo).sort_values("Lag-6 coefficient")
save_table(loo, "results_leave_one_out", float_format="%.4f")

base = fit_fe(main, lags).params[last]
fig, ax = plt.subplots(figsize=(6.5, 4.5))
ypos = range(len(loo))
ax.errorbar(loo["Lag-6 coefficient"], ypos,
            xerr=[loo["Lag-6 coefficient"] - loo["CI low"], loo["CI high"] - loo["Lag-6 coefficient"]],
            fmt="o", color="navy", capsize=2)
ax.axvline(base, color="firebrick", ls="--", lw=1, label="All 15 markets")
ax.axvline(0, color="k", lw=0.5)
ax.set_yticks(list(ypos)); ax.set_yticklabels(loo["Market dropped"], fontsize=8)
ax.set_xlabel("Lag-6 coefficient when this market is dropped (95% CI)")
ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(config.FIGURES / "fig4_leave_one_out.png", dpi=200)
plt.close(fig)
print(loo.round(4).to_string(index=False))
