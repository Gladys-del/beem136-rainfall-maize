"""Wild cluster bootstrap-t, restricted ("WCR"), for one linear hypothesis c'beta = 0.

With only 15-19 clusters, ordinary cluster-robust standard errors tend to be too small. The
wild cluster bootstrap (Cameron, Gelbach and Miller 2008) imposes the null, rebuilds the
outcome with cluster-level random weights, and compares the actual t-statistic with the
bootstrap distribution. Webb's six-point weights are used because they work better than
Rademacher weights when the number of clusters is small (Webb 2014).

Because OLS is linear in y, the estimate and cluster-robust variance of c'beta are computed
for many bootstrap samples at once with matrix algebra (no refitting loop).
"""
import numpy as np

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


class WCR:
    def __init__(self, y, X, groups, c):
        self.y = np.asarray(y, float)
        self.X = np.asarray(X, float)
        self.groups = np.asarray(groups)
        c = np.asarray(c, float)
        self.n, self.k = self.X.shape
        self.G = int(self.groups.max()) + 1

        xtx_inv = np.linalg.pinv(self.X.T @ self.X)
        self.A = xtx_inv @ self.X.T                      # beta_hat = A y
        self.a = c @ self.A                              # c'beta_hat = a . y
        beta = self.A @ self.y

        order = np.argsort(self.groups, kind="stable")   # rows sorted by cluster, for sums
        self.order = order
        self.starts = np.r_[0, np.flatnonzero(np.diff(self.groups[order])) + 1]
        # Same small-sample factor as statsmodels' cluster correction
        self.factor = self.G / (self.G - 1) * (self.n - 1) / (self.n - self.k)

        self.est = float(c @ beta)
        resid = self.y - self.X @ beta
        self.se = float(np.sqrt(self._var(resid[:, None])[0]))
        self.t = self.est / self.se

        # Restricted fit: least squares subject to c'beta = 0
        beta_r = beta - xtx_inv @ c * (self.est / float(c @ xtx_inv @ c))
        self.fit_r = self.X @ beta_r
        self.u_r = self.y - self.fit_r

    def _var(self, U):
        """Cluster-robust variance of c'beta for each column of residuals U (n x m)."""
        s = np.add.reduceat(self.a[self.order, None] * U[self.order], self.starts, axis=0)
        return self.factor * (s ** 2).sum(axis=0)

    def t_star(self, W):
        """Bootstrap t-statistics for cluster weights W (G x m)."""
        ystar = self.fit_r[:, None] + self.u_r[:, None] * W[self.groups]
        U = ystar - self.X @ (self.A @ ystar)
        return (self.a @ ystar) / np.sqrt(self._var(U))

    def p_value(self, B: int = 9999, seed: int = 0, batch: int = 500) -> float:
        """Symmetric bootstrap-t p-value, (1 + #{|t*| >= |t|}) / (B + 1)."""
        rng = np.random.default_rng(seed)
        count, done = 0, 0
        while done < B:
            m = min(batch, B - done)
            ts = self.t_star(rng.choice(WEBB, size=(self.G, m)))
            count += int((np.abs(ts) >= abs(self.t) - 1e-12).sum())
            done += m
        return (count + 1) / (B + 1)
