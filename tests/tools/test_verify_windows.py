"""Tes W1-S1: verify-windows jujur (PASS/FAIL/NOT_AVAILABLE) dengan MT5 palsu."""

from __future__ import annotations

from collections import namedtuple

import pandas as pd
import pytest

from mclab.cli import main
from mclab.data.connectors.mt5_api import MT5Connector
from mclab.tools.verify_windows import verify_windows

Deal = namedtuple(
    "Deal",
    "time type entry magic position_id volume price commission swap profit fee symbol comment",
)
Account = namedtuple("Account", "login trade_mode currency leverage balance")
Tick = namedtuple("Tick", "time")


def _raw_deals():
    return (
        Deal(1767225600, 2, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 10000.0, 0.0, "", "deposit"),
        Deal(1767225900, 0, 0, 1001, 1, 0.5, 100.0, -0.5, 0.0, 0.0, 0.0, "XAUUSD", "in"),
        Deal(1767226200, 1, 1, 1001, 1, 0.5, 110.0, 0.0, 0.0, 10.5, 0.0, "XAUUSD", "out"),
    )


class FakeMT5:
    def __init__(self, deals=None, balance=10010.0, tick_time=None):
        self.deals = _raw_deals() if deals is None else deals
        self.account = Account(123, 2, "USD", 500, balance)
        self.tick_time = tick_time
        self.shutdown_called = 0

    def initialize(self):
        return True

    def shutdown(self):
        self.shutdown_called += 1

    def last_error(self):
        return (0, "ok")

    def history_deals_get(self, date_from, date_to):
        return self.deals

    def account_info(self):
        return self.account

    def symbol_info_tick(self, symbol):
        if self.tick_time is None:
            return None
        return Tick(self.tick_time)


def _connector(**kwargs):
    return MT5Connector("XAUUSD", mt5_module=FakeMT5(**kwargs))


def test_verify_windows_with_fake_mt5_passes_all_spk(monkeypatch):
    import time

    tick_time = int(time.time()) + 7200
    conn = _connector(tick_time=tick_time)
    res = verify_windows(connector=conn, symbol="XAUUSD", today="2026-12-18")

    assert res["outcome"] == "PASS", res["findings"]
    assert res["status"] == "PASS"
    assert set(res["checks"]) == {"SPK-01", "SPK-02", "SPK-04", "SPK-06"}
    for check_id in ("SPK-01", "SPK-02", "SPK-04", "SPK-06"):
        assert res["checks"][check_id]["status"] == "PASS", res["checks"][check_id]
    assert res["audit_e15"]["status"] == "PASS"
    assert res["checks"]["SPK-04"]["offset_hours"] == pytest.approx(2.0, abs=0.5)
    assert res["checks"]["SPK-02"]["deterministic"] is True


def test_verify_windows_non_windows_is_honestly_not_available():
    res = verify_windows(today="2026-12-18", platform_name="linux")
    assert res["outcome"] == "NOT_DEMONSTRATED"
    for check_id in ("SPK-01", "SPK-02", "SPK-04", "SPK-06"):
        assert res["checks"][check_id]["status"] == "NOT_AVAILABLE"
    assert res["audit_e15"]["status"] == "INSUFFICIENT_DATA"


def test_verify_windows_detects_missing_magic_column_as_fail():
    deals = pd.DataFrame(
        [
            {
                "time": "2026-01-01 00:00:00",
                "type": 2,
                "entry": 0,
                "position_id": 0,
                "volume": 0.0,
                "price": 0.0,
                "commission": 0.0,
                "swap": 0.0,
                "profit": 10000.0,
                "fee": 0.0,
                "symbol": "",
                "comment": "deposit",
            }
        ]
    )
    conn = _connector(tick_time=None)
    res = verify_windows(connector=conn, deals=deals, symbol="XAUUSD", today="2026-12-18")
    assert res["checks"]["SPK-01"]["status"] == "FAIL"
    assert res["outcome"] == "FAIL"
    codes = {f["code"] for f in res["checks"]["SPK-01"]["findings"]}
    assert "missing_magic_column" in codes


def test_verify_windows_market_closed_tick_is_not_available_not_pass():
    conn = _connector(tick_time=None)
    res = verify_windows(connector=conn, symbol="XAUUSD", today="2026-12-18")
    assert res["checks"]["SPK-04"]["status"] == "NOT_AVAILABLE"
    assert res["outcome"] == "NOT_DEMONSTRATED"


def test_verify_windows_cli_writes_json_and_evidence(tmp_path, capsys):
    out = tmp_path / "verify"
    code = main(
        [
            "verify-windows",
            "--platform",
            "linux",
            "--out",
            str(out),
            "--today",
            "2026-12-18",
            "--json",
        ]
    )
    assert code == 1
    result_path = out / "windows-20261218.json"
    evidence_path = out / "windows-20261218.evidence.json"
    assert result_path.is_file()
    assert evidence_path.is_file()
    import json

    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert result["outcome"] == "NOT_DEMONSTRATED"
    assert result["checks"]["SPK-01"]["status"] == "NOT_AVAILABLE"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert evidence["kind"] == "verification"
    assert evidence["outcome"] == "NOT_DEMONSTRATED"
    assert evidence["findings"]
    printed = json.loads(capsys.readouterr().out)
    assert printed["command"] == "verify-windows"
    assert printed["outcome"] == "NOT_DEMONSTRATED"


def test_verify_windows_cli_help_has_examples(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["verify-windows", "--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "Examples:" in out
    assert "--json" in out
