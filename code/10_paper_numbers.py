"""Step 10: numbers quoted in the paper's text, and the compact inference table.

Every figure that appears in the running text of paper/paper.tex is a LaTeX macro defined in
output/paper_numbers.tex, which this script writes from the tables and data created by the
earlier steps. This keeps the text and the results from drifting apart when the code or data
change: rerun the pipeline, recompile the paper, and the text updates.
"""
import re

import numpy as np
import pandas as pd

import config
from utils import save_table

T = config.TABLES
macros = {}


def num(x, d=4):
    """Number for LaTeX text mode, with a proper minus sign."""
    s = f"{abs(x):.{d}f}"
    return ("$-$" + s) if x < 0 else s


def pval(p):
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def count(n):
    return f"{int(n):,}"


def d(name, value):
    macros[name] = str(value)


# ---- Price sample construction (Table 1) --------------------------------------
sc = pd.read_csv(T / "sample_construction.csv")
rows, mk = sc["Rows"].tolist(), sc["Markets"].tolist()
for key, i in [("Raw", 0), ("Maize", 1), ("Retail", 2), ("Coord", 5), ("Dedup", 6),
               ("Wide", 7), ("Main", 8)]:
    d(f"{key}Rows", count(rows[i]))
    d(f"{key}Markets", mk[i])
d("DupDropped", re.search(r"\((\d+) overlapping", sc["Step"][6]).group(1))

# ---- Merge with rainfall and lag availability (Table 2) -------------------------
pc = pd.read_csv(T / "panel_construction.csv")["Rows"].tolist()
d("WithRain", count(pc[1]))
d("NoRainSameMonth", count(pc[0] - pc[1]))
d("WideRegObs", count(pc[2]))
d("MainRegObs", count(pc[3]))
d("LossMainPct", f"{100 * (rows[8] - pc[3]) / rows[8]:.1f}")
d("LossWidePct", f"{100 * (rows[7] - pc[2]) / rows[7]:.1f}")

# ---- Panel facts -------------------------------------------------------------------
p = pd.read_csv(config.DERIVED / "panel.csv", parse_dates=["month"])
reg = p[(p["complete_lags"] == 1) & (p["main_sample"] == 1)]
d("FirstMonth", p["month"].min().strftime("%B %Y"))
d("LastMonth", p["month"].max().strftime("%B %Y"))
d("AggShare", f"{100 * (reg['priceflag'] == 'aggregate').mean():.0f}")
sites = pd.read_csv(T / "site_assignment.csv")
camp_markets = sites.loc[sites["Site"].isin(sites.groupby("Site").size().loc[lambda s: s > 1].index),
                         "Market"]
main_camp = camp_markets[camp_markets.isin(p.loc[p["main_sample"] == 1, "market"].unique())]
d("CampMainMarkets", len(main_camp))
agg = reg["priceflag"] == "aggregate"
d("AggInCampPct", f"{100 * reg.loc[agg, 'market'].isin(camp_markets).mean():.0f}")
d("CampObsShare", f"{100 * reg['market'].isin(camp_markets).mean():.0f}")
d("NonCampMainMarkets", reg["market_id"].nunique() - len(main_camp))
for name, mask in [("Early", reg["month"] < "2015-01-01"),
                   ("Mid", (reg["month"] >= "2015-01-01") & (reg["month"] < "2021-01-01")),
                   ("Late", reg["month"] >= "2021-01-01")]:
    d(f"Obs{name}", count(mask.sum()))
    d(f"Mkt{name}", reg.loc[mask, "market_id"].nunique())

mm = pd.read_csv(config.DERIVED / "markets.csv")
on_edge = lambda v: np.abs(np.round(v / 0.05) * 0.05 - v) < 1e-9
d("EdgeMarkets", int((on_edge(mm["latitude"]) | on_edge(mm["longitude"])).sum()))
d("EdgeOf", len(mm))

miss = pd.read_csv(config.DERIVED / "rainfall_missing_months.csv")["missing_month"].tolist()
total_months = len(pd.date_range(config.RAIN_START, config.RAIN_END, freq="MS"))
names = [pd.Timestamp(m).strftime("%B %Y") for m in miss]
d("RainMonthsTotal", total_months)
d("RainMonthsAvail", total_months - len(miss))
d("RainMonthsMissing", len(miss))
d("RainMissingList", ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0])

# ---- Summary statistics (Table 3) -----------------------------------------------------
ss = pd.read_csv(T / "summary_stats.csv")
ms = ss[ss["Sample"] == "Main sample"].set_index("Variable")
pr, za = ms.loc["Retail maize price (KES/kg)"], ms.loc["Rainfall anomaly (z-score)"]
d("PriceMean", f"{pr['Mean']:.1f}"); d("PriceSD", f"{pr['SD']:.1f}")
d("PriceMin", f"{pr['Min']:.0f}"); d("PriceMax", f"{pr['Max']:.0f}")
d("RainMean", f"{ms.loc['Monthly rainfall (mm)']['Mean']:.0f}")
d("ZMax", f"{za['Max']:.1f}"); d("ZSD", f"{za['SD']:.2f}")

# ---- Main inference results (market- and site-level clustering) ------------------------
rb = pd.read_csv(T / "results_bootstrap.csv")
rs = pd.read_csv(T / "results_site_cluster.csv")
samples = {"Main": "Main (>=48 months)", "Wide": "Robustness (>=36 months)"}
tests = {"Six": "Lag 6", "Sum": "Sum of lags 0-6"}
for sk, sv in samples.items():
    for tk, tv in tests.items():
        r = rb[(rb["Sample"] == sv) & (rb["Test"] == tv)].iloc[0]
        d(f"Mkt{sk}{tk}Est", num(r["Estimate"])); d(f"Mkt{sk}{tk}SE", num(r["SE (clustered)"]))
        d(f"Mkt{sk}{tk}Pcl", pval(r["p (clustered)"])); d(f"Mkt{sk}{tk}Pwb", pval(r["p (wild bootstrap)"]))
        s = rs[(rs["Sample"] == sv) & (rs["Test"] == tv)].iloc[0]
        d(f"Site{sk}{tk}SE", num(s["SE (site-clustered)"]))
        d(f"Site{sk}{tk}Pcl", pval(s["p (site-clustered)"])); d(f"Site{sk}{tk}Pwb", pval(s["p (wild bootstrap)"]))
d("SitesMain", int(rs[rs["Sample"] == samples["Main"]]["Sites"].iloc[0]))
d("SitesWide", int(rs[rs["Sample"] == samples["Wide"]]["Sites"].iloc[0]))
others = rb[(rb["Sample"] == samples["Main"]) & rb["Test"].str.startswith("Lag") & (rb["Test"] != "Lag 6")]
d("OtherLagsMinPwb", f"{others['p (wild bootstrap)'].min():.2f}")
site_p = float(rs[(rs["Sample"] == samples["Main"]) & (rs["Test"] == "Lag 6")]["p (wild bootstrap)"].iloc[0])
d("BonfSite", f"{min(1.0, 8 * site_p):.3f}")

est6 = float(rb[(rb["Sample"] == samples["Main"]) & (rb["Test"] == "Lag 6")]["Estimate"].iloc[0])
d("SixPct", f"{100 * (1 - np.exp(est6)):.1f}")
d("TwoSDPct", f"{100 * (1 - np.exp(2 * est6)):.1f}")
d("SixKES", f"{pr['Mean'] * (1 - np.exp(est6)):.1f}")

# ---- Smoother lags (Table 7) ---------------------------------------------------------------
sm = pd.read_csv(T / "results_smooth.csv")
sm = sm[sm["Sample"] == samples["Main"]].set_index("Rainfall anomaly")
for key, label in [("Now", "Current month"), ("OneThree", "Mean of lags 1-3"), ("FourSix", "Mean of lags 4-6")]:
    r = sm.loc[label]
    d(f"Smooth{key}Est", num(r["Coefficient"])); d(f"Smooth{key}Pcl", pval(r["p (clustered)"]))
    d(f"Smooth{key}Pwb", pval(r["p (wild bootstrap)"]))

# ---- Robustness (Table 8) and leave-one-out (Table 9) -----------------------------------------
rr = pd.read_csv(T / "results_robustness.csv")
for key, i in [("Base", 0), ("Wide", 1), ("Mean", 2), ("Actual", 3), ("Post", 4)]:
    r = rr.iloc[i]
    d(f"Rob{key}Six", num(r["Lag-6 coefficient"])); d(f"Rob{key}SixSE", num(r["SE (lag 6)"]))
    d(f"Rob{key}Sum", num(r["Sum of lags"])); d(f"Rob{key}SumSE", num(r["SE (sum)"]))
    d(f"Rob{key}N", count(r["Observations"])); d(f"Rob{key}G", int(r["Markets"]))
lo = pd.read_csv(T / "results_leave_one_out.csv")
lo6, losum = lo["Lag-6 coefficient"], lo["Sum of lags"]
d("LooSixMin", num(lo6.min())); d("LooSixMinMarket", lo.loc[lo6.idxmin(), "Market dropped"])
d("LooSixMax", num(lo6.max())); d("LooSixMaxMarket", lo.loc[lo6.idxmax(), "Market dropped"])
d("LooSumMin", num(losum.min())); d("LooSumMinMarket", lo.loc[losum.idxmin(), "Market dropped"])
d("LooSumMax", num(losum.max())); d("LooSumMaxMarket", lo.loc[losum.idxmax(), "Market dropped"])
n_ok = int((lo["CI high"] < 0).sum())
d("LooExcl", "in every case" if n_ok == len(lo) else f"in {n_ok} of {len(lo)} cases")

# ---- Compact inference table for the main text (Table 6) -----------------------------------------
comp = []
for sv in samples.values():
    for tv in tests.values():
        a = rb[(rb["Sample"] == sv) & (rb["Test"] == tv)].iloc[0]
        b = rs[(rs["Sample"] == sv) & (rs["Test"] == tv)].iloc[0]
        comp.append({"Sample": sv, "Test": tv, "Estimate": a["Estimate"],
                     "SE (market)": a["SE (clustered)"], "p (market, t)": a["p (clustered)"],
                     "p (market, wild)": a["p (wild bootstrap)"], "SE (site)": b["SE (site-clustered)"],
                     "p (site, t)": b["p (site-clustered)"], "p (site, wild)": b["p (wild bootstrap)"]})
save_table(pd.DataFrame(comp), "results_inference", float_format="%.4f")

with open(config.ROOT / "output" / "paper_numbers.tex", "w", encoding="utf-8") as f:
    f.write("% Written by code/10_paper_numbers.py: do not edit by hand.\n")
    for k, v in macros.items():
        assert re.fullmatch(r"[A-Za-z]+", k), k
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(f"  wrote output/paper_numbers.tex ({len(macros)} macros)")
