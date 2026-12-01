"""Latara gets many wake-up calls each morning; only the first may trade."""
import os
from datetime import datetime
from types import SimpleNamespace as NS

import latara.trader as T
from latara import config
from latara.timeutil import ET


def _bot(monkeypatch, tmp_path, calls):
    for k in list(os.environ):
        if k.startswith("LATARA_"):
            del os.environ[k]
    os.environ.update(ALPACA_API_KEY="k", ALPACA_SECRET_KEY="s",
                      LATARA_SESSION_MARKER=str(tmp_path / "last_session.txt"))
    monkeypatch.setattr(T, "now_et", lambda: datetime(2026, 12, 1, 9, 31, tzinfo=ET))
    bot = T.Latara.__new__(T.Latara)
    bot.cfg, bot.plans, bot.losers, bot.halted = config.load(), [], 0, ""

    def get_account():
        calls.append("account")
        return NS(trading_blocked=True, account_blocked=False)   # stop right after the marker check
    bot.tc = NS(get_clock=lambda: NS(is_open=True), get_account=get_account)
    return bot


def test_first_wakeup_takes_the_day_second_stands_down(monkeypatch, tmp_path):
    calls = []
    _bot(monkeypatch, tmp_path, calls).run()
    assert (tmp_path / "last_session.txt").read_text().strip() == "2026-12-01"
    assert calls == ["account"]
    _bot(monkeypatch, tmp_path, calls).run()
    assert calls == ["account"]          # second wake-up never touched the account


def test_yesterdays_marker_does_not_block_today(monkeypatch, tmp_path):
    (tmp_path / "last_session.txt").write_text("2026-11-30\n")
    calls = []
    _bot(monkeypatch, tmp_path, calls).run()
    assert calls == ["account"]
