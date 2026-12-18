"""Tes W2-S4: reconcile estimasi floating vs recorder/realisasi."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from mclab.cli import main
from mclab.tools.reconcile import reconcile

THR = {"reconcile_abs_tol_pct": 0.05, "max_gap_days": 3}


def _est():
    times = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"])
    return pd.DataFrame(
        {
            "time": times,
            "equity_close": [100.0, 96.0, 99.0, 91.0],
            "equity_worst": [100.0, 95.0, 98.0, 90.0],
        }
    )


def _act():
    times = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"])
    return pd.DataFrame({"time_server": times, "equity": [100.0, 96.5, 99.0, 91.5]})


def test_reconcile_pass_within_tolerance():
    out = reconcile(_est(), _act(), THR)
    assert out["status"] == "PASS", out["findings"]
    assert out["overlap_samples"] == 4
    assert out["metrics"]["alignment"] == "timestamp"
    # est dd close = (100-91)/100 = 0.09; actual = (100-91.5)/100 = 0.085
    assert out["metrics"]["actual_max_dd_pct"] == pytest.approx(0.085)
    assert out["metrics"]["bias_dd_pct"] == pytest.approx(0.005)
    assert out["max_bias_dd_pct"] == pytest.approx(0.015)


def test_reconcile_fail_when_bias_exceeds_tolerance():
    est = pd.DataFrame(
        {
            "time": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "equity_close": [100.0, 80.0],
        }
    )
    act = pd.DataFrame(
        {
            "time": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "equity": [100.0, 98.0],
        }
    )
    out = reconcile(est, act, THR)
    assert out["status"] == "FAIL"
    assert any(f["code"] == "bias_exceeds_tolerance" for f in out["findings"])
    assert out["bias_dd_pct"] == pytest.approx(0.18)


def test_reconcile_reports_gaps_without_filling():
    times = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-08", "2026-01-09"])
    act = pd.DataFrame({"time_server": times, "equity": [100.0, 95.0, 99.0, 92.0]})
    est = pd.DataFrame({"time": times, "equity_close": [100.0, 95.0, 99.0, 92.0]})
    out = reconcile(est, act, THR)
    assert out["status"] == "FAIL"
    assert any(f["code"] == "gap_exceeds_max_gap_days" for f in out["findings"])
    assert len(out["gaps"]) == 1
    assert out["gaps"][0]["gap_days"] == pytest.approx(6.0)
    assert out["metrics"]["max_gap_days_observed"] == pytest.approx(6.0)
    assert out["overlap_samples"] == 4


def test_reconcile_missing_actual_marks_menunggu_bukti():
    out = reconcile(_est(), None, THR)
    assert out["status"] == "INSUFFICIENT_DATA"
    assert out["marker"] == "MENUNGGU BUKTI"
    assert any("MENUNGGU BUKTI" in f["message"] for f in out["findings"])


def test_reconcile_no_overlap_is_insufficient():
    est = pd.DataFrame(
        {
            "time": pd.to_datetime(["2025-01-01", "2025-01-02"]),
            "equity_close": [100.0, 90.0],
        }
    )
    out = reconcile(est, _act(), THR)
    assert out["status"] == "INSUFFICIENT_DATA"
    assert any(f["code"] == "no_overlap" for f in out["findings"])


def test_reconcile_report_scalar_and_nested_thresholds():
    report = {
        "ledger": {
            "floating_pnl": {
                "included": True,
                "estimated_max_floating_drawdown_pct_historical": 0.10,
            }
        }
    }
    act = pd.DataFrame(
        {
            "time": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "equity": [100.0, 90.0],
        }
    )
    out = reconcile(report, act, {"values": {"floating": THR}})
    assert out["status"] == "PASS"
    assert out["metrics"]["estimated_max_dd_pct"] == pytest.approx(0.10)
    assert out["metrics"]["actual_max_dd_pct"] == pytest.approx(0.10)
    assert out["metrics"]["alignment"] == "scalar_vs_series"


def test_reconcile_invalid_thresholds_raise():
    with pytest.raises(ValueError, match="max_gap_days"):
        reconcile(_est(), _act(), {"reconcile_abs_tol_pct": 0.05})


def test_reconcile_cli_writes_json_and_evidence(tmp_path):
    report_path = tmp_path / "report.json"
    report_path.write_text(
        json.dumps(
            {
                "ledger": {
                    "floating_pnl": {
                        "included": True,
                        "estimated_max_floating_drawdown_pct_historical": 0.10,
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    actual_path = tmp_path / "actual.csv"
    pd.DataFrame(
        {
            "time": ["2026-01-01", "2026-01-02", "2026-01-03"],
            "equity": [100.0, 92.0, 97.0],
        }
    ).to_csv(actual_path, index=False)
    out_dir = tmp_path / "verify"
    code = main(
        [
            "reconcile",
            "--report",
            str(report_path),
            "--actual",
            str(actual_path),
            "--out",
            str(out_dir),
            "--today",
            "2026-12-18",
            "--json",
        ]
    )
    assert code == 0
    result_path = out_dir / "floating-20261218.json"
    evidence_path = out_dir / "floating-20261218.evidence.json"
    assert result_path.is_file() and evidence_path.is_file()
    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert result["status"] == "PASS"
    assert result["thresholds"]["reconcile_abs_tol_pct"] == 0.05
    assert result["thresholds"]["max_gap_days"] == 3
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert evidence["kind"] == "verification"
    assert evidence["outcome"] == "PASS"


def test_reconcile_cli_without_actual_returns_insufficient(tmp_path):
    estimated_path = tmp_path / "estimated.json"
    estimated_path.write_text(
        json.dumps(
            {"ledger": {"floating_pnl": {"included": True, "estimated_max_floating_drawdown_pct_historical": 0.1}}}
        ),
        encoding="utf-8",
    )
    out_dir = tmp_path / "verify"
    code = main(
        [
            "reconcile-floating",
            "--estimated",
            str(estimated_path),
            "--out",
            str(out_dir),
            "--today",
            "2026-12-18",
        ]
    )
    assert code == 0
    result = json.loads((out_dir / "floating-20261218.json").read_text(encoding="utf-8"))
    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["marker"] == "MENUNGGU BUKTI"
