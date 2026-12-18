"""Tes gerbang v0.3 (FR-M1-23, AC-23.1-23.3) dengan report minimum."""

import pytest

from mclab.gate.v03 import evaluate_gate


def make_report(**over):
    report = {
        "scope": {"symbol": "XAUUSD", "account_mode": "live", "risk_scope": "as_traded"},
        "sizing": {"tail_reliability": "RELIABLE"},
        "validity": {"status": "FRESH"},
        "ledger": {"data_origin": "real", "data_sufficiency": {"tier": "CALIBRATED"}},
        "validation": {"ledger_integrity": {"status": "PASS"}, "coverage_test": {"status": "PASS"}},
        "results": {
            "metrics": {
                "at_exposure_k": 0.5,
                "max_drawdown_pct": {"quantiles": {"p50": 1.0, "p90": 2.0, "p95": 3.0, "p99": 4.0}},
            },
            "exposure_analysis": {
                "reference_lot": 1.0,
                "exposure_limit": {
                    "headline_policy": "shrink",
                    "by_policy": {
                        "zero": {"alpha_0.05": {"k_star": 0.4, "lot_star": 0.4, "status": "OK"}},
                        "shrink_point": {"alpha_0.05": {"k_star": 0.5, "lot_star": 0.5, "status": "OK"}},
                        "shrink": {"alpha_0.05": {"k_star": 0.5, "lot_star": 0.5, "status": "OK"}},
                        "retain": {"alpha_0.05": {"k_star": 0.8, "lot_star": 0.8, "status": "OK"}},
                    },
                },
            },
        },
    }
    report.update(over)
    return report


LIVE = {"symbol": "XAUUSD", "lot": 0.5, "drawdown_pct": 2.5}


def test_pass_with_edge_dependence_flag():
    res = evaluate_gate(make_report(), LIVE)
    assert res["decision"] == "PASS", res["reasons"]
    assert res["flags"] == ["edge_dependent_exposure"]
    assert res["evidence"]["k_live"] == 0.5 and res["evidence"]["edge_dependence"] == "PARTIAL"


def test_wait_when_exposure_above_limit():
    res = evaluate_gate(make_report(), {**LIVE, "lot": 0.9})
    assert res["decision"] == "WAIT" and "exposure_above_limit" in res["reasons"]
    assert res["evidence"]["edge_dependence"] == "EXCEEDS_ALL"


def test_wait_reasons_block_counterfactual_tail_and_stale():
    rep = make_report()
    rep["scope"]["risk_scope"] = "signal_only_counterfactual"
    rep["sizing"]["tail_reliability"] = "UNRELIABLE"
    rep["validity"]["status"] = "STALE"
    res = evaluate_gate(rep, LIVE)
    for reason in ("risk_scope_counterfactual", "sizing_tail_unreliable", "validity_stale"):
        assert reason in res["reasons"]


def test_wait_on_uncalibrated_data_and_missing_validation():
    rep = make_report()
    rep["ledger"]["data_sufficiency"]["tier"] = "UNCALIBRATED"
    del rep["validation"]["coverage_test"]
    res = evaluate_gate(rep, LIVE)
    assert "data_uncalibrated" in res["reasons"]
    assert "validation_coverage_test_missing" in res["reasons"]


def test_demo_mode_is_flag_not_wait_and_p95_flag():
    rep = make_report()
    rep["scope"]["account_mode"] = "demo"
    res = evaluate_gate(rep, {**LIVE, "drawdown_pct": 3.5})
    assert res["decision"] == "PASS", res["reasons"]
    assert "account_mode_demo" in res["flags"] and "live_drawdown_above_p95" in res["flags"]


def test_symbol_mismatch_waits():
    res = evaluate_gate(make_report(), {**LIVE, "symbol": "EURUSD"})
    assert res["decision"] == "WAIT" and "symbol_mismatch" in res["reasons"]


def test_like_for_like_flag_when_lot_far_from_evaluation_k():
    res = evaluate_gate(make_report(), {**LIVE, "lot": 0.1})
    assert res["decision"] == "PASS"
    assert "dd_comparison_not_like_for_like" in res["flags"]


def test_missing_limit_waits():
    rep = make_report()
    rep["results"]["exposure_analysis"]["exposure_limit"]["by_policy"].pop("shrink")
    res = evaluate_gate(rep, LIVE)
    assert "exposure_limit_or_live_exposure_missing" in res["reasons"]


def test_rules_frozen_before_results():
    from mclab.gate.v03 import RULES

    assert RULES["registered_utc"] == "2026-12-03T00:00:00Z"


@pytest.mark.parametrize(
    "dep,k,expected",
    [
        ("zero", 0.4, "NONE"),
        ("partial", 0.5, "PARTIAL"),
        ("retain", 0.8, "RETAIN_ONLY"),
        ("exceeds", 0.9, "EXCEEDS_ALL"),
    ],
)
def test_edge_dependence_buckets(dep, k, expected):
    rep = make_report()
    res = evaluate_gate(rep, {**LIVE, "lot": k})
    assert res["evidence"]["edge_dependence"] == expected
