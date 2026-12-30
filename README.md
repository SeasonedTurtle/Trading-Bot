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

## Claude's stock ideas (advice only)
`picks.py` ranks 54 big US stocks by price trend, then Claude searches the news and suggests 0 to 3 of them,
each with the case against it. It cannot place orders, and the bot never sees its ideas.

    python picks.py --screen   # just the ranking, free (needs the Alpaca keys)
    python picks.py            # adds Claude's ideas; needs ANTHROPIC_API_KEY in .env (console.anthropic.com)
    python picks.py --score    # how past ideas did against SPY

Each Claude call costs real money and the cost is printed. It asks at most once every 7 days. On $1000, every $1 a
month is 1.2% a year, so set a low spend limit in the Console. Don't act on the ideas with real money
until --score has at least 30 finished ideas that beat both SPY and the shortlist.

## Files
config.py knobs | strategy.py what to hold | risk.py limits | backtest.py history test
broker.py Alpaca connection | bot.py the running bot | picks.py Claude's ideas | CLAUDE.md rules Claude Code follows
