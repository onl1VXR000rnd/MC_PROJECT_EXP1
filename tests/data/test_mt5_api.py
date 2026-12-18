"""Tes konektor mt5_api (read-only, M3) dengan modul MetaTrader5 palsu."""

from collections import namedtuple

import pandas as pd
import pytest

from mclab.data.connectors.mt5_api import (
    READ_ONLY_CALLS,
    MT5Connector,
    MT5DataError,
    MT5UnavailableError,
    _call,
    check_mt5_status,
)
from mclab.data.contracts import BARS_COLUMNS, DEALS_COLUMNS
from mclab.data.servertime import detect_server_offset_hours

Deal = namedtuple(
    "Deal",
    "ticket order time type entry magic position_id reason volume price commission swap profit fee symbol comment",
)
Rate = namedtuple("Rate", "time open high low close tick_volume spread real_volume")
Tick = namedtuple("Tick", "time bid ask last volume time_msc flags volume_real")
Account = namedtuple("Account", "login trade_mode leverage balance currency")
SymInfo = namedtuple("SymInfo", "trade_contract_size volume_min volume_step volume_max margin_initial digits")


class FakeMT5:
    TIMEFRAME_M15 = 15
    TIMEFRAME_H1 = 60

    def __init__(self, deals=(), rates=(), account=None, symbol=None, tick=None, init_ok=True, last_err=(0, "ok")):
        self.calls = []
        self._deals = deals
        self._rates = rates
        self._account = account
        self._symbol = symbol
        self._tick = tick
        self._init_ok = init_ok
        self._last_err = last_err
        self.shutdown_called = 0

    def initialize(self, *args):
        self.calls.append(("initialize", args))
        return self._init_ok

    def shutdown(self):
        self.calls.append(("shutdown",))
        self.shutdown_called += 1

    def last_error(self):
        return self._last_err

    def history_deals_get(self, date_from, date_to):
        self.calls.append(("history_deals_get", (date_from, date_to)))
        return self._deals

    def copy_rates_range(self, symbol, tf, date_from, date_to):
        self.calls.append(("copy_rates_range", (symbol, tf, date_from, date_to)))
        return self._rates

    def account_info(self):
        self.calls.append(("account_info",))
        return self._account

    def symbol_info(self, symbol):
        self.calls.append(("symbol_info", symbol))
        return self._symbol

    def symbol_info_tick(self, symbol):
        self.calls.append(("symbol_info_tick", symbol))
        return self._tick


def _deal(ticket, t, typ, entry, symbol, profit=0.0, magic=1001, pos=1):
    return Deal(ticket, ticket, t, typ, entry, magic, pos, 0, 0.1, 2650.0, -0.7, 0.0, profit, 0.0, symbol, "c")


def test_read_only_whitelist_blocks_trading_calls():
    fake = FakeMT5()
    with pytest.raises(PermissionError):
        _call(fake, "order_send")
    assert "order_send" not in READ_ONLY_CALLS
    assert "history_deals_get" in READ_ONLY_CALLS


def test_deals_maps_columns_filters_symbol_and_keeps_balance():
    raw = (
        _deal(3, 1700000300, 0, 0, "XAUUSD", profit=0.0),
        _deal(1, 1700000100, 0, 0, "XAUUSD"),
        _deal(2, 1700000200, 1, 1, "XAUUSD", profit=12.5),
        _deal(4, 1700000400, 0, 0, "EURUSD"),
        _deal(5, 1700000500, 2, 0, "", profit=10000.0, magic=0, pos=0),
    )
    fake = FakeMT5(deals=raw)
    conn = MT5Connector("XAUUSD", mt5_module=fake)
    df = conn.deals("XAUUSD")
    assert list(df.columns) == list(DEALS_COLUMNS)
    assert len(df) == 4
    assert list(df["ticket"]) if "ticket" in df else True
    assert set(df["symbol"]) == {"XAUUSD", ""}
    assert pd.api.types.is_datetime64_any_dtype(df["time"])
    assert list(df["time"]) == sorted(df["time"])
    assert fake.shutdown_called == 1
    assert any(c[0] == "history_deals_get" for c in fake.calls)


def test_deals_window_filter_and_empty_result():
    raw = (_deal(1, 1700000100, 0, 0, "XAUUSD"),)
    conn = MT5Connector("XAUUSD", mt5_module=FakeMT5(deals=raw))
    df = conn.deals("XAUUSD", start="2030-01-01", end="2030-02-01")
    assert df.empty and list(df.columns) == list(DEALS_COLUMNS)

    empty = MT5Connector("XAUUSD", mt5_module=FakeMT5(deals=())).deals("XAUUSD")
    assert empty.empty and list(empty.columns) == list(DEALS_COLUMNS)


def test_deals_failure_raises_loud():
    conn = MT5Connector("XAUUSD", mt5_module=FakeMT5(deals=None, last_err=(-1, "no history")))
    with pytest.raises(MT5DataError, match="no history"):
        conn.deals("XAUUSD")


def test_initialize_failure_reports_terminal_error():
    fake = FakeMT5(init_ok=False, last_err=(-10005, "IPC timeout"))
    conn = MT5Connector("XAUUSD", mt5_module=fake)
    with pytest.raises(MT5UnavailableError, match="IPC timeout"):
        conn.deals("XAUUSD")
    assert fake.shutdown_called == 0


def test_bars_maps_timeframe_and_columns():
    rates = (
        Rate(1700000100, 2650.0, 2652.0, 2649.0, 2651.0, 10, 5, 0),
        Rate(1700001000, 2651.0, 2653.0, 2650.0, 2652.0, 12, 5, 0),
    )
    fake = FakeMT5(rates=rates)
    conn = MT5Connector("XAUUSD", mt5_module=fake)
    df = conn.bars("XAUUSD", "M15")
    assert list(df.columns) == list(BARS_COLUMNS)
    assert len(df) == 2
    call = next(c for c in fake.calls if c[0] == "copy_rates_range")
    assert call[1][1] == 15


def test_bars_unknown_timeframe_and_empty():
    conn = MT5Connector("XAUUSD", mt5_module=FakeMT5(rates=()))
    with pytest.raises(ValueError, match="timeframe"):
        conn.bars("XAUUSD", "M7")
    empty = conn.bars("XAUUSD", "H1")
    assert empty.empty and list(empty.columns) == list(BARS_COLUMNS)


def test_account_info_maps_trade_mode():
    fake = FakeMT5(account=Account(123, 2, 500, 10500.25, "USD"))
    conn = MT5Connector(mt5_module=fake)
    info = conn.account_info()
    assert info == {"mode": "real", "currency": "USD", "leverage": 500, "balance": 10500.25}
    demo = MT5Connector(mt5_module=FakeMT5(account=Account(1, 0, 100, 5000.0, "USD"))).account_info()
    assert demo["mode"] == "demo"


def test_symbol_spec_and_missing_symbol():
    si = SymInfo(100.0, 0.01, 0.01, 100.0, 0.0, 2)
    conn = MT5Connector("XAUUSD", mt5_module=FakeMT5(symbol=si))
    spec = conn.symbol_spec("XAUUSD")
    assert spec["contract_size"] == 100.0
    assert spec["volume_min"] == 0.01 and spec["volume_step"] == 0.01 and spec["volume_max"] == 100.0
    assert spec["digits"] == 2
    with pytest.raises(MT5DataError, match="simbol"):
        MT5Connector("X", mt5_module=FakeMT5(symbol=None)).symbol_spec("X")


def test_server_clock_and_offset_detection():
    import time

    tick_epoch = int(time.time()) + 2 * 3600
    tick = Tick(tick_epoch, 2650.0, 2650.5, 0, 0, 0, 0, 0)
    conn = MT5Connector("XAUUSD", mt5_module=FakeMT5(tick=tick))
    clock = conn.server_clock()
    assert clock["server_tick_epoch"] == float(tick_epoch)
    offset = detect_server_offset_hours(clock["server_tick_epoch"], clock["utc_epoch"])
    assert abs(offset - 2.0) < 0.01
    with pytest.raises(MT5DataError, match="tick"):
        MT5Connector("XAUUSD", mt5_module=FakeMT5(tick=None)).server_clock()


def test_unavailable_platform_or_package_has_clear_message(monkeypatch):
    monkeypatch.setattr("mclab.data.connectors.mt5_api.sys.platform", "linux")
    conn = MT5Connector("XAUUSD")
    with pytest.raises(MT5UnavailableError, match="Windows"):
        conn.deals("XAUUSD")
    status = check_mt5_status()
    assert status["available"] is False
    assert status.get("detail")
