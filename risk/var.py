"""Value-at-Risk and Expected Shortfall: historical, parametric, EWMA, Monte Carlo (normal & Student-t),
component VaR, and backtesting (Kupiec POF + Christoffersen independence)."""
import numpy as np
import pandas as pd
from scipy import stats


def portfolio_returns(rets: pd.DataFrame, w) -> pd.Series:
    return rets @ np.asarray(w)


def historical(pnl: np.ndarray, alpha=0.99):
    q = np.quantile(pnl, 1 - alpha)
    return -q, -pnl[pnl <= q].mean()


def parametric(mu, sigma, alpha=0.99):
    z = stats.norm.ppf(1 - alpha)
    var = -(mu + z * sigma)
    es = -(mu - sigma * stats.norm.pdf(z) / (1 - alpha))
    return var, es


def ewma_cov(rets: pd.DataFrame, lam=0.94) -> np.ndarray:
    """RiskMetrics exponentially weighted covariance: recent days count more."""
    x = rets.values - rets.values.mean(axis=0)
    w = lam ** np.arange(len(x))[::-1]
    w /= w.sum()
    return (x * w[:, None]).T @ x


def monte_carlo(mu_vec, cov, w, alpha=0.99, n=200_000, dist="normal", df=5, seed=7):
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(cov)
    z = rng.standard_normal((n, len(w)))
    if dist == "t":   # multivariate Student-t with the same covariance -> fatter tails
        g = rng.chisquare(df, size=(n, 1)) / df
        z = z / np.sqrt(g) * np.sqrt((df - 2) / df)
    sims = mu_vec + z @ L.T
    return historical(sims @ w, alpha)


def component_var(cov, w, alpha=0.99):
    """Euler allocation: each position's contribution; contributions sum to total parametric VaR."""
    w = np.asarray(w)
    sigma = np.sqrt(w @ cov @ w)
    z = -stats.norm.ppf(1 - alpha)
    marginal = z * (cov @ w) / sigma
    comp = w * marginal
    return pd.DataFrame({"weight": w, "marginal VaR": marginal, "component VaR": comp, "% of VaR": comp / comp.sum()})


def kupiec_pof(exceptions: int, n: int, alpha=0.99):
    """Likelihood-ratio test that the exception rate equals 1-alpha. Returns (LR stat, p-value)."""
    p = 1 - alpha
    x = exceptions
    phat = x / n
    if x == 0:
        lr = -2 * n * np.log(1 - p)
    else:
        lr = -2 * ((n - x) * np.log(1 - p) + x * np.log(p) - (n - x) * np.log(1 - phat) - x * np.log(phat))
    return lr, 1 - stats.chi2.cdf(lr, 1)


def christoffersen_independence(hits: np.ndarray):
    """Tests whether exceptions cluster (an exception today makes one tomorrow more likely)."""
    h = hits.astype(int)
    n00 = np.sum((h[:-1] == 0) & (h[1:] == 0)); n01 = np.sum((h[:-1] == 0) & (h[1:] == 1))
    n10 = np.sum((h[:-1] == 1) & (h[1:] == 0)); n11 = np.sum((h[:-1] == 1) & (h[1:] == 1))
    pi0 = n01 / max(n00 + n01, 1); pi1 = n11 / max(n10 + n11, 1); pi = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)

    def ll(p, a, b):
        return (a * np.log(1 - p) if a else 0) + (b * np.log(p) if b and p > 0 else 0)
    lr = -2 * (ll(pi, n00 + n10, n01 + n11) - ll(pi0, n00, n01) - ll(pi1, n10, n11))
    return lr, 1 - stats.chi2.cdf(lr, 1)


def basel_traffic_light(exceptions_250: int) -> str:
    return "green" if exceptions_250 <= 4 else "yellow" if exceptions_250 <= 9 else "red"


def rolling_backtest(rets: pd.DataFrame, w, window=500, alpha=0.99, lam=0.94):
    """1-day VaR forecast each day from the prior `window` days, compared with the next day's realized P&L."""
    w = np.asarray(w)
    port = portfolio_returns(rets, w).values
    out = []
    for t in range(window, len(rets)):
        hist = rets.iloc[t - window:t]
        hv, _ = historical(port[t - window:t], alpha)
        pv, _ = parametric(port[t - window:t].mean(), port[t - window:t].std(ddof=1), alpha)
        ev = -stats.norm.ppf(1 - alpha) * np.sqrt(w @ ewma_cov(hist, lam) @ w)
        out.append((rets.index[t], port[t], hv, pv, ev))
    return pd.DataFrame(out, columns=["date", "pnl", "Historical", "Parametric", "EWMA"]).set_index("date")
