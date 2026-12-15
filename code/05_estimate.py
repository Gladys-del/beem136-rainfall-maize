"""Step 5: distributed-lag fixed-effects regression of log maize price on rainfall anomalies.

    log(price_mt) = sum_{k=0..K} beta_k * z_{m,t-k} + alpha_m + gamma_t + e_mt

alpha_m: market fixed effects; gamma_t: month fixed effects (absorb national price shocks
and inflation). Standard errors are clustered by market, with t(G-1) critical values.

CAUTION: with only ~16-20 markets, clustered standard errors are unreliable. The wild
cluster bootstrap (seed = config.SEED) is the planned fix: see README, 'Project status'.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import patsy
# OLS is imported directly instead of via statsmodels.formula.api: that module also loads
# statsmodels.robust, whose compiled extension is blocked by Windows Application Control on
# some machines, and this project does not need it.
from statsmodels.regression.linear_model import OLS

import config
from utils import save_table

np.random.seed(config.SEED)
p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
p = p[p["complete_lags"] == 1].copy()
p["ym"] = p["month"].dt.strftime("%Y-%m")
lags = [f"z_l{k}" for k in range(config.MAX_LAG + 1)]
formula = "log_price ~ " + " + ".join(lags) + " + C(market_id) + C(ym)"


def fit(d):
    y, X = patsy.dmatrices(formula, data=d, return_type="dataframe")
    groups = pd.factorize(d.loc[y.index, "market_id"])[0]
    return OLS(y.iloc[:, 0], X).fit(cov_type="cluster", cov_kwds={"groups": groups},
                                    use_t=True)


def stars(pv):
    return "***" if pv < 0.01 else "**" if pv < 0.05 else "*" if pv < 0.10 else ""


samples = {"Main (>=48 months)": p[p["main_sample"] == 1],
           "Robustness (>=36 months)": p}
results, table = {}, {}
for name, d in samples.items():
    res = fit(d)
    results[name] = res
    col = {}
    for v in lags:
        col[v] = f"{res.params[v]:.4f}{stars(res.pvalues[v])}"
        col[v + "_se"] = f"({res.bse[v]:.4f})"
    R = np.zeros(len(res.params))
    for v in lags:
        R[list(res.params.index).index(v)] = 1
    tt = res.t_test(R)                      # cumulative effect: sum of lags 0..K
    col["cum"] = f"{float(np.squeeze(tt.effect)):.4f}{stars(float(np.squeeze(tt.pvalue)))}"
    col["cum_se"] = f"({float(np.squeeze(tt.sd)):.4f})"
    col["N"] = f"{int(res.nobs)}"
    col["G"] = f"{d['market_id'].nunique()}"
    col["R2"] = f"{res.rsquared:.3f}"
    table[name] = col

labels = {f"z_l{k}": f"Rainfall anomaly, lag {k}" for k in range(config.MAX_LAG + 1)}
rows = []
for v in lags:
    rows.append([labels[v]] + [table[n][v] for n in samples])
    rows.append([""] + [table[n][v + "_se"] for n in samples])
rows.append(["Sum of lags 0-%d" % config.MAX_LAG] + [table[n]["cum"] for n in samples])
rows.append([""] + [table[n]["cum_se"] for n in samples])
rows += [["Observations"] + [table[n]["N"] for n in samples],
         ["Markets"] + [table[n]["G"] for n in samples],
         ["R-squared"] + [table[n]["R2"] for n in samples],
         ["Market and month fixed effects"] + ["Yes"] * len(samples)]
save_table(pd.DataFrame(rows, columns=["", *samples]), "results_main")

# ---- Figure: lag coefficients with 95% intervals (main sample) ------------------
res = results["Main (>=48 months)"]
ci = res.conf_int().loc[lags]
fig, ax = plt.subplots(figsize=(6, 3.5))
ax.errorbar(range(len(lags)), res.params[lags], yerr=[res.params[lags] - ci[0],
            ci[1] - res.params[lags]], fmt="o", color="navy", capsize=3)
ax.axhline(0, color="k", lw=0.5)
ax.set_xlabel("Months since rainfall anomaly"); ax.set_ylabel("Effect on log price")
fig.tight_layout(); fig.savefig(config.FIGURES / "fig3_lag_coefficients.png", dpi=200)
plt.close(fig)
print(pd.DataFrame(rows, columns=["", *samples]).to_string(index=False))
