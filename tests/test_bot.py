import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).parents[1]))
import backtest, bot, broker, config as c, risk, strategy

DAY = datetime(2026, 12, 29, 10, 0, tzinfo=broker.NY)


def prices(n=400, drift=.0006, seed=0, end="2026-12-28"):
    r = np.random.default_rng(seed).normal(drift, .008, (n, len(c.UNIVERSE)))
    return pd.DataFrame(100 * np.exp(r.cumsum(0)), index=pd.bdate_range(end=end, periods=n), columns=c.UNIVERSE)


class Fake:
    def __init__(self, equity=100_000, now=DAY):
        self.equity, self.now, self.pos, self.orders, self.closed = equity, now, {}, [], 0
    def get_clock(self): return NS(is_open=True, timestamp=self.now)
    def get_account(self): return NS(equity=str(self.equity))
    def get_all_positions(self): return [NS(symbol=k, market_value=str(v)) for k, v in self.pos.items()]
    def submit_order(self, o):
        self.orders.append(o); self.pos[o.symbol] = self.pos.get(o.symbol, 0) + (o.notional if o.side.value == "buy" else -o.notional)
        return NS(id=len(self.orders))
    def close_position(self, s): self.pos.pop(s); return NS(id=0)
    def get_order_by_id(self, i): return NS(status=NS(value="filled"))
    def close_all_positions(self, cancel_orders): self.pos = {}; self.closed += 1


@pytest.fixture(autouse=True)
def state(tmp_path, monkeypatch): monkeypatch.setattr(bot, "STATE", tmp_path / "state.json")

def hist(): p = prices(); return p, p

def test_weights_limits():
    for seed in range(30):
        w = strategy.target_weights(prices(seed=seed))
        assert (w >= 0).all() and w.max() <= c.MAX_WEIGHT and w.sum() <= 1 and (w > 0).sum() <= c.TOP_N

def test_goes_to_cash_in_downtrend(): assert strategy.target_weights(prices(drift=-.004)).sum() == 0

def test_risk_shape():
    assert risk.floor(1000, [1000]) == pytest.approx(900) and risk.floor(1000, [1200]) == pytest.approx(1080)
    assert risk.exposure(1000, 1000, [1000]) == pytest.approx(1) and risk.exposure(950, 1000, []) < .55
    assert risk.exposure(890, 1000, []) == 0
    assert risk.must_halt(919, 1000, []) and not risk.must_halt(925, 1000, [])

def test_only_uses_its_slice_and_trades_once_a_day():
    f = Fake()
    assert bot.step(f, hist) == "traded"
    assert 0 < sum(f.pos.values()) <= c.CAPITAL
    n = len(f.orders)
    assert bot.step(f, hist) == "watching" and len(f.orders) == n

def test_halt_sells_and_stays_halted():
    f = Fake(); bot.step(f, hist); f.equity -= 85
    assert bot.step(f, hist) == "halted" and not f.pos and f.closed == 1
    f.equity += 500
    assert bot.step(f, hist) == "halted" and not f.pos

def test_stale_data_blocks_trading():
    f = Fake(); p = prices(end="2026-12-01")
    assert bot.step(f, lambda: (p, p)) == "stale" and not f.orders

def test_refuses_foreign_positions():
    f = Fake(); f.pos = {"GME": 50}
    with pytest.raises(SystemExit): bot.step(f, hist)

def test_client_is_paper(monkeypatch):
    monkeypatch.setenv("ALPACA_PAPER_KEY", "x"); monkeypatch.setenv("ALPACA_PAPER_SECRET", "y")
    assert "paper-api" in broker.trading_client()._base_url.value

def test_backtest_no_lookahead():
    """Changing the future must not change the past."""
    p = prices(500); q = p.copy(); q.iloc[400:] *= 3
    def run(x):
        base = pd.DataFrame([strategy.target_weights(x.iloc[:i + 1]) for i in range(len(x))], index=x.index)
        return backtest.simulate(x, x, base, 260)[0].iloc[:140]
    pd.testing.assert_series_equal(run(p), run(q))

def test_backtest_flat_prices_only_lose_costs():
    p = prices(300) * 0 + 100.
    base = pd.DataFrame(.1, index=p.index, columns=p.columns)
    assert backtest.simulate(p, p, base, 260)[0].iloc[-1] == pytest.approx(1000 * (1 - .6 * c.COST_PER_SIDE))
