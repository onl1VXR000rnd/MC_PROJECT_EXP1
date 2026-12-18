import copy, json
from gate_consumer import evaluate_gate

report = json.load(open("report_sample_v03.json", encoding="utf-8"))

def good():
    r = copy.deepcopy(report)
    r["ledger"]["data_sufficiency"]["tier"] = "NORMAL"
    r["validation"]["coverage_test"]["status"] = "PASS"
    return r

live = {"symbol": "XAUUSD", "lot": 0.6, "drawdown_pct": 0.08}
res = {}
res["S1"] = evaluate_gate(report, live)
res["S2"] = evaluate_gate(good(), live)
res["S3"] = evaluate_gate(good(), {**live, "drawdown_pct": 0.20})
res["S4"] = evaluate_gate(good(), {**live, "drawdown_pct": 0.24})
res["S5"] = evaluate_gate(good(), {**live, "lot": 1.2})
r6 = good(); r6["ledger"]["data_origin"] = "synthetic"
res["S6"] = evaluate_gate(r6, live)
r7 = good(); r7["scope"]["risk_scope"] = "signal_only_counterfactual"
res["S7"] = evaluate_gate(r7, live)
r8 = good(); r8["scope"]["account_mode"] = "demo"
res["S8"] = evaluate_gate(r8, live)
r9 = good(); r9["sizing"]["tail_reliability"] = "UNRELIABLE"
res["S9"] = evaluate_gate(r9, live)
res["S10"] = evaluate_gate(good(), {**live, "lot": 0.8, "drawdown_pct": 0.08})      # 0.7 < 0.8 <= k*_shrink 0.83 ; > k*_zero 0.62
res["S11"] = evaluate_gate(good(), {**live, "lot": 0.5, "drawdown_pct": 0.08})      # 0.5 <= k*_zero, tetapi jauh dari k dasar 0.7
for k, v in res.items():
    print(k, v["decision"], v["reasons"], v["flags"], v["evidence"].get("edge_dependence"))

assert res["S1"]["decision"] == "WAIT" and set(res["S1"]["reasons"]) == {"data_uncalibrated", "validation_coverage_test_not_run"}
assert res["S2"]["decision"] == "PASS" and not res["S2"]["reasons"] and not res["S2"]["flags"], res["S2"]
assert res["S3"]["decision"] == "PASS" and res["S3"]["flags"] == ["live_drawdown_above_p95"]
assert res["S4"]["decision"] == "WAIT" and res["S4"]["reasons"] == ["live_drawdown_above_p99"]
assert res["S5"]["decision"] == "WAIT" and res["S5"]["reasons"] == ["exposure_above_limit"]
assert res["S6"]["decision"] == "WAIT" and res["S6"]["reasons"] == ["data_origin_not_real"]
assert res["S7"]["decision"] == "WAIT" and res["S7"]["reasons"] == ["risk_scope_counterfactual"]
assert res["S8"]["decision"] == "PASS" and res["S8"]["flags"] == ["account_mode_demo"]
assert res["S9"]["decision"] == "WAIT" and res["S9"]["reasons"] == ["sizing_tail_unreliable"]
assert res["S10"]["decision"] == "PASS" and res["S10"]["evidence"]["edge_dependence"] == "PARTIAL"
assert res["S11"]["decision"] == "PASS" and res["S11"]["evidence"]["edge_dependence"] == "NONE" and "dd_comparison_not_like_for_like" in res["S11"]["flags"]
# lot -> k lewat reference_lot
r12 = good(); r12["results"]["exposure_analysis"]["reference_lot"] = 0.1
r12["results"]["metrics"]["at_exposure_k"] = 7.0
e = evaluate_gate(r12, {**live, "lot": 0.07})
assert abs(e["evidence"]["k_live"] - 0.7) < 1e-12
# counterfactual tidak pernah PASS, apa pun kondisi lainnya
for lot in (0.01, 0.3, 0.6):
    assert evaluate_gate(r7, {**live, "lot": lot})["decision"] == "WAIT"
print("gate v0.3 S1-S11 OK")


def test_golden_script():
    """Bentuk fungsi pytest (diizinkan PRD-00 §7.3 / AGENTS.md §3): seluruh
    pernyataan golden di atas berjalan saat impor modul; tidak ada nilai
    perbandingan yang diubah. Fungsi ini hanya membuat berkas terkoleksi pytest."""
