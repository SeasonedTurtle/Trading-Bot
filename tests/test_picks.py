import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).parents[1]))
import config as c, picks

ROOT = Path(__file__).parents[1]


def prices(n=400, names=("AAA", "BBB", "CCC", "SPY")):
    r = np.random.default_rng(1).normal(.001, .01, (n, len(names)))
    return pd.DataFrame(100 * np.exp(r.cumsum(0)), index=pd.bdate_range(end="2026-12-28", periods=n), columns=names)


def idea(s): return {"symbol": s, "reason": "r", "case_against": "a", "wrong_if": "w", "next_earnings": None, "sources": []}


class FakeClaude:
    """Replays canned responses and records each request."""
    def __init__(self, *replies): self.replies, self.sent = list(replies), []; self.beta = NS(messages=self)
    def stream(self, **kw):
        self.sent.append({**kw, "messages": list(kw["messages"])}); reply = self.replies.pop(0)
        class S:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def get_final_message(s): return reply
        return S()


def reply(stop, text="", container=None):
    u = NS(input_tokens=1000, output_tokens=100, cache_creation_input_tokens=0, cache_read_input_tokens=0, server_tool_use=None)
    return NS(stop_reason=stop, content=[NS(type="text", text="searching"), NS(type="text", text=text)], usage=u, container=container)


TABLE = pd.DataFrame({"price": [1., 2.]}, index=["AAA", "BBB"])
GOOD = json.dumps({"market_note": "m", "ideas": [idea("AAA")]})

def test_picks_cannot_trade():
    code = (ROOT / "picks.py").read_text()
    assert "trading_client" not in code and "submit_order" not in code and "alpaca" not in code
    assert "picks" not in (ROOT / "bot.py").read_text()

def test_screen_drops_downtrends_and_ignores_the_future():
    p = prices(); p["CCC"] = np.linspace(200, 100, len(p))
    assert "CCC" not in picks.screen(p).index
    q = p.copy(); q.iloc[350:] *= 3
    pd.testing.assert_frame_equal(picks.screen(p.iloc[:350]), picks.screen(q.iloc[:350]))

@pytest.mark.parametrize("symbols", [["GME"], ["AAA", "AAA"], list("ABCD")])
def test_rule_breaking_answers_are_rejected(symbols):
    with pytest.raises(SystemExit):
        picks.check({"ideas": [idea(s) for s in symbols]}, ["AAA", *"ABCD"])

def test_ask_resumes_a_paused_search():
    f = FakeClaude(reply("pause_turn", container=NS(id="box")), reply("end_turn", GOOD))
    answer, cost = picks.ask_claude(TABLE, "2026-12-29", f)
    assert answer["ideas"][0]["symbol"] == "AAA" and cost == pytest.approx(2 * (.004 + .002))
    assert f.sent[1]["container"] == "box" and f.sent[1]["messages"][-1]["role"] == "assistant"

@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_unfinished_answers_are_rejected(stop):
    with pytest.raises(SystemExit): picks.ask_claude(TABLE, "2026-12-29", FakeClaude(reply(stop, GOOD)))

def test_second_ask_in_a_week_is_free(tmp_path, monkeypatch, capsys):
    log = tmp_path / "picks.jsonl"; monkeypatch.setattr(picks, "LOG", log)
    today = picks.datetime.now(picks.broker.NY).date().isoformat()
    log.write_text(json.dumps({"day": today, "shortlist": ["AAA"], "cost": .1, "market_note": "m", "ideas": [idea("AAA")]}))
    monkeypatch.setattr(picks, "ask_claude", lambda *a: pytest.fail("paid twice"))
    monkeypatch.setattr(sys, "argv", ["picks.py"]); picks.main()
    assert "AAA" in capsys.readouterr().out

def test_score_buys_next_open_and_waits_a_month():
    p = prices(60); day = p.index[10].date().isoformat()
    e = {"day": day, "shortlist": ["AAA", "BBB"], "ideas": [idea("AAA")]}
    t = picks.score([e], p, p)
    assert t.idea[0] == pytest.approx(p.AAA.iloc[31] / p.AAA.iloc[11] - 1 - 2 * c.COST_PER_SIDE)
    assert picks.score([{**e, "day": p.index[-5].date().isoformat()}], p, p).empty
