import json, subprocess, sys, os
import numpy as np, pandas as pd
from pipeline import run_ledger_pipeline, load_deals_csv, load_bars_csv
from gate_consumer import evaluate_gate

def make_data(kind, seed=3, n_pos=420):
    r = np.random.default_rng(seed)
    days = pd.bdate_range("2026-03-02", "2026-10-30")
    T = pd.DatetimeIndex([d + pd.Timedelta(minutes=15 * i) for d in days for i in range(96)])
    cl = 2000 + np.cumsum(r.normal(0.05, 1.2, len(T)))
    bars = pd.DataFrame({"time": T, "close": cl, "high": cl + r.uniform(0, 1.5, len(T)), "low": cl - r.uniform(0, 1.5, len(T))})
    rows, pid, streak = [], 5000, 0
    o_idx = np.sort(r.choice(len(T) - 60, n_pos, replace=False))
    last_close = -1
    for o in o_idx:
        if o <= last_close:
            continue
        pid += 1
        c = o + int(r.integers(1, 40)); last_close = c
        side = int(r.integers(0, 2))
        lot = 0.1 if kind == "fix" else round(min(0.1 * 2 ** min(streak, 4), 1.6), 2)
        sign = 1 if side == 0 else -1
        px_o, px_c = cl[o], cl[c]
        pnl = sign * (px_c - px_o) * lot * 100
        streak = streak + 1 if pnl < 0 else 0
        rows.append(dict(time=T[o], type=side, entry=0, magic=1001, position_id=pid, volume=lot, price=px_o, commission=-0.7 * lot / 0.1, swap=0.0, profit=0.0, fee=0.0, symbol="XAUUSD", comment="e"))
        rows.append(dict(time=T[c], type=1 - side, entry=1, magic=1001, position_id=pid, volume=lot, price=px_c, commission=-0.7 * lot / 0.1, swap=-0.1, profit=pnl, fee=0.0, symbol="XAUUSD", comment="x"))
    # operasi balance (tidak boleh masuk P&L)
    rows += [dict(time=T[0], type=2, entry=0, magic=0, position_id=0, volume=0.0, price=0.0, commission=0.0, swap=0.0, profit=10000.0, fee=0.0, symbol="", comment="deposit")]
    for m in range(4, 10):
        rows.append(dict(time=pd.Timestamp(f"2026-{m:02d}-15 10:00"), type=2, entry=0, magic=0, position_id=0, volume=0.0, price=0.0, commission=0.0, swap=0.0, profit=-300.0, fee=0.0, symbol="", comment="wd"))
    return pd.DataFrame(rows), bars

schema = json.load(open("param_schema.json", encoding="utf-8"))
deals, bars = make_data("fix")
base = {"symbol": "XAUUSD", "account": {"reference_capital": 10000.0}, "sizing": {"mode": "FIX_LOT", "fix_lot": {"value": 0.5}},
        "question": {"x_pct": 10, "horizon": {"value": 60}}, "seed": 11}

# 1. FIX LOT + estimasi floating
rep = run_ledger_pipeline(deals, bars, base, schema, n_paths=8000)
json.dumps(rep, allow_nan=False)
ea = rep["results"]["exposure_analysis"]; bp = ea["exposure_limit"]["by_policy"]
print("FIX:", {p: round(bp[p]["alpha_0.05"]["k_star"], 3) for p in bp}, "| lot*:", bp["shrink"]["alpha_0.05"]["lot_star"], "| floating:", rep["ledger"]["floating_pnl"])
assert rep["scope"]["risk_scope"] == "as_traded" and rep["sizing"]["tail_reliability"] == "RELIABLE"
assert rep["sizing"]["evaluation_lot"] == 0.5 and rep["sizing"]["reference_lot"] == 1.0 and rep["sizing"]["unit"] == "lot"
assert rep["results"]["metrics"]["at_exposure_k"] == 0.5
assert ea["edge_dependence"]["point_variants_ordered"] is True
assert rep["validation"]["ledger_integrity"]["status"] == "PASS"
assert rep["ledger"]["balance_operations"]["total_withdrawals"] == 1800.0 and rep["ledger"]["balance_operations"]["n_deposits"] == 1
assert rep["ledger"]["floating_pnl"]["included"] is True
ps = [ea["p_dd_gt_x"][k]["p"] for k in sorted(ea["p_dd_gt_x"], key=float)]
assert all(a <= b + 1e-12 for a, b in zip(ps, ps[1:])), ps
sd = list(rep["sizing"]["per_strategy"].values())[0]
assert sd["detected_mode"] == "FIX_LOT" and sd["mismatch_warnings"] == []
# total P&L bucket tidak terpengaruh deposit/withdrawal
pos_total = rep["ledger"]["assembly_counts"]["positions_closed"]
# 2. tanpa floating
cfg2 = {**base, "floating": {"mode": "off"}}
rep2 = run_ledger_pipeline(deals, None, cfg2, schema, n_paths=8000)
k_float = bp["retain"]["alpha_0.05"]["k_star"]; k_plain = rep2["results"]["exposure_analysis"]["exposure_limit"]["by_policy"]["retain"]["alpha_0.05"]["k_star"]
print("k*_retain dengan floating =", round(k_float, 3), "| tanpa =", round(k_plain, 3))
assert k_float <= k_plain * (1 + 1e-6), "memasukkan dip intrablok tidak boleh melonggarkan k*"
# 3. gerbang membaca report buatan pipeline (field minimum cukup)
rep["ledger"]["data_sufficiency"]["tier"] = "NORMAL"; rep["validation"]["coverage_test"]["status"] = "PASS"
g = evaluate_gate(rep, {"symbol": "XAUUSD", "lot": 0.5, "drawdown_pct": 0.01})
print("gate pada report pipeline:", g["decision"], g["reasons"], g["flags"])
assert g["decision"] in ("PASS", "WAIT")
# 4. DYNAMIC (martingale) -- counterfactual vs as_traded
deals_m, bars_m = make_data("mart", seed=4, n_pos=450)
cf = {**base, "sizing": {"mode": "DYNAMIC_LOT"}, "floating": {"mode": "off"}}
rc = run_ledger_pipeline(deals_m, None, cf, schema, n_paths=6000)
assert rc["scope"]["risk_scope"] == "signal_only_counterfactual" and rc["sizing"]["unit"] == "lot"
assert rc["results"]["exposure_analysis"]["headline_policy"] == "zero" and rc["results"]["exposure_analysis"]["exposure_limit"]["headline_policy_reason"] == "sizing_state_dependent_auto_switch_to_zero"
rc["ledger"]["data_sufficiency"]["tier"] = "NORMAL"; rc["validation"]["coverage_test"]["status"] = "PASS"
gc = evaluate_gate(rc, {"symbol": "XAUUSD", "lot": 0.01, "drawdown_pct": 0.0})
assert gc["decision"] == "WAIT" and "risk_scope_counterfactual" in gc["reasons"]
sdm = list(rc["sizing"]["per_strategy"].values())[0]
assert sdm["state_dependent"] is True and sdm["direction"] == "up_after_loss"
ra = run_ledger_pipeline(deals_m, None, {**cf, "sizing": {"mode": "DYNAMIC_LOT", "dynamic_scope": "as_traded"}}, schema, n_paths=6000)
assert ra["sizing"]["tail_reliability"] == "UNRELIABLE" and ra["sizing"]["unit"] == "x_historical_median_lot" and ra["scope"]["risk_scope"] == "as_traded"
ga = evaluate_gate({**ra, "ledger": {**ra["ledger"], "data_sufficiency": {"tier": "NORMAL"}}, "validation": {**ra["validation"], "coverage_test": {"status": "PASS"}}}, {"symbol": "XAUUSD", "exposure_k": 1.0, "drawdown_pct": 0.0})
assert ga["decision"] == "WAIT" and "sizing_tail_unreliable" in ga["reasons"]
# mismatch: deklarasi FIX_LOT pada data martingale
rm = run_ledger_pipeline(deals_m, None, {**base, "floating": {"mode": "off"}}, schema, n_paths=4000)
assert "declared_fix_lot_but_lot_depends_on_previous_result" in list(rm["sizing"]["per_strategy"].values())[0]["mismatch_warnings"]
print("sizing martingale: counterfactual->WAIT, as_traded->tail UNRELIABLE, mismatch terdeteksi: OK")
# 5. modal referensi: tanpa input dan jendela memuat pendanaan awal -> wajib manual
try:
    run_ledger_pipeline(deals, None, {"symbol": "XAUUSD", "floating": {"mode": "off"}}, schema, n_paths=2000, balance_now=100.0)
    raise SystemExit("seharusnya gagal")
except ValueError as e:
    assert "modal referensi" in str(e)
# 6. CLI file_import -> report.json
deals.to_csv("_deals.csv", index=False); bars.to_csv("_bars.csv", index=False)
json.dump(base, open("_cfg.json", "w"))
r = subprocess.run([sys.executable, "pipeline.py", "_cfg.json", "--deals", "_deals.csv", "--bars", "_bars.csv", "--out", "_report.json", "--paths", "6000"], capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-800:]
out = json.load(open("_report.json", encoding="utf-8"))
assert out["schema_version"] == "mc-report/0.3.0" and out["scope"]["symbol"] == "XAUUSD"
assert "\n  " in open("_report.json").read(), "harus multi-baris"
print("CLI file_import -> report.json multi-baris OK")
import pipeline
txt = pipeline.report_text_summary(out)
assert "XAUUSD" in txt and "headline shrink" in txt and "alpha_0.05" in txt and "retain k*=" in txt and "coverage_test=NOT_RUN" in txt, txt
txt2 = pipeline.report_text_summary(json.load(open("report_sample_v03.json", encoding="utf-8")))
assert "zero k*=0.620 (lot 0.62)" in txt2 and "shrink_point" in txt2, txt2
print(txt2)
print("ALL OK pipeline")


def test_golden_script():
    """Bentuk fungsi pytest (diizinkan PRD-00 §7.3 / AGENTS.md §3): seluruh
    pernyataan golden di atas berjalan saat impor modul; tidak ada nilai
    perbandingan yang diubah. Fungsi ini hanya membuat berkas terkoleksi pytest."""
