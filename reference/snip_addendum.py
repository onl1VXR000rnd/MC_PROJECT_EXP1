"""Kode Mode F (Addendum A01): skor probabilistik, kalibrasi, audit arah EA, walk-forward, FDR, EV setup."""
import numpy as np
import pandas as pd
from scipy import stats

# Ambang SEMENTARA (PROVISIONAL, 🟦): ditetapkan dari eksperimen E-22/E-23, dibekukan sebelum Fase 4.
SKILL_THR = {
    "bss_ci_low_min": 0.0,      # batas bawah CI95 Brier Skill Score harus > ini
    "slope_lo": 0.8,            # kemiringan kalibrasi yang dapat diterima
    "slope_hi": 1.2,
    "fdr_q": 0.10,              # tingkat FDR (Benjamini-Hochberg) lintas hipotesis
    "n_eff_min": 600,           # observasi independen efektif minimum (model)
    "n_eff_min_ea": 250,        # idem untuk audit arah EA (hanya mendeteksi edge besar)
    "forward_n_min": 100,       # ramalan forward minimum sebelum status DEMONSTRATED
}


# ------------------------------------------------------------------ skor probabilistik dan kalibrasi
def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def brier_skill(p, y, p_ref):
    """BSS = 1 - Brier(model) / Brier(pembanding). > 0 berarti mengalahkan baseline."""
    b0 = brier(p_ref, y)
    return float("nan") if b0 <= 0 else float(1.0 - brier(p, y) / b0)


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def logistic_fit(X, y, l2=1.0, iters=50, tol=1e-8):
    """Regresi logistik IRLS dengan penalti ridge (intersep tidak dipenalti). X tanpa kolom konstanta."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    n, d = X.shape
    A = np.column_stack([np.ones(n), X])
    beta = np.zeros(d + 1)
    P = np.eye(d + 1) * l2
    P[0, 0] = 0.0
    for _ in range(iters):
        p = _sigmoid(A @ beta)
        w = np.clip(p * (1 - p), 1e-6, None)
        g = A.T @ (y - p) - P @ beta
        H = (A * w[:, None]).T @ A + P
        step = np.linalg.solve(H, g)
        beta += step
        if np.max(np.abs(step)) < tol:
            break
    return beta


def logistic_predict(beta, X):
    return _sigmoid(beta[0] + np.asarray(X, float) @ beta[1:])


def calibration_fit(p, y, eps=1e-4):
    """Rekalibrasi logistik y ~ a + b*logit(p). Terkalibrasi sempurna: a = 0 dan b = 1.
    b < 1: terlalu percaya diri; b > 1: terlalu ragu."""
    p = np.clip(np.asarray(p, float), eps, 1 - eps)
    z = np.log(p / (1 - p))
    if np.std(z) < 1e-6:
        return {"intercept": float("nan"), "slope": float("nan")}
    beta = logistic_fit(z.reshape(-1, 1), y, l2=1e-6)
    return {"intercept": float(beta[0]), "slope": float(beta[1])}


def reliability_bins(p, y, n_bins=10):
    p, y = np.asarray(p, float), np.asarray(y, float)
    edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, n_bins - 1)
    out = []
    for b in range(n_bins):
        m = idx == b
        if m.any():
            out.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int(m.sum()),
                        "p_mean": float(p[m].mean()), "freq": float(y[m].mean())})
    return out


def block_resample_idx(n, block, rng):
    """Indeks moving-block bootstrap sepanjang n (blok >= horizon agar ketergantungan tumpang tindih terbawa)."""
    block = max(1, int(block))
    nb = int(np.ceil(n / block))
    starts = rng.integers(0, max(n - block + 1, 1), nb)
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n]


def bss_ci(p, y, p_ref, block, n_boot=500, alpha=0.05, rng=None):
    rng = rng or np.random.default_rng(0)
    p, y, p_ref = np.asarray(p, float), np.asarray(y, float), np.asarray(p_ref, float)
    vals = np.empty(n_boot)
    for i in range(n_boot):
        ix = block_resample_idx(len(y), block, rng)
        vals[i] = brier_skill(p[ix], y[ix], p_ref[ix])
    lo, hi = np.nanquantile(vals, [alpha / 2, 1 - alpha / 2])
    return {"bss": brier_skill(p, y, p_ref), "ci": [float(lo), float(hi)]}


# ------------------------------------------------------------------ walk-forward dengan purge dan embargo
def walk_forward_forecast(X, y, horizon, train_min=250, step=20, embargo=0, l2=1.0):
    """X[i] hanya memakai informasi sampai waktu i; y[i] = 1 bila return maju (i -> i+horizon) > 0.
    Untuk blok uji yang mulai di s, pelatihan hanya memakai i <= s - horizon - embargo (PURGE: label sampel
    latih tidak boleh menjangkau ke periode uji). Pembanding p_ref = frekuensi dasar di data latih."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    if X.ndim == 1:
        X = X[:, None]
    n = len(y)
    p, p_ref = np.full(n, np.nan), np.full(n, np.nan)
    s = train_min + horizon + embargo
    while s < n:
        e = min(s + step, n)
        tr = np.arange(0, s - horizon - embargo + 1)
        if len(tr) >= train_min and y[tr].min() != y[tr].max():
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-12
            beta = logistic_fit((X[tr] - mu) / sd, y[tr], l2)
            p[s:e] = logistic_predict(beta, (X[s:e] - mu) / sd)
            p_ref[s:e] = y[tr].mean()
        s = e
    return p, p_ref


# ------------------------------------------------------------------ audit arah EA dari riwayat deal
def directional_audit(entry_times, sides, px, horizon_bars, n_perm=2000, rng=None):
    """Apakah ARAH entry sebuah EA memprediksi gerak harga setelahnya lebih baik dari kebetulan?
    entry_times: waktu buka posisi (dari ledger); sides: +1 BUY / -1 SELL;
    px: pd.Series harga (mis. open bar M15) berindeks waktu naik. Harga entry = bar yang memuat waktu entry
    (tanpa melihat bar sesudahnya). Dua null: (1) acak sisi antar-entry; (2) geser waktu secara melingkar
    (mempertahankan pengelompokan sisi). p-value konservatif = max dari keduanya."""
    rng = rng or np.random.default_rng(0)
    hb = int(horizon_bars)
    logp = np.log(px.to_numpy(float))
    m = len(logp) - hb
    R = logp[hb:] - logp[:m]                                  # R[j] = return maju dari bar j
    j = px.index.searchsorted(pd.DatetimeIndex(entry_times), side="right") - 1
    s = np.asarray(sides, float)
    ok = (j >= 0) & (j < m)
    j, s = j[ok], s[ok]
    n = int(len(j))
    if n < 2 or m <= 2 * hb:
        return {"n": n, "n_eff": 0, "mean_signed_return": float("nan"), "hit_rate": float("nan"),
                "p_side_perm": float("nan"), "p_time_shift": float("nan"), "p_value": float("nan")}
    r = R[j]
    stat = float(np.mean(s * r))
    S = rng.permuted(np.tile(s, (n_perm, 1)), axis=1)
    null1 = (S * r[None, :]).mean(axis=1)
    ks = rng.integers(hb, m - hb + 1, n_perm)
    null2 = (s[None, :] * R[(j[None, :] + ks[:, None]) % m]).mean(axis=1)
    p1 = (1 + int((null1 >= stat).sum())) / (1 + n_perm)
    p2 = (1 + int((null2 >= stat).sum())) / (1 + n_perm)
    nz = r != 0
    return {"n": n, "n_eff": int(len(np.unique(j // hb))),
            "mean_signed_return": stat, "hit_rate": float(np.mean(np.sign(r[nz]) == s[nz])),
            "p_side_perm": float(p1), "p_time_shift": float(p2), "p_value": float(max(p1, p2))}


# ------------------------------------------------------------------ banyak hipotesis dan ukuran sampel
def bh_fdr(p, q=0.10):
    """Benjamini-Hochberg: p disesuaikan dan penanda tolak pada FDR q."""
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / np.arange(1, m + 1)
    adj = np.minimum(np.minimum.accumulate(ranked[::-1])[::-1], 1.0)
    out = np.empty(m)
    out[order] = adj
    return {"p_adj": out, "reject": out <= q}


def n_required(p1, p0=0.5, alpha=0.05, power=0.80):
    """Observasi INDEPENDEN yang dibutuhkan untuk mendeteksi hit-rate p1 vs p0 (uji satu sisi, pendekatan normal)."""
    za, zb = stats.norm.ppf(1 - alpha), stats.norm.ppf(power)
    return int(np.ceil(((za * np.sqrt(p0 * (1 - p0)) + zb * np.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2))


# ------------------------------------------------------------------ mesin status klaim
def skill_status(ev, thr=SKILL_THR, forward=None):
    """Sumber MODEL. ev: n_eff, bss_ci [lo, hi] (vs frekuensi dasar), bss_ci_drift_zero (opsional, vs p=0,5),
    calibration {slope}, p_adj.
    forward (opsional): n, bss, bss_ci. Status: INSUFFICIENT_DATA | NOT_DEMONSTRATED |
    HISTORICALLY_SUPPORTED | DEMONSTRATED | REVOKED."""
    if ev["n_eff"] < thr["n_eff_min"]:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["n_eff_below_min"]}
    reasons = []
    for key in ("bss_ci", "bss_ci_drift_zero"):          # pembanding utama = frekuensi dasar; juga harus > drift-nol murni
        if key in ev and not ev[key][0] > thr["bss_ci_low_min"]:
            reasons.append(f"{key}_not_above_zero")
    slope = ev["calibration"]["slope"]
    if not (slope == slope and thr["slope_lo"] <= slope <= thr["slope_hi"]):
        reasons.append("calibration_slope_out_of_range")
    if not ev["p_adj"] <= thr["fdr_q"]:
        reasons.append("not_significant_after_fdr")
    if reasons:
        return {"status": "NOT_DEMONSTRATED", "reasons": reasons}
    status, why = "HISTORICALLY_SUPPORTED", ["forward_not_enough_data"]
    if forward is not None and forward["n"] >= thr["forward_n_min"]:
        if forward["bss_ci"][1] < 0:
            return {"status": "REVOKED", "reasons": ["forward_degraded"]}
        if forward["bss"] >= 0:
            status, why = "DEMONSTRATED", []
        else:
            why = ["forward_bss_negative"]
    return {"status": status, "reasons": why}


def ea_skill_status(ev, thr=SKILL_THR, forward=None):
    """Sumber AUDIT EA. ev: n_eff, p_adj, mean_signed_return. forward: n, mean_signed_return, se."""
    if ev["n_eff"] < thr["n_eff_min_ea"]:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["n_eff_below_min"]}
    reasons = []
    if not ev["mean_signed_return"] > 0:
        reasons.append("mean_signed_return_not_positive")
    if not ev["p_adj"] <= thr["fdr_q"]:
        reasons.append("not_significant_after_fdr")
    if reasons:
        return {"status": "NOT_DEMONSTRATED", "reasons": reasons}
    status, why = "HISTORICALLY_SUPPORTED", ["forward_not_enough_data"]
    if forward is not None and forward["n"] >= thr["forward_n_min"]:
        if forward["mean_signed_return"] + 1.645 * forward["se"] < 0:
            return {"status": "REVOKED", "reasons": ["forward_degraded"]}
        if forward["mean_signed_return"] >= 0:
            status, why = "DEMONSTRATED", []
        else:
            why = ["forward_mean_negative"]
    return {"status": status, "reasons": why}


# ------------------------------------------------------------------ EV per setup (entry, TP, SL) dan biaya
def simulate_logret_paths(n, steps, sigma_step, mu_step=0.0, df=6, rng=None):
    """Log return kumulatif sejak entry; inovasi Student-t berskala sehingga simpangan baku = sigma_step."""
    rng = rng or np.random.default_rng(0)
    z = rng.standard_t(df, (n, steps)) * np.sqrt((df - 2) / df)
    return np.cumsum(mu_step + sigma_step * z, axis=1)


def _setup_pnl(cum_logret, entry, tp, sl, side):
    """PnL per jalur (satuan harga). TP diisi di level (konservatif: gap menguntungkan diabaikan);
    SL diisi di harga bar PERTAMA yang menembus level (gap yang merugikan ikut dihitung);
    TP dan SL pada bar yang sama -> SL lebih dulu; tidak tersentuh -> keluar di akhir horizon."""
    move = side * (entry * np.exp(cum_logret) - entry)
    T = move.shape[1]
    hit_tp, hit_sl = move >= tp, move <= -sl
    ftp = np.where(hit_tp.any(1), hit_tp.argmax(1), T)
    fsl = np.where(hit_sl.any(1), hit_sl.argmax(1), T)
    tp_first = (ftp < fsl) & (ftp < T)
    sl_first = (fsl <= ftp) & (fsl < T)
    at_sl = move[np.arange(len(move)), np.minimum(fsl, T - 1)]
    pnl = np.where(tp_first, tp, np.where(sl_first, np.minimum(at_sl, -sl), move[:, -1]))
    return pnl, tp_first, sl_first


def ev_setup(cum_logret, entry, tp, sl, side, cost=0.0, stress=1.5, cum_ctrl=None):
    """EV satu setup (entry, tp, sl) dari jalur harga hasil simulasi. tp, sl: jarak harga POSITIF; side: +1/-1;
    cost: biaya round-turn (satuan harga). cum_ctrl: jalur KONTROL berdrift nol pada grid dan bilangan acak yang
    sama; EV kontrol (bias diskretisasi grid dan fill) dikurangkan: ev_excess = ev_gross - ev_gross_control.
    break_even_cost = ev_excess: biaya round-turn yang membuat EV bersih tepat nol."""
    pnl, tp_first, sl_first = _setup_pnl(cum_logret, entry, tp, sl, side)
    raw = float(pnl.mean())
    ctrl = float(_setup_pnl(cum_ctrl, entry, tp, sl, side)[0].mean()) if cum_ctrl is not None else 0.0
    excess = raw - ctrl
    n = len(pnl)
    p_tp = float(tp_first.mean())
    se = float(np.sqrt(p_tp * (1 - p_tp) / n))
    return {"p_tp": p_tp, "p_sl": float(sl_first.mean()),
            "p_timeout": float(1.0 - tp_first.mean() - sl_first.mean()),
            "p_tp_ci95": [p_tp - 1.96 * se, p_tp + 1.96 * se],
            "ev_gross": raw, "ev_gross_control": ctrl, "ev_excess": excess,
            "ev_net": excess - cost, "ev_net_stress": excess - cost * stress,
            "ev_net_r": (excess - cost) / sl, "ev_net_r_stress": (excess - cost * stress) / sl,
            "break_even_cost": excess}


# ------------------------------------------------------------------ gerbang v0.4: LONG / SHORT / WAIT
RULES_F = {
    "registered_utc": "2026-12-07T00:00:00Z",            # dibekukan SEBELUM melihat hasil apa pun
    "allowed_skill_status": ["DEMONSTRATED"],            # HISTORICALLY_SUPPORTED hanya flag, tidak cukup
    "allowed_skill_sources": ["MODEL", "EA_AUDIT"],
    "block_drift_sources": ["scenario"],                 # skenario = stres, bukan dasar keputusan
    "min_p_edge": 0.03,                                  # |P(naik) - p_ref| minimum
    "min_ev_net_r_stress": 0.0,                          # EV bersih setelah biaya stres, satuan R (jarak SL)
    "max_forecast_age_min": 1440,                        # ramalan kedaluwarsa
}


def evaluate_gate_v04(report, live, rules_f=RULES_F, risk_rules=None):
    """Gerbang v0.4. Lapis 1 (izin risiko) = evaluate_gate v0.3 (tidak berubah). Lapis 2 (arah) hanya dievaluasi
    bila lapis 1 = PASS. Hasil: LONG | SHORT | WAIT. Lab tidak pernah mengirim order; ini hanya keputusan terhitung.
    live: symbol, lot ATAU exposure_k, drawdown_pct, now (ISO-8601 UTC)."""
    from gate_consumer import evaluate_gate, RULES
    risk = evaluate_gate(report, live, risk_rules or RULES)
    out = {"decision": "WAIT", "risk_permission": risk["decision"], "direction": None,
           "reasons": list(risk["reasons"]), "flags": list(risk["flags"]), "evidence": dict(risk["evidence"])}
    if risk["decision"] != "PASS":
        return out
    fc = report.get("forecast")
    if not fc or fc.get("status") == "NOT_AVAILABLE":
        out["reasons"].append("forecast_missing")
        return out
    if fc.get("symbol") != live["symbol"]:
        out["reasons"].append("forecast_symbol_mismatch")
    sk = fc["directional_skill"]
    out["evidence"]["directional_skill"] = {"status": sk["status"], "source": sk.get("source")}
    if sk["status"] not in rules_f["allowed_skill_status"]:
        out["reasons"].append(f"directional_skill_{sk['status'].lower()}")
        if sk["status"] == "HISTORICALLY_SUPPORTED":
            out["flags"].append("skill_historical_only")
    if sk.get("source") not in rules_f["allowed_skill_sources"]:
        out["reasons"].append("directional_skill_source_unknown")
    if fc["drift_source"] in rules_f["block_drift_sources"]:
        out["reasons"].append("drift_source_scenario")
    age = (pd.Timestamp(live["now"]) - pd.Timestamp(fc["as_of"])).total_seconds() / 60.0
    out["evidence"]["forecast_age_min"] = round(age, 1)
    if age < 0 or age > rules_f["max_forecast_age_min"]:
        out["reasons"].append("forecast_stale")
    if out["reasons"] != risk["reasons"]:
        return out

    p_up, p_ref = fc["signal"]["p_up"], fc["signal"]["p_ref"]
    best, best_ev = None, rules_f["min_ev_net_r_stress"]
    for side_name, sgn in (("LONG", 1), ("SHORT", -1)):
        st = fc["setups"].get(side_name)
        if st is None:
            continue
        edge_ok = sgn * (p_up - p_ref) >= rules_f["min_p_edge"]
        ev = st["ev_net_r_stress"]
        if edge_ok and ev > best_ev:
            best, best_ev = side_name, ev
    if best is None:
        out["reasons"].append("no_edge_after_costs")
        return out
    out.update({"decision": best, "direction": best})
    out["evidence"].update({"p_up": p_up, "ev_net_r_stress": best_ev,
                            "lot_ceiling": out["evidence"].get("lot_star")})
    return out
