# VaR & risk – study guide

**VaR (99%, 1-day):** the loss you should exceed on only 1 day in 100. It says nothing about *how bad* those days are. **Expected Shortfall** is the average loss on those worst 1% of days; Basel's FRTB replaced VaR with ES (97.5%) for that reason.

**Three families of method**
- *Historical simulation:* re-run the last N days of actual returns on today's portfolio and take the 1st percentile. No distribution assumption, but only knows what happened in the window.
- *Parametric:* assume normal returns, VaR = z × σ (z = 2.33 at 99%). Fast, but misses fat tails.
- *Monte Carlo:* simulate thousands of scenarios from a model (here normal and Student-t). Flexible, handles options and non-linear positions.
- *EWMA:* parametric with σ that weights recent days more (λ = 0.94). Reacts fast to volatility spikes.

**Component VaR:** weight × marginal VaR. Tells a risk manager which position to cut. In this portfolio US equity is most of the risk even though bonds are a fifth of the money, because bonds are low-vol and often move against stocks.

**Backtesting**
- Count exceptions (loss > VaR). At 99% over 250 days you expect 2.5.
- *Kupiec test:* is the number of exceptions consistent with 1%?
- *Christoffersen test:* do exceptions cluster? (Here they do: VaR is too slow when volatility jumps.)
- *Basel traffic light:* 0–4 exceptions in 250 days green, 5–9 yellow (capital add-on), 10+ red.

**Talking points**
- Kurtosis of 12.6 means a normal model badly underestimates tail risk; the t-distribution Monte Carlo closes some of the gap, most visibly in ES.
- Historical VaR passed coverage but every method failed independence, so I'd pair VaR with stress tests. The stress losses were ~10x 1-day VaR.
- √10 scaling assumes i.i.d. returns, which the clustering result says is not true.

**Likely questions**
- *VaR limitations?* Not subadditive (can penalize diversification), ignores tail size, depends on the window, assumes liquidity.
- *Why log returns?* They add over time and keep prices positive.
- *How do you VaR an options book?* Full revaluation Monte Carlo, or delta-gamma approximation.
