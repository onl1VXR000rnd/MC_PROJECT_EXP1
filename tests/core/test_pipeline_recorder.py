"""Tes floating.mode=recorder di pipeline Mode L (W2-S3 / W4)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from mclab.config import load_schema
from mclab.data.source import load_inputs
from mclab.pipeline import run_ledger_pipeline
from mclab.report.writer import validate_report_structure

DEALS = Path(__file__).resolve().parents[2] / "data" / "deals.csv"


def _snaps(gap_days=0):
    rng = np.random.default_rng(7)
    days = pd.bdate_range("2026-03-02", "2026-07-31")
    times = [d + pd.Timedelta(hours=h) for d in days for h in (0, 6, 12, 18)]
    if gap_days:
        cut = times[len(times) // 2]
        times = [t for t in times if not (cut <= t < cut + pd.Timedelta(days=gap_days))]
    n = len(times)
    equity = 10000.0 + np.cumsum(rng.normal(0.0, 12.0, n))
    eq = pd.DataFrame(
        {
            "time_server": pd.to_datetime(times),
            "balance": 10000.0,
            "equity": equity,
            "margin": 0.0,
            "free_margin": equity,
            "positions": 0,
        }
    )
    pos = pd.DataFrame(
        columns=[
            "time_server",
            "ticket",
            "symbol",
            "magic",
            "type",
            "volume",
            "price_open",
            "price_current",
            "profit",
            "swap",
        ]
    )
    return {"login": "123", "equity": eq, "positions": pos}


def _cfg():
    return {
        "symbol": "XAUUSD",
        "connector": {"source": "file_import"},
        "account": {"reference_capital": 10000.0},
        "sizing": {"mode": "FIX_LOT", "fix_lot": {"value": 0.5}},
        "question": {"x_pct": 10, "horizon": {"value": 60}},
        "simulation": {"bucket": "1D"},
        "floating": {"mode": "recorder"},
        "seed": 11,
    }


def _deals():
    loaded = load_inputs(
        {"symbol": "XAUUSD", "connector": {"source": "file_import"}},
        deals_path=str(DEALS),
        balance_now=10000.0,
    )
    return loaded["deals"]


def test_recorder_mode_included_in_report_and_deterministic():
    deals = _deals()
    schema = load_schema()
    snaps = _snaps()
    a = run_ledger_pipeline(deals, None, _cfg(), schema, n_paths=1500, recorder=snaps)
    b = run_ledger_pipeline(deals, None, _cfg(), schema, n_paths=1500, recorder=snaps)
    assert validate_report_structure(a)["ok"], validate_report_structure(a)["errors"]
    fp = a["ledger"]["floating_pnl"]
    assert fp["included"] is True and fp["label"] == "RECORDED"
    assert fp["source"] == "recorder_ea" and fp["gap_count"] == 0 and fp["gaps"] == []
    assert fp["n_snapshots"] == len(snaps["equity"]) and fp["n_days"] > 0
    assert fp["scaling"] == "divided_by_historical_median_lot"
    assert a["ledger"]["data_sufficiency"]["n_buckets"] == fp["n_days"]
    assert a["results"] == b["results"]


def test_recorder_mode_rejects_missing_or_empty_snapshots():
    deals = _deals()
    schema = load_schema()
    with pytest.raises(ValueError, match="Recorder EA"):
        run_ledger_pipeline(deals, None, _cfg(), schema, n_paths=500)
    empty = {"equity": _snaps()["equity"].iloc[0:0], "positions": _snaps()["positions"]}
    with pytest.raises(ValueError, match="kosong"):
        run_ledger_pipeline(deals, None, _cfg(), schema, n_paths=500, recorder=empty)


def test_recorder_mode_reports_gaps_loudly():
    deals = _deals()
    schema = load_schema()
    rep = run_ledger_pipeline(deals, None, _cfg(), schema, n_paths=1500, recorder=_snaps(gap_days=5))
    fp = rep["ledger"]["floating_pnl"]
    assert fp["gap_count"] >= 1 and fp["gaps"]
    assert "floating_recorder_gap_days_exceeded" in rep["warnings"]


def test_webui_job_forwards_recorder(monkeypatch, tmp_path):
    from mclab import pipeline as pipeline_mod
    from mclab.data import source as source_mod
    from mclab.webui.server import make_pipeline_job

    deals_csv = tmp_path / "deals.csv"
    deals_csv.write_text("time\n", encoding="utf-8")
    seen = {}
    sentinel = {"equity": pd.DataFrame(), "positions": pd.DataFrame()}

    def fake_load(cfg, deals_path=None, bars_path=None, balance_now=None, emit=None):
        return {"deals": pd.DataFrame(), "bars": None, "balance_now": 100.0, "notice": None, "recorder": sentinel}

    def fake_run(deals, bars, cfg, schema, **kw):
        seen.update(kw)
        return {"ok": True}

    monkeypatch.setattr(source_mod, "load_inputs", fake_load)
    monkeypatch.setattr(pipeline_mod, "run_ledger_pipeline", fake_run)
    job = make_pipeline_job({"deals": str(deals_csv), "bars": ""}, None, {})
    assert job({}, lambda *a, **k: None) == {"ok": True}
    assert seen["recorder"] is sentinel
