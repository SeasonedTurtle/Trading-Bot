# Tradebot: rules for Claude Code
Goal: the best risk-adjusted return after costs, compared with holding SPY. It is NOT "reach $1100".

- Paper trading only. Never add a live mode, live keys, or paper=False.
- Never read, print or commit .env.
- Never add leverage, margin, shorting, options, or "bet bigger to catch up" logic.
- risk.py outranks strategy.py. Do not loosen MAX_LOSS, HALT_BUFFER or MAX_WEIGHT to improve a backtest.
- Decisions may only use data up to that day's close; trades fill at the next open. Keep the look-ahead test.
- The LAST 30% section of the backtest is the exam. Choose ideas on earlier data only. Look at the
  exam once per idea, and log every idea tried (failures too) in EXPERIMENTS.md with its numbers.
- Prefer fewer knobs. If a small change to a knob ruins the result, it was luck.
- Run `python -m pytest -q` and `python backtest.py` after every change and report the results even if worse.
- If the bot halts, explain why. Only the owner runs --reset.

## Where the project stands (Dec 29, 2026)
- Version 1 works in tests but does NOT beat SPY. Do not present it as profitable.
- Backtest 2012-2021 on SPY/QQQ/IWM/EEM: bot +5.2%/yr, worst drop -12.6%; SPY +14.4%/yr, worst drop -33.7%.
- Backtest 2005-2021 on SPY/IWM/EEM: bot +3.0%/yr, worst drop -13.1%; SPY +9.8%/yr, worst drop -55.2%.
- Not yet done: the Alpaca connection has never been tried with real paper keys, and the real 6-ETF list
  in config.py (with EFA, GLD, TLT) has never been backtested.

## Next steps
1. Owner adds paper keys to .env (see README). Run the tests, then `python backtest.py` on Alpaca data.
2. Record that result as the baseline in EXPERIMENTS.md.
3. Propose 3 ideas to beat SPY after costs. Test them one at a time under the rules above.
4. Paper trade for a few months before the owner even considers real money.
