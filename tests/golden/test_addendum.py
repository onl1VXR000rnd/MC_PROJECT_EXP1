import copy, json
import numpy as np, pandas as pd
from snip_addendum import *

rng = np.random.default_rng(11)

# 1. Brier / BSS
y = rng.integers(0, 2, 5000)
assert abs(brier(np.full(5000, 0.5), y) - 0.25) < 1e-12
assert brier_skill(np.full(5000, 0.5), y, np.full(5000, 0.5)) == 0.0
assert brier_skill(y.astype(float), y, np.full(5000, 0.5)) == 1.0

# 2. Kalibrasi: terkalibrasi -> slope ~1; terlalu percaya diri -> slope ~0.5
pt = rng.uniform(0.2, 0.8, 40000)
yy = (rng.uniform(size=pt.size) < pt).astype(float)
c0 = calibration_fit(pt, yy)
zt = np.log(pt / (1 - pt))
c1 = calibration_fit(1 / (1 + np.exp(-2 * zt)), yy)
print("slope terkalibrasi", round(c0["slope"], 3), "overconfident", round(c1["slope"], 3))
assert 0.93 < c0["slope"] < 1.07 and abs(c0["intercept"]) < 0.06
assert 0.42 < c1["slope"] < 0.58
rb = reliability_bins(pt, yy)
assert all(abs(b["p_mean"] - b["freq"]) < 0.05 for b in rb if b["n"] > 1000)

# 3. Ukuran sampel (rumus Addendum)
n55, n53 = n_required(0.55), n_required(0.53)
print("n_required", n55, n53)
assert 590 <= n55 <= 620 and 1650 <= n53 <= 1800

# 4. BH-FDR
pv = [0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216]
f = bh_fdr(pv, 0.05)
assert list(f["reject"]) == [True, True] + [False] * 8 and np.all(np.diff(f["p_adj"]) >= -1e-12)

# 5. Walk-forward: acak murni (tanpa sinyal) vs AR(1) (ada sinyal)
def make_ret(n, phi, seed):
    g = np.random.default_rng(seed)
    e = g.standard_normal(n)
    r = np.zeros(n)
    for t in range(1, n):
        r[t] = phi * r[t - 1] + e[t]
    return r

def forecast_eval(r, h=1, seed=1):
    n = len(r)
    csum = np.concatenate([[0], np.cumsum(r)])
    y = np.full(n, np.nan)
    fwd = csum[h + 1:] - csum[1:n - h + 1]            # return t+1..t+h
    y[:n - h] = (fwd > 0).astype(float)
    X = np.column_stack([r, pd.Series(r).rolling(5, min_periods=1).mean().to_numpy()])
    ok = ~np.isnan(y)
    p, pref = walk_forward_forecast(X[ok], y[ok], h, train_min=500, step=25, embargo=1)
    m = ~np.isnan(p)
    ci = bss_ci(p[m], y[ok][m], pref[m], block=max(h, 10), n_boot=300, rng=np.random.default_rng(seed))
    cal = calibration_fit(p[m], y[ok][m])
    return ci, cal, int(m.sum()), p[m], y[ok][m]

null_lo = []
for s in range(6):
    ci, cal, n, *_ = forecast_eval(make_ret(4000, 0.0, 100 + s), seed=s)
    null_lo.append(ci["ci"][0])
print("null: BSS CI low per seed", np.round(null_lo, 4))
assert max(null_lo) <= 0.0, "model tanpa sinyal tidak boleh lolos CI>0"

ci, cal, n, p, yv = forecast_eval(make_ret(6000, 0.25, 5))
print("sinyal AR(1): BSS", round(ci["bss"], 4), "CI", np.round(ci["ci"], 4), "slope", round(cal["slope"], 3), "n", n)
assert ci["ci"][0] > 0 and 0.8 <= cal["slope"] <= 1.2

# 5b. Purge: tidak ada bocoran -> label masa depan murni tak boleh diprediksi (random walk, horizon 5)
ci5, *_ = forecast_eval(make_ret(4000, 0.0, 77), h=5, seed=3)
assert ci5["ci"][0] <= 0.0

# 5c. Bocoran sengaja (fitur = label maju) HARUS terdeteksi sebagai bss tinggi -> bukti uji bekerja
r = make_ret(3000, 0.0, 9)
yl = (np.concatenate([r[1:], [0]]) > 0).astype(float)
pl, prl = walk_forward_forecast((2 * yl - 1)[:, None], yl, 1, train_min=300, step=20)
m = ~np.isnan(pl)
assert brier_skill(pl[m], yl[m], prl[m]) > 0.5

# 6. Audit arah EA
def make_px(n_bars, seed):
    g = np.random.default_rng(seed)
    lp = np.cumsum(g.standard_normal(n_bars) * 0.0006)
    idx = pd.date_range("2024-01-01", periods=n_bars, freq="15min")
    return pd.Series(100 * np.exp(lp), index=idx)

px = make_px(48000, 21)
hb = 96                                                      # 1 hari M15
logp = np.log(px.to_numpy())
Rf = logp[hb:] - logp[:-hb]

def make_ea(skill, n, seed, px=px):
    g = np.random.default_rng(seed)
    j = np.sort(g.choice(len(px) - hb - 1, n, replace=False))
    sign_true = np.sign(Rf[j])
    correct = g.uniform(size=n) < skill
    sides = np.where(correct, sign_true, -sign_true)
    return px.index[j] + pd.Timedelta(minutes=3), sides.astype(int)

res = {}
for (name, sk), sd in zip([("A_null", 0.5), ("B_null", 0.5), ("C_null", 0.5), ("D_null", 0.5), ("E_null", 0.5),
                           ("F_skill58", 0.58)], [101, 102, 103, 104, 105, 0]):
    t, s = make_ea(sk, 700, sd)
    res[name] = directional_audit(t, s, px, hb, n_perm=1000, rng=np.random.default_rng(1))
    print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res[name].items()})
names = list(res)
adj = bh_fdr([res[k]["p_value"] for k in names], 0.10)
print("p_adj", dict(zip(names, np.round(adj["p_adj"], 4))))
assert adj["reject"][-1] and not adj["reject"][:-1].any()
assert res["F_skill58"]["hit_rate"] > 0.53

# EA yang sisinya acak murni dari waktu entry nyata: p-value ~ seragam -> tidak ada klaim palsu
ps = []
for s in range(40):
    t, side = make_ea(0.5, 500, 1000 + s)
    ps.append(directional_audit(t, side, px, hb, n_perm=400, rng=np.random.default_rng(s))["p_value"])
fp = float(np.mean(np.array(ps) < 0.05))
print("false-positive rate pada alpha 0.05:", fp)
assert fp <= 0.15

# daya empiris: EA berketerampilan 58% (n=700 entri), 20 seed
pw = [directional_audit(*make_ea(0.58, 700, 200 + s), px, hb, n_perm=400, rng=np.random.default_rng(s))["p_value"]
      for s in range(20)]
power = float(np.mean(np.array(pw) < 0.05))
print("daya empiris (58%, n=700, alpha 0.05):", power)
assert power >= 0.8

# 7. EV per setup dengan biaya (jalur sinyal dan kontrol memakai bilangan acak yang sama)
sig = 0.002
mart = -0.5 * sig ** 2                                         # harga (bukan log harga) bermartingale
def paths(drift, seed, steps=600, n=30000):
    return simulate_logret_paths(n, steps, sig, mart + drift, rng=np.random.default_rng(seed))
ctrl = paths(0.0, 1)
e = ev_setup(ctrl, 100.0, tp=2.0, sl=1.0, side=+1, cost=0.05, cum_ctrl=ctrl)
print("EV kontrol vs dirinya:", round(e["ev_excess"], 6), "| EV mentah kontrol (bias grid):", round(e["ev_gross_control"], 4),
      "| p_tp", round(e["p_tp"], 4))
assert e["ev_excess"] == 0.0 and e["ev_net"] == -0.05 and abs(e["p_tp"] - 1 / 3) < 0.03
# zero drift + BUY vs SELL: simetri, excess ~ 0 (seed berbeda -> hanya galat Monte Carlo)
e0 = ev_setup(paths(0.0, 2), 100.0, 2.0, 1.0, +1, 0.05, cum_ctrl=ctrl)
es0 = ev_setup(paths(0.0, 3), 100.0, 2.0, 1.0, -1, 0.05, cum_ctrl=ctrl)
print("zero drift excess BUY/SELL:", round(e0["ev_excess"], 4), round(es0["ev_excess"], 4))
assert abs(e0["ev_excess"]) < 0.05 and abs(es0["ev_excess"]) < 0.05
# drift positif: BUY untung, SELL rugi; break-even cost > biaya
cs = paths(3e-5, 1)
eb = ev_setup(cs, 100.0, 2.0, 1.0, +1, 0.05, cum_ctrl=ctrl)
ess = ev_setup(cs, 100.0, 2.0, 1.0, -1, 0.05, cum_ctrl=ctrl)
print("drift+: BUY excess", round(eb["ev_excess"], 4), "SELL", round(ess["ev_excess"], 4), "break-even BUY", round(eb["break_even_cost"], 4),
      "net_r_stress", round(eb["ev_net_r_stress"], 4))
assert eb["ev_excess"] > 0.10 and ess["ev_excess"] < -0.10 and eb["break_even_cost"] > 0.05 and eb["ev_net"] > 0
assert abs(eb["break_even_cost"] - eb["ev_excess"]) < 1e-12
# biaya besar menghapus edge: break-even < biaya -> EV bersih negatif
ebh = ev_setup(cs, 100.0, 2.0, 1.0, +1, cost=0.4, cum_ctrl=ctrl)
assert ebh["ev_net"] < 0 < ebh["break_even_cost"]

# 8. Mesin status
good_ev = {"n_eff": 900, "bss_ci": [0.004, 0.03], "calibration": {"slope": 0.97}, "p_adj": 0.03}
assert skill_status({**good_ev, "n_eff": 300})["status"] == "INSUFFICIENT_DATA"
assert skill_status({**good_ev, "bss_ci": [-0.01, 0.02]})["status"] == "NOT_DEMONSTRATED"
assert skill_status({**good_ev, "bss_ci_drift_zero": [-0.002, 0.03]})["reasons"] == ["bss_ci_drift_zero_not_above_zero"]
assert skill_status({**good_ev, "bss_ci_drift_zero": [0.002, 0.03]})["status"] == "HISTORICALLY_SUPPORTED"
assert "calibration_slope_out_of_range" in skill_status({**good_ev, "calibration": {"slope": 0.5}})["reasons"]
assert "not_significant_after_fdr" in skill_status({**good_ev, "p_adj": 0.4})["reasons"]
assert skill_status(good_ev)["status"] == "HISTORICALLY_SUPPORTED"
assert skill_status(good_ev, forward={"n": 150, "bss": 0.01, "bss_ci": [-0.01, 0.03]})["status"] == "DEMONSTRATED"
assert skill_status(good_ev, forward={"n": 150, "bss": -0.01, "bss_ci": [-0.03, 0.01]})["status"] == "HISTORICALLY_SUPPORTED"
assert skill_status(good_ev, forward={"n": 150, "bss": -0.05, "bss_ci": [-0.09, -0.01]})["status"] == "REVOKED"
assert skill_status(good_ev, forward={"n": 40, "bss": 0.2, "bss_ci": [0.1, 0.3]})["status"] == "HISTORICALLY_SUPPORTED"
ea_ev = {"n_eff": 400, "p_adj": 0.02, "mean_signed_return": 0.0004}
assert ea_skill_status(ea_ev)["status"] == "HISTORICALLY_SUPPORTED"
assert ea_skill_status({**ea_ev, "mean_signed_return": -0.0001})["status"] == "NOT_DEMONSTRATED"
assert ea_skill_status(ea_ev, forward={"n": 120, "mean_signed_return": 0.0002, "se": 0.0003})["status"] == "DEMONSTRATED"
assert ea_skill_status(ea_ev, forward={"n": 120, "mean_signed_return": -0.001, "se": 0.0003})["status"] == "REVOKED"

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
print("addendum tests OK")
