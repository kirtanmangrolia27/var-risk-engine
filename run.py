"""Risk report for a $10mm multi-asset portfolio: VaR/ES five ways, component VaR, backtest, stress tests.

python run.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from risk.data import prices
from risk import var as V

PORTFOLIO = {"SPY": 0.30, "QQQ": 0.15, "EFA": 0.10, "EEM": 0.05, "TLT": 0.15, "IEF": 0.05,
             "HYG": 0.08, "GLD": 0.07, "JPM": 0.025, "XOM": 0.025}
NOTIONAL = 10_000_000
ALPHA = 0.99
tick, w = list(PORTFOLIO), np.array(list(PORTFOLIO.values()))

px = prices(tick)
rets = np.log(px / px.shift(1)).dropna()
last2y = rets.iloc[-504:]
port = V.portfolio_returns(last2y, w).values
mu, cov = last2y.mean().values, last2y.cov().values

rows = {
    "Historical simulation": V.historical(port, ALPHA),
    "Parametric (normal)": V.parametric(port.mean(), port.std(ddof=1), ALPHA),
    "EWMA (λ=0.94)": V.parametric(0.0, np.sqrt(w @ V.ewma_cov(last2y) @ w), ALPHA),
    "Monte Carlo (normal)": V.monte_carlo(mu, cov, w, ALPHA),
    "Monte Carlo (Student-t, 5 df)": V.monte_carlo(mu, cov, w, ALPHA, dist="t"),
}
tab = pd.DataFrame(rows, index=["1-day 99% VaR", "1-day 99% ES"]).T
tab_usd = tab * NOTIONAL
tab_usd["10-day VaR (√10 scaling)"] = tab_usd["1-day 99% VaR"] * np.sqrt(10)
print(f"Data {px.index[0].date()} to {px.index[-1].date()} ({len(rets):,} days). Estimation window: last 504 days.")
print(f"Portfolio ${NOTIONAL/1e6:.0f}mm, annualized vol {port.std()*np.sqrt(252):.1%}, "
      f"skew {pd.Series(port).skew():.2f}, excess kurtosis {pd.Series(port).kurt():.2f}")
print("\nVaR / Expected Shortfall ($)\n" + tab_usd.round(0).to_string())

comp = V.component_var(cov, w, ALPHA); comp.index = tick
comp["component VaR $"] = comp["component VaR"] * NOTIONAL
print("\nComponent VaR (parametric, Euler allocation)\n" + comp[["weight", "component VaR $", "% of VaR"]].round(3).to_string())

# ---- backtest: daily 99% VaR forecasts over the full history ----
bt = V.rolling_backtest(rets, w, window=500, alpha=ALPHA)
bt_rows = {}
for m in ["Historical", "Parametric", "EWMA"]:
    hits = (bt["pnl"] < -bt[m]).values
    lr, p = V.kupiec_pof(hits.sum(), len(hits), ALPHA)
    lri, pi = V.christoffersen_independence(hits)
    last250 = hits[-250:].sum()
    bt_rows[m] = {"days": len(hits), "exceptions": int(hits.sum()), "expected": len(hits) * (1 - ALPHA),
                  "exception rate": hits.mean(), "Kupiec p-value": p, "Independence p-value": pi,
                  "last 250d exceptions": int(last250), "Basel zone (last 250d)": V.basel_traffic_light(last250)}
btab = pd.DataFrame(bt_rows).T
print("\nBacktest of 1-day 99% VaR\n" + btab.to_string())

# ---- historical stress tests: replay real crisis windows on today's weights ----
scen = {"GFC: Lehman (2008-09-12 to 2008-10-10)": ("2008-09-12", "2008-10-10"),
        "Euro crisis / US downgrade (2011-07-22 to 2011-08-08)": ("2011-07-22", "2011-08-08"),
        "COVID crash (2020-02-19 to 2020-03-23)": ("2020-02-19", "2020-03-23"),
        "2022 rate shock (2022-01-03 to 2022-10-12)": ("2022-01-03", "2022-10-12")}
stress = {}
for k, (a, b) in scen.items():
    r = np.log(px.loc[b] / px.loc[px.index[px.index.get_indexer([pd.Timestamp(a)], method="nearest")[0]]])
    stress[k] = {"P&L $": float(NOTIONAL * (w @ (np.exp(r.values) - 1))), **{t: float(np.exp(r[t]) - 1) for t in tick}}
stab = pd.DataFrame(stress).T
print("\nHistorical stress tests (today's weights)\n" + stab[["P&L $"]].round(0).to_string())

with pd.ExcelWriter("output/risk_report.xlsx", engine="openpyxl") as xw:
    tab_usd.to_excel(xw, sheet_name="VaR & ES ($)")
    comp.to_excel(xw, sheet_name="Component VaR")
    btab.to_excel(xw, sheet_name="Backtest")
    stab.to_excel(xw, sheet_name="Stress tests")
    bt.to_excel(xw, sheet_name="Daily VaR series")
    pd.Series(PORTFOLIO).to_frame("weight").to_excel(xw, sheet_name="Portfolio")

fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(bt.index, bt["pnl"] * NOTIONAL / 1e3, lw=0.4, color="grey", label="Daily P&L")
for m, c in [("Historical", "#1F3864"), ("EWMA", "#C55A11")]:
    ax.plot(bt.index, -bt[m] * NOTIONAL / 1e3, lw=0.9, color=c, label=f"−VaR {m}")
hits = bt["pnl"] < -bt["EWMA"]
ax.scatter(bt.index[hits], bt["pnl"][hits] * NOTIONAL / 1e3, s=6, color="red", label="EWMA exception", zorder=3)
ax.set_ylabel("$000"); ax.set_title("1-day 99% VaR backtest, $10mm portfolio"); ax.legend(fontsize=7, loc="lower left")
fig.tight_layout(); fig.savefig("output/var_backtest.png", dpi=150)
print("\nWrote output/risk_report.xlsx and output/var_backtest.png")
