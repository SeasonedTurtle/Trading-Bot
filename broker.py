"""Alpaca connection. PAPER ONLY: paper=True is fixed, and live keys do not work there."""
import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
from dotenv import load_dotenv
import config as c

NY = ZoneInfo("America/New_York")


def _keys():
    load_dotenv()
    k, s = os.getenv("ALPACA_PAPER_KEY"), os.getenv("ALPACA_PAPER_SECRET")
    if not k or not s:
        raise SystemExit("Put ALPACA_PAPER_KEY and ALPACA_PAPER_SECRET in .env (see README).")
    return k, s


def trading_client():
    from alpaca.trading.client import TradingClient
    return TradingClient(*_keys(), paper=True)


def history(start=None, symbols=None):
    """(opens, closes), split/dividend adjusted, finished days only (never today's partial bar)."""
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame
    today = datetime.now(NY).replace(hour=0, minute=0, second=0, microsecond=0)
    begin = datetime.fromisoformat(start).replace(tzinfo=NY) if start else today - timedelta(days=500)
    df = StockHistoricalDataClient(*_keys()).get_stock_bars(StockBarsRequest(
        symbol_or_symbols=symbols or c.UNIVERSE, start=begin, end=today - timedelta(minutes=1),
        timeframe=TimeFrame.Day, adjustment=Adjustment.ALL, feed=DataFeed.SIP)).df
    out = []
    for f in ("open", "close"):
        x = df[f].unstack("symbol").dropna()
        x.index = x.index.tz_convert(NY).tz_localize(None).normalize()
        out.append(x[symbols or c.UNIVERSE])
    return tuple(out)


def wait_filled(client, order_ids, timeout=60):
    """True only if every order completely filled."""
    end = time.time() + timeout
    left = set(order_ids)
    while left and time.time() < end:
        for oid in list(left):
            status = client.get_order_by_id(oid).status.value
            if status == "filled":
                left.discard(oid)
            elif status in ("canceled", "expired", "rejected"):
                return False
        if left:
            time.sleep(1)
    return not left
