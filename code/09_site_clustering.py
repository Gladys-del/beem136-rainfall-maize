"""Step 9: cluster at the level of rainfall sites instead of markets.

Several markets lie a few kilometres apart (the Kakuma and Kalobeyei markets; the two Dadaab
markets) and therefore see almost the same rainfall, so 15 markets cover far fewer
independent rainfall locations. Markets within config.SITE_KM of each other (chained:
single linkage) are grouped into one site, and standard errors and the wild cluster
bootstrap are redone with sites as clusters. Estimates are identical to Table 5; only the
inference changes.
"""
import numpy as np
import pandas as pd

import config
from models import contrast, design, fit_fe
from utils import save_table
from wcr import WCR


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 2 * r * np.arcsin(np.sqrt(a))


def assign_sites(mk: pd.DataFrame, km: float) -> pd.Series:
    """Connected components of the 'closer than km' graph (union-find)."""
    parent = list(range(len(mk)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    lat, lon = mk["latitude"].to_numpy(), mk["longitude"].to_numpy()
    for i in range(len(mk)):
        for j in range(i + 1, len(mk)):
            if haversine_km(lat[i], lon[i], lat[j], lon[j]) <= km:
                parent[find(i)] = find(j)
    return pd.Series([find(i) for i in range(len(mk))], index=mk.index)


p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
p = p[p["complete_lags"] == 1].copy()

mk = (p.groupby("market_id").agg(market=("market", "first"), latitude=("latitude", "first"),
                                 longitude=("longitude", "first"),
                                 main_sample=("main_sample", "max")).reset_index())
mk["site_id"] = pd.factorize(assign_sites(mk, config.SITE_KM))[0] + 1
size = mk.groupby("site_id")["market"].transform("size")
first = mk.groupby("site_id")["market"].transform("first")
mk["site"] = np.where(size > 1, first + " area (" + size.astype(str) + " markets)", first)
p = p.merge(mk[["market_id", "site_id"]], on="market_id")

sites = mk.sort_values(["site_id", "market"])[["site_id", "site", "market", "main_sample"]]
save_table(sites.rename(columns={"site_id": "Site", "site": "Site name", "market": "Market",
                                 "main_sample": "Main sample"}), "site_assignment",
           float_format="%.0f")
print(f"Sites (markets within {config.SITE_KM} km grouped): "
      f"main sample {mk[mk.main_sample == 1]['site_id'].nunique()}, "
      f"wider sample {mk['site_id'].nunique()}")

lags = [f"z_l{k}" for k in range(config.MAX_LAG + 1)]
samples = {"Main (>=48 months)": p[p["main_sample"] == 1], "Robustness (>=36 months)": p}
rows, seed = [], config.SEED + 200
for sample, d in samples.items():
    res = fit_fe(d, lags, cluster="site_id")
    y, X, groups = design(d, lags, cluster="site_id")
    tests = {f"Lag {k}": contrast(res, [lags[k]]) for k in range(len(lags))}
    tests[f"Sum of lags 0-{config.MAX_LAG}"] = contrast(res, lags)
    for name, c in tests.items():
        boot = WCR(y, X.values, groups, c)
        tt = res.t_test(c)
        assert np.isclose(boot.est, float(np.squeeze(tt.effect)), atol=1e-8)
        assert np.isclose(boot.se, float(np.squeeze(tt.sd)), rtol=1e-6)
        seed += 1
        rows.append({"Sample": sample, "Test": name, "Estimate": boot.est,
                     "SE (site-clustered)": boot.se, "p (site-clustered)": float(np.squeeze(tt.pvalue)),
                     "p (wild bootstrap)": boot.p_value(config.BOOT_REPS, seed, config.BOOT_BATCH),
                     "Sites": res.n_clusters})
        print(f"  {sample} | {name}: est {boot.est:.4f}, SE {boot.se:.4f}, "
              f"p clustered {rows[-1]['p (site-clustered)']:.3f}, "
              f"p bootstrap {rows[-1]['p (wild bootstrap)']:.3f}")
save_table(pd.DataFrame(rows), "results_site_cluster", float_format="%.4f")
