# Experiments
| Date | Idea | Data | Earlier period | Last 30% | Keep? |
|---|---|---|---|---|---|
| 2026-12-30 | Baseline (config.py as is) | Yahoo, adjusted, 2005-11 to 2026-12 | +6.8%/yr, drop -10.7%, sharpe 0.79 (SPY +9.3%, -55.2%, 0.54) | +5.9%/yr, drop -10.3%, sharpe 0.70 (SPY +14.4%, -24.5%, 0.88) | yes |
| 2026-12-30 | Trade less: REBALANCE_DAYS 10 / 21 / 42 | same | sharpe 0.82 / 0.61 / 0.55 | not looked at | no: 10 is a hair better, 21 much worse = luck |
| 2026-12-30 | More risk: VOL_TARGET 0.14 / 0.15 / 0.18 | same | +7.9 / +7.6 / +7.1%/yr, drop -11.3 / -13.1 / -14.6% | not looked at | no: small, fades with more risk, still behind SPY |
| 2026-12-30 | Put spare cash in SPY while SPY is above its 200-day average | same | +7.0%/yr, drop -14.1%, sharpe 0.76 | not looked at | no: more drop, no real gain |

"Earlier period" ends 2020-08-25. Backtests treat idle cash as earning nothing.
