import copy, json
from snip_addendum import evaluate_gate_v04, RULES_F

# 9. Gerbang v0.4
report = json.load(open("report_sample_v03.json", encoding="utf-8"))
def good():
    r = copy.deepcopy(report)
    r["ledger"]["data_sufficiency"]["tier"] = "NORMAL"
    r["validation"]["coverage_test"]["status"] = "PASS"
    r["scope"]["account_mode"] = "demo"
    r["forecast"] = {
        "status": "OK", "symbol": "XAUUSD", "as_of": "2026-12-07T08:00:00Z", "valid_until": "2026-12-08T08:00:00Z",
        "drift_source": "signal_conditional",
        "directional_skill": {"status": "DEMONSTRATED", "source": "MODEL"},
        "signal": {"p_up": 0.58, "p_ref": 0.50},
        "setups": {"LONG": {"ev_net_r_stress": 0.12}, "SHORT": {"ev_net_r_stress": -0.31}}}
    return r
live = {"symbol": "XAUUSD", "lot": 0.6, "drawdown_pct": 0.08, "now": "2026-12-07T10:00:00Z"}
G = {}
G["F1"] = evaluate_gate_v04(good(), live)
r = good(); r["forecast"]["signal"]["p_up"] = 0.42
r["forecast"]["setups"] = {"LONG": {"ev_net_r_stress": -0.3}, "SHORT": {"ev_net_r_stress": 0.1}}
G["F2"] = evaluate_gate_v04(r, live)
r = good(); r["forecast"]["directional_skill"]["status"] = "NOT_DEMONSTRATED"
G["F3"] = evaluate_gate_v04(r, live)
r = good(); r["forecast"]["directional_skill"]["status"] = "HISTORICALLY_SUPPORTED"
G["F4"] = evaluate_gate_v04(r, live)
G["F5"] = evaluate_gate_v04(good(), {**live, "lot": 1.2})
G["F6"] = evaluate_gate_v04(good(), {**live, "now": "2026-12-09T10:00:00Z"})
r = good(); r["forecast"]["drift_source"] = "scenario"
G["F7"] = evaluate_gate_v04(r, live)
r = good(); r["forecast"]["setups"]["LONG"]["ev_net_r_stress"] = -0.02
G["F8"] = evaluate_gate_v04(r, live)
r = good(); r["forecast"]["signal"]["p_up"] = 0.51
G["F9"] = evaluate_gate_v04(r, live)
r = good(); del r["forecast"]
G["F10"] = evaluate_gate_v04(r, live)
r = good(); r["scope"]["risk_scope"] = "signal_only_counterfactual"
G["F11"] = evaluate_gate_v04(r, live)
r = good(); r["forecast"]["directional_skill"]["status"] = "REVOKED"
G["F12"] = evaluate_gate_v04(r, live)
for k, v in G.items():
    print(k, v["decision"], v["risk_permission"], v["reasons"], v["flags"])
assert G["F1"]["decision"] == "LONG" and G["F1"]["flags"] == ["account_mode_demo"] and G["F1"]["evidence"]["lot_ceiling"] == 0.83
assert G["F2"]["decision"] == "SHORT"
assert G["F3"]["decision"] == "WAIT" and G["F3"]["risk_permission"] == "PASS" and G["F3"]["reasons"] == ["directional_skill_not_demonstrated"]
assert G["F4"]["decision"] == "WAIT" and "skill_historical_only" in G["F4"]["flags"]
assert G["F5"]["decision"] == "WAIT" and G["F5"]["risk_permission"] == "WAIT" and G["F5"]["reasons"] == ["exposure_above_limit"]
assert G["F6"]["decision"] == "WAIT" and "forecast_stale" in G["F6"]["reasons"]
assert G["F7"]["decision"] == "WAIT" and G["F7"]["reasons"] == ["drift_source_scenario"]
assert G["F8"]["decision"] == "WAIT" and G["F8"]["reasons"] == ["no_edge_after_costs"]
assert G["F9"]["decision"] == "WAIT" and G["F9"]["reasons"] == ["no_edge_after_costs"]
assert G["F10"]["decision"] == "WAIT" and G["F10"]["reasons"] == ["forecast_missing"]
assert G["F11"]["decision"] == "WAIT" and G["F11"]["risk_permission"] == "WAIT"
assert G["F12"]["decision"] == "WAIT" and G["F12"]["reasons"] == ["directional_skill_revoked"]
# invarian: lapisan arah tidak pernah melonggarkan lapisan risiko
for lot in (0.9, 1.5, 3.0):
    assert evaluate_gate_v04(good(), {**live, "lot": lot})["decision"] == "WAIT"
print("gate v0.4 F1-F12 + invarian OK")


def test_golden_script():
    """Bentuk fungsi pytest (diizinkan PRD-00 §7.3 / AGENTS.md §3): seluruh
    pernyataan golden di atas berjalan saat impor modul; tidak ada nilai
    perbandingan yang diubah. Fungsi ini hanya membuat berkas terkoleksi pytest."""
