# Tradebot (paper money)
Once a week it picks up to 2 of 6 ETFs with the strongest 3/6/12-month trend and holds cash when
nothing is trending. Risk rules override it: no borrowing, max 50% per ETF, smaller positions as losses
grow, and sell-everything-and-stop at $920 on a $1000 start.

The $900 floor is a design limit, not a guarantee. Prices can jump past it overnight.

## Set up
1. Make a free account at alpaca.markets and switch to Paper. Generate **paper** API keys.
   Any paper balance works: the bot only uses a $1000 slice. Don't trade anything else in that account.
2. In this folder:

       python3 -m venv .venv && source .venv/bin/activate
       pip install -r requirements.txt
       cp .env.example .env      # then type your two paper keys into .env yourself
       python -m pytest -q
       python backtest.py
       python bot.py             # leave running while the market is open

3. `python bot.py --status` shows where it stands. After a halt, `python bot.py --reset` restarts it.

The computer must stay on and awake during market hours (9:30-4:00 New York time). If it is off, nothing
is watching the losses.

## Files
config.py knobs | strategy.py what to hold | risk.py limits | backtest.py history test
broker.py Alpaca connection | bot.py the running bot | CLAUDE.md rules Claude Code follows
