"""Shared regression helpers: fixed-effects OLS with standard errors clustered by market."""
import numpy as np
import pandas as pd
import patsy
# OLS is imported directly instead of via statsmodels.formula.api: that module also loads
# statsmodels.robust, whose compiled extension is blocked by Windows Application Control on
# some machines, and this project does not need it.
from statsmodels.regression.linear_model import OLS


def design(d: pd.DataFrame, xvars, yvar: str = "log_price", cluster: str = "market_id"):
    """Outcome, design matrix (with market and month dummies) and cluster ids (0..G-1).

    Standard errors are clustered on column `cluster` (the market by default)."""
    d = d.copy()
    d["ym"] = d["month"].dt.strftime("%Y-%m")
    formula = f"{yvar} ~ " + " + ".join(xvars) + " + C(market_id) + C(ym)"
    y, X = patsy.dmatrices(formula, data=d, return_type="dataframe")
    groups = pd.factorize(d.loc[y.index, cluster])[0]
    return y.iloc[:, 0], X, groups


def fit_fe(d: pd.DataFrame, xvars, yvar: str = "log_price", cluster: str = "market_id"):
    """Market and month fixed effects; cluster-robust SEs with t(G-1) inference."""
    y, X, groups = design(d, xvars, yvar, cluster)
    res = OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    res.n_clusters = int(groups.max()) + 1
    return res


def contrast(res, names, weights=None) -> np.ndarray:
    """Vector c such that c'beta is the weighted sum of the named coefficients."""
    c = np.zeros(len(res.params))
    for i, n in enumerate(names):
        c[list(res.params.index).index(n)] = 1.0 if weights is None else weights[i]
    return c


def stars(p: float) -> str:
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
