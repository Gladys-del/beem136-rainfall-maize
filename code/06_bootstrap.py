"""Step 6: wild cluster bootstrap p-values for the baseline distributed-lag model.

Tests each lag coefficient and the sum of lags 0..K against zero, in both samples, with the
restricted wild cluster bootstrap-t (see wcr.py). Compare with the ordinary clustered
p-values from step 5: with 15-19 markets they are expected to be too small.
"""
import numpy as np
import pandas as pd

import config
from models import contrast, design, fit_fe
from utils import save_table
from wcr import WCR

p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
p = p[p["complete_lags"] == 1]
lags = [f"z_l{k}" for k in range(config.MAX_LAG + 1)]
samples = {"Main (>=48 months)": p[p["main_sample"] == 1], "Robustness (>=36 months)": p}

rows, seed = [], config.SEED
for sample, d in samples.items():
    res = fit_fe(d, lags)
    y, X, groups = design(d, lags)
    tests = {f"Lag {k}": contrast(res, [lags[k]]) for k in range(len(lags))}
    tests[f"Sum of lags 0-{config.MAX_LAG}"] = contrast(res, lags)
    for name, c in tests.items():
        boot = WCR(y, X.values, groups, c)
        tt = res.t_test(c)
        # Consistency check: our matrix-algebra estimate and SE must equal statsmodels'
        assert np.isclose(boot.est, float(np.squeeze(tt.effect)), atol=1e-8)
        assert np.isclose(boot.se, float(np.squeeze(tt.sd)), rtol=1e-6)
        seed += 1
        rows.append({"Sample": sample, "Test": name, "Estimate": boot.est, "SE (clustered)": boot.se,
                     "p (clustered)": float(np.squeeze(tt.pvalue)),
                     "p (wild bootstrap)": boot.p_value(config.BOOT_REPS, seed, config.BOOT_BATCH)})
        print(f"  {sample} | {name}: est {boot.est:.4f}, "
              f"p clustered {rows[-1]['p (clustered)']:.3f}, "
              f"p bootstrap {rows[-1]['p (wild bootstrap)']:.3f}")

out = pd.DataFrame(rows)
save_table(out, "results_bootstrap", float_format="%.4f")
