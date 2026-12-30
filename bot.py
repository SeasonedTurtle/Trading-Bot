"""The paper-trading bot.

  python bot.py            run all day: risk check every minute, trades at most once a day
  python bot.py --status   show where things stand, trade nothing
  python bot.py --reset    clear a halt after YOU have looked at what happened
"""
import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import broker
import config as c
import risk
from strategy import MIN_HISTORY, target_weights

STATE = Path(__file__).with_name("state.json")
log = logging.getLogger("bot")


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else None


def save(s):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=1))
    tmp.replace(STATE)


def new_state(account_equity, start=c.CAPITAL):
    return {"account_start": account_equity, "start": start, "recent": {}, "halted": False,
            "last_trade_day": None, "pick": None, "pick_bar": None}


def bot_equity(account, s):
    """Value of the bot's own slice, so a $100k practice account still behaves like $1000."""
    return s["start"] + float(account.equity) - s["account_start"]


def orders_for(target, equity, held):
    """(sells, buys) in dollars. held = {symbol: market value}. Small changes are skipped."""
    sells, buys = {}, {}
    for sym, w in target.items():
        have = held.get(sym, 0.0)
        diff = w * equity - have
        if w == 0 and have > 0:
            sells[sym] = None                       # None = close the whole position
        elif abs(diff) >= c.MIN_TRADE * equity:
            (buys if diff > 0 else sells)[sym] = round(abs(diff), 2)
    return sells, buys


def fresh_enough(closes, today):
    if len(closes) < MIN_HISTORY:
        return False
    return 1 <= len(pd.bdate_range(closes.index[-1], today)) - 1 <= 3   # allows a long weekend


def place(client, sells, buys, day):
    from alpaca.trading.enums import OrderSide, TimeInForce
    from alpaca.trading.requests import MarketOrderRequest

    def submit(sym, dollars, side):
        return client.submit_order(MarketOrderRequest(
            symbol=sym, notional=dollars, side=side, time_in_force=TimeInForce.DAY,
            client_order_id=f"bot-{day}-{sym}-{side.value}")).id    # same id twice = rejected
    ids = []
    for sym, dollars in sells.items():
        log.info("SELL %s %s", sym, "all" if dollars is None else f"${dollars}")
        ids.append(client.close_position(sym).id if dollars is None
                   else submit(sym, dollars, OrderSide.SELL))
    if ids and not broker.wait_filled(client, ids):
        log.warning("sells not filled; skipping buys today")
        return
    for sym, dollars in buys.items():
        log.info("BUY %s $%s", sym, dollars)
        submit(sym, dollars, OrderSide.BUY)


def step(client, history=broker.history):
    """One pass: risk first, then (once a day) trading."""
    clock = client.get_clock()
    if not clock.is_open:
        return "closed"
    s, account = load(), client.get_account()
    positions = client.get_all_positions()
    if s is None:
        if positions:
            raise SystemExit("Account already holds positions. Use an empty paper account.")
        s = new_state(float(account.equity))
    strangers = {p.symbol for p in positions} - set(c.UNIVERSE)
    if strangers:
        raise SystemExit(f"Positions the bot did not open: {strangers}. Use a dedicated account.")

    now = clock.timestamp.astimezone(broker.NY)
    day = now.date().isoformat()
    eq = bot_equity(account, s)
    recent = [*s["recent"].values(), eq]
    if s["halted"] or risk.must_halt(eq, s["start"], recent):
        if not s["halted"]:
            log.error("HALT at $%.2f: selling everything. Review, then --reset.", eq)
        s["halted"] = True
        save(s)                                     # saved before selling, so a crash stays halted
        if positions:
            client.close_all_positions(cancel_orders=True)
        return "halted"

    s["recent"][day] = eq                           # today's latest value; prior days = last seen
    s["recent"] = dict(list(s["recent"].items())[-c.PEAK_WINDOW:])
    save(s)
    if s["last_trade_day"] == day or (now.hour, now.minute) < (9, 45):
        return "watching"

    _, closes = history()
    if not fresh_enough(closes, pd.Timestamp(day)):
        log.warning("price data missing or old; not trading")
        return "stale"
    bar = closes.index[-1]
    since = int((closes.index > pd.Timestamp(s["pick_bar"])).sum()) if s["pick_bar"] else 10**6
    if since >= c.REBALANCE_DAYS:
        s["pick"], s["pick_bar"] = target_weights(closes).to_dict(), bar.isoformat()
    scale = risk.exposure(eq, s["start"], recent)
    target = {k: v * scale for k, v in s["pick"].items()}
    assert all(0 <= w <= c.MAX_WEIGHT + 1e-9 for w in target.values()) and sum(target.values()) <= 1 + 1e-9
    held = {p.symbol: float(p.market_value) for p in positions}
    sells, buys = orders_for(target, eq, held)
    s["last_trade_day"] = day                       # saved first: a crash skips a day, never doubles up
    save(s)
    log.info("equity $%.2f  size %.0f%%  target %s", eq, scale * 100,
             {k: round(v, 2) for k, v in target.items() if v})
    place(client, sells, buys, day)
    return "traded"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler("bot.log")])
    client = broker.trading_client()
    if a.status or a.reset:
        s, account = load(), client.get_account()
        if s is None:
            print("Not started yet."); return
        eq = bot_equity(account, s)
        if a.reset:
            if client.get_all_positions():
                raise SystemExit("Still holding positions; let the halt finish selling first.")
            save(new_state(float(account.equity), start=eq))
            print(f"Reset. New start ${eq:.2f}, new floor ${eq * (1 - c.MAX_LOSS):.2f}."); return
        print(f"${eq:.2f}  floor ${risk.floor(s['start'], s['recent'].values()):.2f}  "
              f"{'HALTED' if s['halted'] else 'running'}")
        for p in client.get_all_positions():
            print(f"  {p.symbol}: ${float(p.market_value):.2f}")
        return
    last = None
    while True:
        try:
            result = step(client)
            if result != last:
                log.info(result); last = result
        except Exception:                           # network blips must not kill the risk checks
            log.exception("step failed; retrying in a minute")
        time.sleep(60)


if __name__ == "__main__":
    main()
