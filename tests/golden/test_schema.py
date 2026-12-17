import copy, json
import os
from pathlib import Path

from mclab.config import validate_config
from mclab.core.hashing import config_hash


def test_schema():
    cwd = os.getcwd()
    os.chdir(Path(__file__).resolve().parent)
    try:
        schema = json.load(open("param_schema.json", encoding="utf-8"))
        keys = [p["key"] for p in schema["params"]]
        assert len(keys) == len(set(keys)), "kunci ganda di skema"

        def codes(r): return sorted(e["code"] for e in r["errors"])

        # 1. minimal valid
        r = validate_config({"symbol": "XAUUSD"}, schema)
        assert r["ok"], r["errors"]
        assert r["effective"]["question"]["horizon"] == {"value": 120, "unit": "days"}
        assert [w["key"] for w in r["warnings"]] == ["reference_capital_missing"]
        print("minimal OK; warning:", r["warnings"])

        # 2. simbol: wajib, satu saja
        assert codes(validate_config({}, schema)) == ["required"]
        assert codes(validate_config({"symbol": "XAUUSD,EURUSD"}, schema)) == ["pattern"]
        assert codes(validate_config({"symbol": "XAU USD"}, schema)) == ["pattern"]

        # 3. lot: min 0,01, TANPA maksimum
        for lot, ok in [(0.01, True), (0.5, True), (100, True), (100000.0, True), (0.009, False), (0, False), (-1, False)]:
            r = validate_config({"symbol": "XAUUSD", "sizing": {"mode": "FIX_LOT", "fix_lot": {"value": lot}}}, schema)
            assert r["ok"] is ok, (lot, r["errors"])
        r = validate_config({"symbol": "XAUUSD", "sizing": {"fix_lot": {"value": 100}}}, schema)
        assert any("lot besar" in w["msg"] for w in r["warnings"])
        assert validate_config({"symbol": "XAUUSD", "sizing": {"fix_lot": {"value": "abc"}}}, schema)["ok"] is False
        # lot manual diabaikan (tidak aktif) bila mode DYNAMIC_LOT
        r = validate_config({"symbol": "XAUUSD", "sizing": {"mode": "DYNAMIC_LOT", "fix_lot": {"value": 5}}}, schema)
        assert r["ok"] and r["ignored_inactive"] == ["sizing.fix_lot.value"] and r["effective"]["sizing"]["fix_lot"]["value"] is None
        print("aturan lot OK")

        # 4. horizon: 'trades' hanya di mode pembanding
        r = validate_config({"symbol": "XAUUSD", "question": {"horizon": {"unit": "trades"}}}, schema)
        assert codes(r) == ["horizon_trades_requires_per_trade"]
        r = validate_config({"symbol": "XAUUSD", "question": {"horizon": {"unit": "trades"}}, "simulation": {"generator": "per_trade_comparison"}}, schema)
        assert r["ok"]

        # 5. rentang & tipe
        assert codes(validate_config({"symbol": "X", "question": {"x_pct": 95}}, schema)) == ["above_max"]
        assert codes(validate_config({"symbol": "X", "question": {"alpha": 0.0001}}, schema)) == ["below_min"]
        assert codes(validate_config({"symbol": "X", "compute": {"workers": 8}}, schema)) == ["above_max"]
        assert codes(validate_config({"symbol": "X", "simulation": {"factor_grid": [0.5, 0, 2]}}, schema)) == ["not_above_exclusive_min"]
        assert codes(validate_config({"symbol": "X", "question": {"x_pct": True}}, schema)) == ["invalid_type_or_choice"]
        assert codes(validate_config({"symbol": "X", "timeframe": "M7"}, schema)) == ["invalid_type_or_choice"]
        assert codes(validate_config({"symbol": "X", "typo_param": 1}, schema)) == ["unknown_parameter"]

        # 6. edge policy
        r = validate_config({"symbol": "X", "edge": {"policy": "custom"}}, schema)
        assert codes(r) == ["custom_edge_requires_value"]
        assert validate_config({"symbol": "X", "edge": {"policy": "custom", "custom_mu": -0.4}}, schema)["ok"]
        r = validate_config({"symbol": "X", "edge": {"policy": "retain"}}, schema)
        assert r["ok"] and any("optimistis" in w["msg"] for w in r["warnings"])

        # 7. waktu server
        assert codes(validate_config({"symbol": "X", "server_time": {"mode": "fixed"}}, schema)) == ["server_time_fixed_requires_hours"]
        assert validate_config({"symbol": "X", "server_time": {"mode": "fixed", "fixed_hours": 3}}, schema)["ok"]
        assert codes(validate_config({"symbol": "X", "server_time": {"mode": "zone"}}, schema)) == ["server_time_zone_requires_name"]
        assert validate_config({"symbol": "X", "server_time": {"mode": "ny_close_plus7"}}, schema)["ok"]

        # 8. DYNAMIC LOT: peringatan, bukan error
        r = validate_config({"symbol": "X", "sizing": {"mode": "DYNAMIC_LOT"}}, schema)
        assert r["ok"] and "dynamic_counterfactual_not_passable" in [w["key"] for w in r["warnings"]]
        r = validate_config({"symbol": "X", "sizing": {"mode": "DYNAMIC_LOT", "dynamic_scope": "as_traded"}}, schema)
        assert r["ok"] and "dynamic_as_traded_tail_unreliable" in [w["key"] for w in r["warnings"]]
        assert "dynamic_counterfactual_not_passable" not in [w["key"] for w in r["warnings"]]

        # 9. floating butuh bucket 1D
        r = validate_config({"symbol": "X", "simulation": {"bucket": "4H"}}, schema)
        assert codes(r) == ["floating_needs_daily_bucket"]
        assert validate_config({"symbol": "X", "simulation": {"bucket": "4H"}, "floating": {"mode": "off"}}, schema)["ok"]

        # 10. changed_from_default + hash stabil
        cfg = {"symbol": "XAUUSD", "question": {"x_pct": 15}, "seed": 42}
        r = validate_config(cfg, schema)
        assert sorted(r["changed_from_default"]) == ["question.x_pct", "seed", "symbol"]
        assert config_hash(r["effective"]) == config_hash(copy.deepcopy(r["effective"]))
        # 11. Mode P mengaktifkan parameter volatilitas
        r = validate_config({"symbol": "X", "engine": {"mode": "price"}, "mode_p": {"drift": 0.1}}, schema)
        assert r["ok"] and any("drift" in w["msg"] for w in r["warnings"])
        r = validate_config({"symbol": "X", "vol_model": {"model": "gjr"}}, schema)      # mode ledger -> diabaikan
        assert r["ignored_inactive"] == ["vol_model.model"]
        print("ALL OK schema:", len(keys), "parameter")
    finally:
        os.chdir(cwd)
