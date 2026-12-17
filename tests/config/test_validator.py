import json

from mclab.config import load_schema, validate_config


def test_schema_has_71_unique_params_and_10_rules():
    schema = load_schema()
    keys = [p["key"] for p in schema["params"]]
    assert schema["schema_version"] == "mc-params/0.4.0"
    assert len(keys) == 71 and len(set(keys)) == 71
    assert len(schema["rules"]) == 10


def test_minimal_config_ok_with_reference_capital_warning():
    schema = load_schema()
    r = validate_config({"symbol": "XAUUSD"}, schema)
    assert r["ok"], r["errors"]
    assert [w["key"] for w in r["warnings"]] == ["reference_capital_missing"]


def test_unknown_parameter_is_error():
    schema = load_schema()
    r = validate_config({"symbol": "XAUUSD", "bogus": {"x": 1}}, schema)
    assert not r["ok"]
    assert r["errors"][0]["code"] == "unknown_parameter"


def test_inactive_parameter_defaulted_and_reported_ignored():
    schema = load_schema()
    r = validate_config({"symbol": "XAUUSD", "vol_model": {"model": "gjr"}}, schema)
    assert r["ok"]
    assert r["ignored_inactive"] == ["vol_model.model"]


def test_warn_rule_and_errors_for_type_and_range():
    schema = load_schema()
    r = validate_config({"symbol": "XAUUSD", "engine": {"mode": "price"}, "mode_p": {"drift": 0.1}}, schema)
    assert r["ok"] and any("drift" in w["msg"] for w in r["warnings"])
    r = validate_config({"symbol": 5}, schema)
    assert not r["ok"] and any(e["code"] == "invalid_type_or_choice" for e in r["errors"])
    r = validate_config({"symbol": "XAUUSD", "question": {"horizon": {"value": 100000}}}, schema)
    assert not r["ok"] and any(e["code"] == "above_max" for e in r["errors"])


def test_effective_records_defaults_and_changes():
    schema = load_schema()
    r = validate_config({"symbol": "XAUUSD", "question": {"horizon": {"value": 90}}}, schema)
    assert r["effective"]["question"]["horizon"] == {"value": 90, "unit": "days"}
    assert "question.horizon.value" in r["changed_from_default"]


def test_golden_test_schema_loads_merged_schema():
    with open("tests/golden/param_schema_merged_v04.json", encoding="utf-8") as fh:
        schema = json.load(fh)
    r = validate_config({"symbol": "XAUUSD"}, schema)
    assert r["ok"]
