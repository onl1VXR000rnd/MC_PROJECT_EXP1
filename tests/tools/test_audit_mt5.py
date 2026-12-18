"""Tes W1-S2: audit E-15/E-22 dan CLI audit-mt5 tanpa MT5 nyata."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from mclab.cli import main
from mclab.tools.audit_mt5 import audit_e15, audit_e22

COLUMNS = [
    "time",
    "type",
    "entry",
    "magic",
    "position_id",
    "volume",
    "price",
    "commission",
    "swap",
    "profit",
    "fee",
    "symbol",
    "comment",
]


def _deal(
    time: str,
    *,
    type_: int,
    entry: int,
    magic: int,
    position_id: int,
    view: float = 0.5,
    price: float = 100.0,
    profit: float = 0.0,
    commission: float = 0.0,
    swap: float = 0.0,
    fee: float = 0.0,
    symbol: str = "XAUUSD",
    comment: str = "",
):
    return {
        "time": time,
        "type": type_,
        "entry": entry,
        "magic": magic,
        "position_id": position_id,
        "volume": view if type_ != 2 else 0.0,
        "price": price if type_ != 2 else 0.0,
        "commission": commission,
        "swap": swap,
        "profit": profit,
        "fee": fee,
        "symbol": "" if type_ == 2 else symbol,
        "comment": comment,
    }


def _good_deals():
    return pd.DataFrame(
        [
            _deal("2026-09-01 00:00:00", type_=2, entry=0, magic=0, position_id=0, profit=10000.0, comment="deposit"),
            _deal("2026-09-01 01:00:00", type_=0, entry=0, magic=1001, position_id=1, commission=-0.5, comment="in"),
            _deal("2026-09-01 02:00:00", type_=1, entry=1, magic=1001, position_id=1, profit=10.5, comment="out"),
            _deal("2026-09-01 03:00:00", type_=0, entry=0, magic=1002, position_id=2, commission=-0.25, comment="in"),
            _deal("2026-09-01 04:00:00", type_=1, entry=1, magic=1002, position_id=2, profit=-2.25, comment="out"),
        ]
    )


def test_audit_e15_pass_with_consistent_account():
    df = _good_deals()
    account = {"balance": 10007.5, "mode": "demo", "currency": "USD", "leverage": 500}
    out = audit_e15(df, account)
    assert out["status"] == "PASS", out["findings"]
    assert out["summary"]["n_positions_closed"] == 2
    assert out["summary"]["n_balance_ops"] == 1
    assert out["summary"]["account_reconciliation"]["status"] == "PASS"
    assert set(out["summary"]["magic_distribution"]) == {"1001", "1002"}
    assert out["summary"]["magic_distribution"]["1001"]["volume_total"] == pytest.approx(0.5)
    assert out["summary"]["total_commission"] == pytest.approx(-0.75)


def test_audit_e15_missing_magic_column_fails():
    df = _good_deals().drop(columns=["magic"])
    out = audit_e15(df, {"balance": 10007.5})
    assert out["status"] == "FAIL"
    codes = {f["code"] for f in out["findings"]}
    assert "missing_magic_column" in codes


def test_audit_e15_close_without_entry_detected():
    df = pd.DataFrame(
        [
            _deal("2026-09-01 00:00:00", type_=2, entry=0, magic=0, position_id=0, profit=10000.0, comment="deposit"),
            _deal("2026-09-01 02:00:00", type_=1, entry=1, magic=1001, position_id=99, profit=5.0, comment="out"),
        ]
    )
    out = audit_e15(df, {"balance": 10005.0, "mode": "demo"})
    assert out["status"] == "FAIL"
    codes = {f["code"] for f in out["findings"]}
    assert "history_incomplete_no_entry" in codes


def test_audit_e15_account_balance_mismatch_fails():
    df = _good_deals()
    out = audit_e15(df, {"balance": 9999.0, "mode": "demo"})
    assert out["status"] == "FAIL"
    codes = {f["code"] for f in out["findings"]}
    assert "account_balance_mismatch" in codes


def test_audit_e15_empty_is_insufficient():
    out = audit_e15(pd.DataFrame(columns=COLUMNS), {})
    assert out["status"] == "INSUFFICIENT_DATA"
    assert any(f["code"] == "no_deals" for f in out["findings"])


def test_audit_e22_insufficient_and_pass():
    empty = audit_e22(pd.DataFrame(columns=COLUMNS))
    assert empty["status"] == "INSUFFICIENT_DATA"
    out = audit_e22(_good_deals())
    assert out["status"] == "PASS"
    rows = {r["magic"]: r for r in out["summary"]["rows"]}
    assert set(rows) == {1001, 1002}
    assert rows[1001]["n_positions"] == 1 and rows[1001]["hit_rate"] == 1.0
    assert rows[1002]["hit_rate"] == 0.0
    assert any(f["code"] == "e22_direction_audit_deferred" for f in out["findings"])


def test_audit_mt5_cli_writes_json_and_evidence(tmp_path):
    deals_path = tmp_path / "deals.csv"
    account_path = tmp_path / "account.json"
    _good_deals().to_csv(deals_path, index=False)
    account_path.write_text(json.dumps({"balance": 10007.5, "mode": "demo"}), encoding="utf-8")
    out_dir = tmp_path / "verify"
    code = main(
        [
            "audit-mt5",
            "--deals",
            str(deals_path),
            "--account",
            str(account_path),
            "--out",
            str(out_dir),
            "--today",
            "2026-12-18",
            "--json",
        ]
    )
    assert code == 0
    result_path = out_dir / "audit-mt5-20261218.json"
    evidence_path = out_dir / "audit-mt5-20261218.evidence.json"
    assert result_path.is_file() and evidence_path.is_file()
    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert result["status"] == "PASS"
    assert result["e15"]["status"] == "PASS"
    assert result["e22"]["status"] == "PASS"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert evidence["kind"] == "verification"
    assert evidence["outcome"] == "PASS"


def test_audit_mt5_cli_missing_magic_fails_loudly(tmp_path):
    deals_path = tmp_path / "bad.csv"
    _good_deals().drop(columns=["magic"]).to_csv(deals_path, index=False)
    out_dir = tmp_path / "verify"
    code = main(
        [
            "audit-mt5",
            "--deals",
            str(deals_path),
            "--out",
            str(out_dir),
            "--today",
            "2026-12-18",
        ]
    )
    assert code == 1
    result = json.loads((out_dir / "audit-mt5-20261218.json").read_text(encoding="utf-8"))
    assert result["status"] == "FAIL"
    codes = {f["code"] for f in result["findings"]}
    assert "missing_magic_column" in codes


def test_audit_mt5_cli_without_mt5_reports_error(tmp_path, capsys, monkeypatch):
    from mclab.data.connectors.mt5_api import MT5Connector, MT5UnavailableError

    def _unavailable(self, *args, **kwargs):
        raise MT5UnavailableError("MetaTrader5 tidak tersedia (tes)")

    monkeypatch.setattr(MT5Connector, "deals", _unavailable)
    code = main(
        [
            "audit-mt5",
            "--out",
            str(tmp_path / "verify"),
            "--today",
            "2026-12-18",
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert "--deals" in err and "MT5" in err
