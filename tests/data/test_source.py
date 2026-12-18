"""Tes pemilihan sumber data E2 (M3): mt5_api otomatis atau file_import CSV."""

from pathlib import Path

import pandas as pd
import pytest

import mclab.data.source as source

DEALS_HEADER = "time,type,entry,magic,position_id,volume,price,commission,swap,profit,fee,symbol,comment\n"
BARS_HEADER = "time,open,high,low,close\n"


def _write_csvs(tmp_path: Path):
    deals = tmp_path / "deals.csv"
    deals.write_text(
        DEALS_HEADER
        + "2026-09-01 01:00:00,0,0,1001,1,0.1,2650.0,-0.7,0.0,0.0,0.0,XAUUSD,a\n"
        + "2026-09-01 02:00:00,1,1,1001,1,0.1,2655.0,-0.7,0.0,50.0,0.0,XAUUSD,b\n",
        encoding="utf-8",
    )
    bars = tmp_path / "bars.csv"
    bars.write_text(
        BARS_HEADER + "2026-09-01 01:00:00,2650.0,2652.0,2649.0,2651.0\n",
        encoding="utf-8",
    )
    return deals, bars


class FakeConnector:
    name = "mt5_api"

    def __init__(self, balance=1234.5):
        self.calls = []
        self.balance = balance

    def deals(self, symbol, start=None, end=None):
        self.calls.append(("deals", symbol, start, end))
        return pd.DataFrame(
            [
                {
                    "time": pd.Timestamp("2026-09-01"),
                    "type": 0,
                    "entry": 0,
                    "magic": 1,
                    "position_id": 1,
                    "volume": 0.1,
                    "price": 1.0,
                    "commission": 0.0,
                    "swap": 0.0,
                    "profit": 0.0,
                    "fee": 0.0,
                    "symbol": symbol,
                    "comment": "",
                }
            ]
        )

    def bars(self, symbol, timeframe, start=None, end=None):
        self.calls.append(("bars", symbol, timeframe, start, end))
        return pd.DataFrame([{"time": pd.Timestamp("2026-09-01"), "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5}])

    def account_info(self):
        self.calls.append(("account_info",))
        return {"mode": "real", "currency": "USD", "leverage": 500, "balance": self.balance}


def _status(available):
    return {
        "available": available,
        "platform": "win32" if available else "linux",
        "package_installed": available,
        "detail": "siap" if available else "tidak ada MT5",
    }


def test_mt5_used_when_available(monkeypatch):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(True))
    conn = FakeConnector()
    cfg = {"symbol": "XAUUSD", "timeframe": "M15", "connector": {"source": "mt5_api"}, "history": {"lookback_days": 30}}
    out = source.load_inputs(cfg, mt5_connector=conn, now="2026-10-01 00:00:00")
    assert out["source"] == "mt5_api" and out["notice"] is None
    assert len(out["deals"]) == 1 and len(out["bars"]) == 1
    assert out["balance_now"] == 1234.5
    d_call = next(c for c in conn.calls if c[0] == "deals")
    assert d_call[1] == "XAUUSD"
    assert d_call[2] == pd.Timestamp("2026-09-01")
    assert d_call[3] == pd.Timestamp("2026-10-02")


def test_missing_mt5_without_csv_raises_with_deals_hint(monkeypatch):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(False))
    cfg = {"symbol": "XAUUSD", "connector": {"source": "mt5_api"}}
    with pytest.raises(ValueError, match="--deals"):
        source.load_inputs(cfg)


def test_missing_mt5_falls_back_to_csv_with_notice(monkeypatch, tmp_path):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(False))
    deals, bars = _write_csvs(tmp_path)
    events = []
    cfg = {"symbol": "XAUUSD", "connector": {"source": "mt5_api"}}
    out = source.load_inputs(cfg, deals_path=str(deals), bars_path=str(bars), emit=lambda *a: events.append(a))
    assert out["source"] == "file_import"
    assert "CSV" in out["notice"] and str(deals) in out["notice"]
    assert len(out["deals"]) == 2 and len(out["bars"]) == 1
    assert events and events[0][0] == "LOADING_DATA"


def test_file_import_config_ignores_mt5(monkeypatch, tmp_path):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(True))
    deals, _ = _write_csvs(tmp_path)
    cfg = {"connector": {"source": "file_import"}}
    out = source.load_inputs(cfg, deals_path=str(deals))
    assert out["source"] == "file_import" and out["bars"] is None


def test_recorder_ea_uses_csv_and_loads_snapshots(monkeypatch, tmp_path):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(False))
    deals, bars = _write_csvs(tmp_path)
    (tmp_path / "mclab_equity_123.csv").write_text(
        "time_server;balance;equity;margin;free_margin;positions\n1700000000;10000;10050;100;9900;2\n",
        encoding="utf-8",
    )
    cfg = {"connector": {"source": "recorder_ea"}}
    out = source.load_inputs(cfg, deals_path=str(deals), bars_path=str(bars))
    assert out["source"] == "file_import" and "recorder_ea" in out["notice"]
    assert out["recorder"]["equity"] is not None and len(out["recorder"]["equity"]) == 1
    assert out["recorder"]["positions"] is None


def test_recorder_ea_without_csv_and_without_mt5_fails_clearly(monkeypatch):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(False))
    with pytest.raises(ValueError, match="--deals"):
        source.resolve_source({"connector": {"source": "recorder_ea"}})


def test_recorder_ea_uses_mt5_when_available(monkeypatch):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(True))
    out = source.resolve_source({"connector": {"source": "recorder_ea"}})
    assert out["source"] == "mt5_api" and out["recorder"] is True


def test_unknown_source_raises(monkeypatch):
    monkeypatch.setattr(source, "check_mt5_status", lambda: _status(False))
    with pytest.raises(ValueError, match="tidak dikenal"):
        source.resolve_source({"connector": {"source": "magic"}})


def test_default_source_is_mt5_and_lookback_default():
    assert source.configured_source({}) == "mt5_api"
    assert source.configured_source(None) == "mt5_api"
    start, end = source.history_window({}, now="2026-10-01 00:00:00")
    assert start == pd.Timestamp("2025-10-01")
    assert end == pd.Timestamp("2026-10-02")
