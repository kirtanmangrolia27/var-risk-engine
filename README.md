# VaR and Portfolio Risk Engine

A market-risk report for a $10mm, 10-asset multi-asset portfolio: Value-at-Risk and Expected Shortfall computed five ways, component VaR, regulatory-style backtesting and historical stress tests, using about 20 years of daily prices.

## Why it matters
VaR and Expected Shortfall are the standard daily risk numbers at banks, asset managers and hedge funds. Basel's market-risk rules are built on them, and every risk desk reports them. The hard part is not computing one number but knowing which method to trust. This engine compares methods side by side, backtests them against real P&L the way regulators do, and shows which positions drive the risk.

## Key results (run on 2026-11-27, data 2007-04-11 to 2026-11-19, 4,935 days)
Portfolio: SPY 30%, QQQ 15%, TLT 15%, EFA 10%, HYG 8%, GLD 7%, EEM 5%, IEF 5%, JPM 2.5%, XOM 2.5%. Estimation window: the last 504 days. Annualized vol 12.3%, skew 0.45, **excess kurtosis 12.59** (fat tails).

| Method | 1-day 99% VaR | 1-day 99% ES | 10-day VaR (√10) |
|---|---|---|---|
| Historical simulation | $237,550 | $301,932 | $751,199 |
| Parametric (normal) | $177,183 | $203,550 | $560,301 |
| EWMA (λ = 0.94) | $231,625 | $265,365 | $732,463 |
| Monte Carlo (normal) | $177,483 | $203,932 | $561,249 |
| Monte Carlo (Student-t, 5 df) | $198,411 | $261,282 | $627,430 |

- **Normal-based VaR understates risk by about 25%** compared with historical simulation, because returns are fat-tailed.
- **Component VaR:** SPY and QQQ are 45% of the weights but 64% of VaR. Treasuries (TLT + IEF) are 20% of the weights but under 5% of VaR, which is diversification at work.
- **Backtest (4,435 days of out-of-sample forecasts):**

| | Exceptions | Expected | Kupiec p | Independence p | Last-250-day exceptions | Basel zone |
|---|---|---|---|---|---|---|
| Historical | 50 | 44.4 | 0.403 | 0.00002 | 3 | green |
| Parametric | 85 | 44.4 | 0.000 | 0.00003 | 4 | green |
| EWMA | 111 | 44.4 | 0.000 | 0.028 | 7 | yellow |

  Historical VaR passes the coverage test. Parametric and EWMA have too many exceptions. All three show clustered exceptions (independence p < 0.05), the classic weakness of VaR when volatility regimes shift.
- **Stress tests on today's weights:** 2022 rate shock −$2.30mm, COVID crash −$2.09mm, Lehman 2008 −$1.93mm, 2011 euro crisis / US downgrade −$0.93mm. The worst is roughly 10x the 1-day historical VaR.

![VaR backtest](output/var_backtest.png)

## Methodology
- **Data:** daily adjusted closes from Yahoo Finance via `yfinance`, cached in `data/`.
- **Historical simulation:** the 1st percentile of portfolio P&L over the 504-day window. ES is the average loss beyond VaR.
- **Parametric:** VaR = z(99%) × σ_p × value, with σ_p = √(wᵀΣw).
- **EWMA:** RiskMetrics covariance with λ = 0.94, which puts more weight on recent volatility.
- **Monte Carlo:** 200,000 simulated days drawn from a multivariate normal, and from a multivariate Student-t (5 degrees of freedom) for fat tails.
- **Component VaR:** Euler allocation, wᵢ × ∂VaR/∂wᵢ. The components sum exactly to total VaR.
- **Backtesting:** a rolling 500-day window produces each day's VaR, compared with the next day's actual P&L. The Kupiec proportion-of-failures test checks the exception count. The Christoffersen test checks whether exceptions cluster. The Basel traffic light classifies the last 250 days.
- **Stress tests:** replay each historical window's cumulative asset returns on today's weights.

## Project structure
```
run.py             risk report: VaR/ES, component VaR, backtests, stress tests, outputs
risk/var.py        VaR/ES methods, component VaR, Kupiec and Christoffersen tests, Basel zones
risk/data.py       price download and cache
tests/test_var.py  7 tests
output/            risk_report.xlsx and var_backtest.png
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py     # writes output/risk_report.xlsx and output/var_backtest.png
pytest -q         # 7 tests
```

## Tech stack
Python 3.11+, NumPy, pandas, SciPy, yfinance, matplotlib, openpyxl.

## Limitations and next steps
- 10-day VaR uses √10 scaling, which assumes i.i.d. returns. The independence test shows that assumption is wrong.
- The portfolio holds ETFs and two stocks, with no options or other non-linear positions, so full revaluation isn't needed.
- Next steps: filtered historical simulation (GARCH-scaled), ES backtesting under FRTB, and hypothetical stress scenarios.

Numbers update with new prices on every run. Not investment advice.
