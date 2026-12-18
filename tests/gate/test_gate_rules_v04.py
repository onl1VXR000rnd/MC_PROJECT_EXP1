"""Tes gerbang v0.4 LONG/SHORT/WAIT (FR-M1-24, invarian I-1..I-6)."""

from mclab.gate.v04 import RULES_F, evaluate_gate_v04


def make_report():
    """Report minimum PASS untuk lapis risiko v0.3 (sama dengan test_gate_rules_v03)."""
    return {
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


LIVE = {"symbol": "XAUUSD", "lot": 0.5, "drawdown_pct": 2.5}


def with_forecast(report, **over):
    fc = {
        "symbol": "XAUUSD",
        "as_of": "2026-12-07T10:00:00Z",
        "drift_source": "model",
        "directional_skill": {"status": "DEMONSTRATED", "source": "MODEL"},
        "signal": {"p_up": 0.60, "p_ref": 0.50},
        "setups": {
            "LONG": {"ev_net_r_stress": 0.12},
            "SHORT": {"ev_net_r_stress": -0.20},
        },
    }
    fc.update(over)
    if "p_up" in over:  # update() tidak menembus dict signal bawaan
        fc["signal"]["p_up"] = over["p_up"]
        fc.pop("p_up")
    report = {**report, "forecast": fc}
    return report


def test_risk_wait_short_circuits_direction():
    rep = with_forecast(make_report())
    res = evaluate_gate_v04(rep, {**LIVE, "lot": 0.9, "now": "2026-12-07T11:00:00Z"})
    assert res["decision"] == "WAIT" and res["risk_permission"] == "WAIT"
    assert res["reasons"] == ["exposure_above_limit"]


def test_forecast_missing_waits():
    res = evaluate_gate_v04(make_report(), {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert res["decision"] == "WAIT" and "forecast_missing" in res["reasons"]


def test_long_when_skill_demonstrated_and_edge_positive():
    rep = with_forecast(make_report())
    res = evaluate_gate_v04(rep, {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert res["decision"] == "LONG" and res["direction"] == "LONG"
    assert res["risk_permission"] == "PASS"
    assert res["evidence"]["directional_skill"]["status"] == "DEMONSTRATED"


def test_short_when_short_edge_is_only_one():
    rep = with_forecast(make_report(), p_up=0.40, setups={"SHORT": {"ev_net_r_stress": 0.05}})
    res = evaluate_gate_v04(rep, {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert res["decision"] == "SHORT"


def test_historically_supported_only_flags():
    rep = with_forecast(make_report())
    rep["forecast"]["directional_skill"]["status"] = "HISTORICALLY_SUPPORTED"
    res = evaluate_gate_v04(rep, {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert res["decision"] == "WAIT"
    assert "directional_skill_historically_supported" in res["reasons"]
    assert "skill_historical_only" in res["flags"]


def test_scenario_drift_blocked():
    rep = with_forecast(make_report(), drift_source="scenario")
    res = evaluate_gate_v04(rep, {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert "drift_source_scenario" in res["reasons"]


def test_stale_forecast_blocked():
    rep = with_forecast(make_report(), as_of="2026-12-01T10:00:00Z")
    res = evaluate_gate_v04(rep, {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert "forecast_stale" in res["reasons"]


def test_no_edge_after_costs_waits():
    rep = with_forecast(make_report(), setups={"LONG": {"ev_net_r_stress": -0.01}, "SHORT": {"ev_net_r_stress": -0.5}})
    res = evaluate_gate_v04(rep, {**LIVE, "now": "2026-12-07T11:00:00Z"})
    assert res["decision"] == "WAIT" and "no_edge_after_costs" in res["reasons"]


def test_rules_frozen_before_results():
    assert RULES_F["registered_utc"] == "2026-12-07T00:00:00Z"
    assert RULES_F["allowed_skill_status"] == ["DEMONSTRATED"]
