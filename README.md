# VaR & Portfolio Risk Engine

Market-risk report for a $10mm, 10-asset multi-asset portfolio (US/intl/EM equity, Treasuries, high yield, gold, two single stocks) using ~20 years of daily prices (2007–2026, Yahoo Finance).

```bash
pip install -r requirements.txt
python run.py     # writes output/risk_report.xlsx and output/var_backtest.png
pytest -q         # 7 tests
```

## What it computes
- **1-day 99% VaR and Expected Shortfall, five ways:** historical simulation, parametric (normal), RiskMetrics EWMA (λ = 0.94), Monte Carlo with multivariate normal shocks, and Monte Carlo with multivariate Student-t shocks (fat tails), plus 10-day VaR by √10 scaling.
- **Component VaR** (Euler allocation) showing which positions drive risk; components sum exactly to total VaR.
- **Backtesting:** ~4,400 daily out-of-sample VaR forecasts from a rolling 500-day window, compared with next-day P&L. Kupiec proportion-of-failures test, Christoffersen independence test, Basel traffic-light zone on the last 250 days.
- **Historical stress tests:** replays Lehman 2008, the 2011 US downgrade, the COVID crash and the 2022 rate shock on today's weights.

## Results (run 2026-11-19)
| Method | 1-day 99% VaR | 1-day 99% ES |
|---|---|---|
| Historical | $237.6k | $301.9k |
| Parametric (normal) | $177.2k | $203.6k |
| EWMA | $231.6k | $265.4k |
| Monte Carlo normal | $177.5k | $203.9k |
| Monte Carlo Student-t | $198.4k | $261.3k |

- Returns have excess kurtosis of 12.6, so normal-based VaR understates risk by about 25% vs historical.
- SPY + QQQ are 45% of the weights but 64% of VaR; Treasuries are 20% of weights but under 5% of VaR (diversification).
- Backtest: historical VaR had 50 exceptions vs 44 expected (Kupiec p = 0.40, passes); parametric (85) and EWMA (111) fail. All three show clustered exceptions (independence p < 0.05), which is the classic weakness of VaR in volatility regimes.
- Worst stress: 2022 rate shock −$2.30mm, COVID −$2.09mm, Lehman −$1.93mm, roughly 10x the 1-day VaR.

Numbers update every run with new prices. Not investment advice.
