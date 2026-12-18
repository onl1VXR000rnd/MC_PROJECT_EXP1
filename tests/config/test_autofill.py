"""Tes init-config / autofill (W0-S4, VETO V-03)."""

import json
from pathlib import Path

import pytest

from mclab.cli import main
from mclab.config import load_schema, validate_config
from mclab.config.autofill import autofill_config
from mclab.data.source import load_inputs

ROOT = Path(__file__).resolve().parents[2]
DEALS = ROOT / "data" / "deals.csv"
BARS = ROOT / "data" / "bars.csv"


def _inputs():
    loaded = load_inputs(
        {"symbol": "XAUUSD", "connector": {"source": "file_import"}},
        deals_path=str(DEALS),
        bars_path=str(BARS),
    )
    return loaded["deals"], loaded["bars"]


def test_autofill_from_sample_data_is_valid_and_explained():
    deals, bars = _inputs()
    schema = load_schema()
    cfg, origins = autofill_config(schema, deals, bars, balance_now=10000.0)
    check = validate_config(cfg, schema)
    assert check["ok"], check["errors"]
    assert cfg["symbol"] == "XAUUSD"
    assert origins["symbol"]["origin"].startswith("deals:")
    assert cfg["strategy"]["magics"] == [1001]
    assert cfg["sizing"]["mode"] in ("FIX_LOT", "DYNAMIC_LOT")
    assert origins["sizing.mode"]["origin"].startswith("deals:")
    assert cfg["account"]["reference_capital"] == pytest.approx(10000.0)
    assert origins["account.reference_capital"]["origin"].startswith("akun:")


def test_autofill_uses_account_balance_and_offset():
    deals, bars = _inputs()
    schema = load_schema()
    cfg, origins = autofill_config(
        schema,
        deals,
        bars,
        account={"balance": 25000.0},
        server_offset_hours=2.0,
        source="mt5_api",
    )
    assert cfg["account"]["reference_capital"] == pytest.approx(25000.0)
    assert origins["account.reference_capital"]["origin"] == "akun: balance terminal"
    assert cfg["server_time"]["mode"] == "fixed"
    assert cfg["server_time"]["fixed_hours"] == pytest.approx(2.0)
    assert validate_config(cfg, schema)["ok"]


def test_cli_init_config_writes_valid_config(tmp_path):
    out = tmp_path / "config.json"
    rc = main(
        [
            "init-config",
            "--deals",
            str(DEALS),
            "--bars",
            str(BARS),
            "--source",
            "file_import",
            "--balance-now",
            "10000",
            "--out",
            str(out),
        ]
    )
    assert rc == 0
    cfg = json.loads(out.read_text(encoding="utf-8"))
    assert validate_config(cfg, load_schema())["ok"]
    origins = json.loads((tmp_path / "config.json.origins.json").read_text(encoding="utf-8"))
    assert "symbol" in origins
    assert main(["init-config", "--deals", str(DEALS), "--bars", str(BARS), "--out", str(out)]) == 1
    assert main(["init-config", "--deals", str(DEALS), "--bars", str(BARS), "--out", str(out), "--force"]) == 0
