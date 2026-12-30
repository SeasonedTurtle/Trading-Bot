"""Replay history. Decide on the close, trade at the NEXT open, pay costs.

  python backtest.py                 uses Alpaca data (needs keys in .env)
  python backtest.py --csv DIR       uses DIR/<SYMBOL>.csv with date,open,close (adjusted)
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import config as c
import risk
from strategy import MIN_HISTORY, target_weights


def simulate(opens, closes, base, begin, days=None, restart_after=None):
    """Run from row `begin`. `base` = precomputed strategy weights per row (row i uses data <= i).
    After a halt: stay in cash forever, or restart after `restart_after` days if given."""
    O, C, B = opens.values, closes.values, base.values
    end = len(C) if days is None else min(len(C), begin + days)
    cash, units, start = c.CAPITAL, np.zeros(C.shape[1]), c.CAPITAL
    recent, curve = [c.CAPITAL], []
    halted_for, halts, traded = None, 0, 0.0
    want, pick, age = None, None, 0
    pick = B[begin - 1]
    want = pick * 1.0
    for i in range(begin, end):
        if want is not None:                       # execute yesterday's decision at today's open
            eq = cash + units @ O[i]
            diff = want * eq - units * O[i]
            exits = (want == 0) & (units > 0)
            diff[(np.abs(diff) < c.MIN_TRADE * eq) & ~exits] = 0
            fee = np.abs(diff).sum() * c.COST_PER_SIDE
            units = units + diff / O[i]
            cash -= diff.sum() + fee
            traded += np.abs(diff).sum() / eq
        eq = cash + units @ C[i]
        curve.append(eq)
        recent.append(eq)
        if halted_for is not None:
            halted_for += 1
            if restart_after and halted_for >= restart_after:
                halted_for, start, recent, age = None, eq, [eq], c.REBALANCE_DAYS
            else:
                want = np.zeros_like(units)
                continue
        elif risk.must_halt(eq, start, recent):
            halted_for, halts, want = 0, halts + 1, np.zeros_like(units)
            continue
        age += 1
        if age >= c.REBALANCE_DAYS:
            pick, age = B[i], 0
        want = pick * risk.exposure(eq, start, recent)
    return pd.Series(curve, index=closes.index[begin:end]), halts, traded


def stats(curve, first=c.CAPITAL):
    r = pd.concat([pd.Series([first]), curve]).pct_change().dropna()
    full = np.r_[first, curve.values]
    years = len(curve) / 252
    return {"yearly return": (full[-1] / first) ** (1 / years) - 1,
            "worst drop": (full / np.maximum.accumulate(full) - 1).min(),
            "sharpe": r.mean() / r.std() * np.sqrt(252) if r.std() else 0.0}


def month_trials(opens, closes, base, days=21, step=1):
    """Pretend you launched the bot with $1000 on every possible day and ran it one month."""
    spy, rows = closes["SPY"], []
    for b in range(MIN_HISTORY, len(closes) - days + 1, step):
        curve, halts, _ = simulate(opens, closes, base, b, days)
        rows.append((curve.iloc[-1], curve.min(), curve.max(), halts,
                     c.CAPITAL * spy.iloc[b + days - 1] / opens["SPY"].iloc[b]))
    return pd.DataFrame(rows, columns=["final", "low", "high", "halts", "spy"])


def report(opens, closes):
    base = pd.DataFrame([target_weights(closes.iloc[max(0, i + 1 - MIN_HISTORY):i + 1])
                         for i in range(len(closes))], index=closes.index)
    b = MIN_HISTORY
    bot, halts, traded = simulate(opens, closes, base, b, restart_after=21)
    spy = c.CAPITAL * closes["SPY"].iloc[b:] / opens["SPY"].iloc[b]
    cut = len(bot) * 7 // 10
    print(f"\n{closes.index[b].date()} to {closes.index[-1].date()}  {list(closes.columns)}")
    for label, a, s, f0, f1 in [("ALL", bot, spy, c.CAPITAL, c.CAPITAL),
                                ("LAST 30%", bot[cut:], spy[cut:], bot.iloc[cut-1], spy.iloc[cut-1])]:
        for name, cur, f in (("bot", a, f0), ("SPY", s, f1)):
            x = stats(cur, f)
            print(f"{label:9}{name}: {x['yearly return']:+7.1%}/yr  worst drop {x['worst drop']:7.1%}"
                  f"  sharpe {x['sharpe']:.2f}")
    print(f"halts: {halts}   turnover: {traded / (len(bot) / 252):.1f}x/yr")
    t = month_trials(opens, closes, base)
    print(f"\nOne-month launches with ${c.CAPITAL:.0f} ({len(t)} overlapping start days)")
    for q in (.05, .5, .95):
        print(f"  {q:4.0%} percentile: bot ${t.final.quantile(q):7.2f}   SPY ${t.spy.quantile(q):7.2f}")
    print(f"  made money:       bot {(t.final > 1000).mean():5.1%}   SPY {(t.spy > 1000).mean():5.1%}")
    print(f"  ended >= $1100:   bot {(t.final >= 1100).mean():5.1%}   SPY {(t.spy >= 1100).mean():5.1%}")
    print(f"  closed below $900 at any point: bot {(t.low < 900).sum()} of {len(t)}   worst low ${t.low.min():.2f}")
    print(f"  beat SPY:         {(t.final > t.spy).mean():.1%}")
    return bot, spy, t


def load_csv(folder):
    frames = {p.stem.upper(): pd.read_csv(p, index_col="date", parse_dates=True)
              for p in sorted(Path(folder).glob("*.csv"))}
    return (pd.DataFrame({k: v[f] for k, v in frames.items()}).dropna() for f in ("open", "close"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    a = ap.parse_args()
    if a.csv:
        o, cl = load_csv(a.csv)
    else:
        import broker
        o, cl = broker.history("2016-01-04")
    if len(cl) < MIN_HISTORY + 63:
        raise SystemExit(f"Only {len(cl)} days of data; not enough to test.")
    report(o, cl)
