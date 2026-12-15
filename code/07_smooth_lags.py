"""Step 7: smoother lag structure.

Individual monthly lags are noisy, so rainfall is summarised in three variables:
the current month, the mean anomaly over months 1-3, and the mean over months 4-6.
Same sample, fixed effects and clustering as step 5. Wild bootstrap p-values (step 6 method)
are reported for each coefficient.
"""
import pandas as pd

import config
from models import contrast, design, fit_fe
from utils import save_table
from wcr import WCR

p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
p = p[p["complete_lags"] == 1].copy()
p["z_now"] = p["z_l0"]
p["z_1_3"] = p[["z_l1", "z_l2", "z_l3"]].mean(axis=1)
p["z_4_6"] = p[["z_l4", "z_l5", "z_l6"]].mean(axis=1)
xvars = ["z_now", "z_1_3", "z_4_6"]
labels = {"z_now": "Current month", "z_1_3": "Mean of lags 1-3", "z_4_6": "Mean of lags 4-6"}
samples = {"Main (>=48 months)": p[p["main_sample"] == 1], "Robustness (>=36 months)": p}

rows, seed = [], config.SEED + 100
for sample, d in samples.items():
    res = fit_fe(d, xvars)
    y, X, groups = design(d, xvars)
    for v in xvars:
        c = contrast(res, [v])
        seed += 1
        pb = WCR(y, X.values, groups, c).p_value(config.BOOT_REPS, seed, config.BOOT_BATCH)
        rows.append({"Sample": sample, "Rainfall anomaly": labels[v],
                     "Coefficient": res.params[v], "SE (clustered)": res.bse[v],
                     "p (clustered)": res.pvalues[v], "p (wild bootstrap)": pb,
                     "Observations": int(res.nobs), "Markets": res.n_clusters})
out = pd.DataFrame(rows)
save_table(out, "results_smooth", float_format="%.4f")
print(out.round(4).to_string(index=False))
