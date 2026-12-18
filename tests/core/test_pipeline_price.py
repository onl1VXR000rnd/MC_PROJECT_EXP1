"""Tes Mode P end-to-end (W3): harga sintetis, determinisme, laporan valid, gate v0.4."""

import copy
import json
from pathlib import Path

import pytest

from mclab.cli import main
from mclab.config import load_schema
from mclab.data.source import load_inputs
from mclab.pipeline_price import run_price_pipeline
from mclab.report.writer import validate_report_structure

ROOT = Path(__file__).resolve().parents[2]
DEALS = ROOT / "data" / "deals.csv"
BARS = ROOT / "data" / "bars.csv"


def _cfg(**over):
    cfg = {
        "symbol": "XAUUSD",
        "engine": {"mode": "price"},
        "account": {"reference_capital": 10000.0},
        "connector": {"source": "file_import"},
        "floating": {"mode": "off"},
    }
    for k, v in over.items():
        cur = cfg
        parts = k.split(".")
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = v
    return cfg


def _inputs():
    loaded = load_inputs(
        {"symbol": "XAUUSD", "connector": {"source": "file_import"}},
        deals_path=str(DEALS),
        bars_path=str(BARS),
        balance_now=10000.0,
    )
    return loaded["deals"], loaded["bars"]


def test_price_pipeline_shuffle_is_valid_and_deterministic():
    deals, bars = _inputs()
    a = run_price_pipeline(deals, bars, _cfg(), load_schema(), n_paths=400, generator="shuffle")
    b = run_price_pipeline(deals, bars, _cfg(), load_schema(), n_paths=400, generator="shuffle")
    assert validate_report_structure(a)["ok"], validate_report_structure(a)["errors"]
    assert a["assumptions"]["mode"] == "price_model"
    assert a["results"] == b["results"]
    assert a["volatility_model"]["kind"] == "shuffle"
    assert a["validation"]["ledger_integrity"]["status"] == "PASS"
    assert a["forecast"]["status"] == "NOT_AVAILABLE"
    assert "forecast" in a


def test_price_pipeline_iid_and_forecast_enabled():
    deals, bars = _inputs()
    cfg = _cfg()
    cfg["forecast"] = {"enabled": True, "horizons_days": [1], "primary_horizon_days": 1}
    rep = run_price_pipeline(deals, bars, cfg, load_schema(), n_paths=300, generator="iid")
    assert validate_report_structure(rep)["ok"], validate_report_structure(rep)["errors"]
    assert rep["forecast"]["status"] in ("OK", "DEGRADED", "NOT_AVAILABLE")
    if rep["forecast"]["status"] != "NOT_AVAILABLE":
        assert rep["forecast"]["signal"]["p_up"] is not None
        assert "bukan klaim" in rep["forecast"]["fan"]["note"]


def test_price_pipeline_rejects_bad_input():
    deals, bars = _inputs()
    with pytest.raises(ValueError, match="generator"):
        run_price_pipeline(deals, bars, _cfg(), load_schema(), n_paths=50, generator="nope")
    with pytest.raises(ValueError, match="bars"):
        run_price_pipeline(deals, None, _cfg(), load_schema(), n_paths=50)
    bad = copy.deepcopy(_cfg())
    bad["sizing"] = {"mode": "NOT_A_MODE"}
    with pytest.raises(ValueError):
        run_price_pipeline(deals, bars, bad, load_schema(), n_paths=50)


def test_cli_run_price_mode_and_gate(tmp_path):
    cfg_path = tmp_path / "cfg.json"
    cfg_path.write_text(json.dumps(_cfg()), encoding="utf-8")
    out = tmp_path / "report.json"
    rc = main(
        [
            "run",
            str(cfg_path),
            "--deals",
            str(DEALS),
            "--bars",
            str(BARS),
            "--out",
            str(out),
            "--paths",
            "200",
            "--generator",
            "shuffle",
        ]
    )
    assert rc == 0
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert validate_report_structure(rep)["ok"]
    assert (tmp_path / "journal.jsonl").is_file()
    live = tmp_path / "live.json"
    live.write_text(
        json.dumps({"symbol": "XAUUSD", "lot": 0.01, "drawdown_pct": 0.0, "now": "2026-12-18T00:00:00Z"}),
        encoding="utf-8",
    )
    assert main(["gate", str(out), "--live", str(live), "--rules", "v0.4"]) == 0


def test_price_pipeline_without_capital_derives_from_deals_and_is_deterministic():
    deals, bars = _inputs()
    cfg = {
        "symbol": "XAUUSD",
        "engine": {"mode": "price"},
        "connector": {"source": "file_import"},
        "floating": {"mode": "off"},
    }
    a = run_price_pipeline(deals, bars, cfg, load_schema(), n_paths=150, generator="shuffle")
    b = run_price_pipeline(deals, bars, cfg, load_schema(), n_paths=150, generator="shuffle")
    assert a["results"] == b["results"]
    assert a["ledger"]["balance_operations"]["reference_capital"]["source"] == "deals_net_deposits"


def test_forecast_block_exposes_drift_setups_and_horizons():
    deals, bars = _inputs()
    cfg = _cfg()
    cfg["forecast"] = {"enabled": True, "horizons_days": [1], "primary_horizon_days": 1}
    rep = run_price_pipeline(deals, bars, cfg, load_schema(), n_paths=300, generator="iid")
    fc = rep["forecast"]
    assert fc["status"] in ("OK", "DEGRADED")
    assert fc["drift_source"]
    assert fc["signal"]["p_up"] is not None and fc["signal"]["p_ref"] is not None
    assert set(fc["setups"]) == {"LONG", "SHORT"}
    for side, s in fc["setups"].items():
        assert s["ev_net_r_stress"] <= s["ev_net_r"] + 1e-12, side
        assert 0.0 <= s["p_tp"] <= 1.0 and 0.0 <= s["p_sl"] <= 1.0
    meta = fc["setup_assumption"]
    assert meta["sl_r"] > 0 and meta["tp_r"] > meta["sl_r"]
    assert any(h.get("p_up_last") is not None for h in fc["fan"]["horizons"])
