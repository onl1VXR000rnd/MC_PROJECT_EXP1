import hashlib
import json
import re
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from arch import arch_model
from arch.bootstrap import optimal_block_length
from scipy.stats import ks_2samp, spearmanr


# ---------- fungsi dasar (juga ada di Bagian 17.2 / 17.3 / 17.7 dokumen) ----------
def max_drawdown_pct(equity):
    peak = np.maximum.accumulate(equity, axis=1)
    return (1.0 - equity / peak).max(axis=1)


def max_drawdown_abs(equity):
    peak = np.maximum.accumulate(equity, axis=1)
    return (peak - equity).max(axis=1)


def stationary_bootstrap_paths(x, n_paths, length, mean_block, rng):
    n = len(x)
    p = 1.0 / mean_block
    idx = np.empty((n_paths, length), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n, n_paths)
    restart = rng.random((n_paths, length)) < p
    jumps = rng.integers(0, n, (n_paths, length))
    for t in range(1, length):
        idx[:, t] = np.where(restart[:, t], jumps[:, t], (idx[:, t - 1] + 1) % n)
    return x[idx]


def prob_with_ci(flags, z=1.96):
    n = flags.size
    p = flags.mean()
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return p, centre - half, centre + half


# ---------- SNIPPETS BARU (disisipkan ke dokumen oleh assembler) ----------
def auto_block_length(x):
    """Panjang blok rata-rata otomatis (Politis-White, varian stationary bootstrap)."""
    obl = optimal_block_length(np.asarray(x))
    return max(1.0, float(obl["stationary"].iloc[0]))


def block_length_sensitivity(x, factors=(0.5, 1.0, 2.0)):
    """Uji sensitivitas: jalankan ulang analisis di tiap panjang blok ini."""
    b = auto_block_length(x)
    return {f: max(1.0, b * f) for f in factors}


VOL_SPECS = {
    "garch": dict(vol="GARCH", p=1, o=0, q=1),      # default baseline
    "gjr": dict(vol="GARCH", p=1, o=1, q=1),        # GJR-GARCH (asimetri)
    "egarch": dict(vol="EGARCH", p=1, o=1, q=1),    # EGARCH
}


def fit_vol_model(ret_pct, model="garch", dist="t"):
    """dist: 't' (default) | 'skewt' | 'normal'. ret_pct: log return dalam PERSEN."""
    am = arch_model(ret_pct, mean="Constant", dist=dist, **VOL_SPECS[model])
    return am.fit(disp="off")


def fhs_paths_arch(res, horizon, n_paths, seed):
    """FHS lewat arch: bootstrap residual terstandarisasi. Return (n_paths, horizon), persen."""
    f = res.forecast(horizon=horizon, method="bootstrap", simulations=n_paths,
                     random_state=np.random.RandomState(seed))
    return f.simulations.values[-1]


def assemble_positions(deals):
    """deals: DataFrame deal MT5 (kolom: time, type, entry, magic, position_id, volume, price,
    commission, swap, profit, fee, symbol, comment). Satu baris hasil = satu POSISI."""
    d = deals[(deals["symbol"] != "") & deals["entry"].isin([0, 1, 2, 3])].copy()
    d["net"] = d["profit"] + d["commission"] + d["swap"] + d["fee"]
    d = d.sort_values("time")
    g = d.groupby("position_id")
    entry = d[d["entry"] == 0].groupby("position_id").first()      # comment/magic dari deal MASUK
    closed = d[d["entry"].isin([1, 2, 3])].groupby("position_id")["time"].max()
    pos = pd.DataFrame({
        "open_time": entry["time"], "side": entry["type"], "volume": entry["volume"],
        "open_price": entry["price"], "magic": entry["magic"], "symbol": entry["symbol"],
        "comment": entry["comment"],
    })
    pos["close_time"] = closed
    pos["net_pnl"] = g["net"].sum()
    counts = {
        "positions_closed": int(pos["close_time"].notna().sum()),
        "positions_still_open": int(pos["close_time"].isna().sum()),
        "positions_dropped_no_entry_in_window": int(len(set(d["position_id"]) - set(entry.index))),
    }
    pos = pos.dropna(subset=["close_time"])
    pos["pnl_per_lot"] = pos["net_pnl"] / pos["volume"]
    return pos.reset_index(), counts


def overlap_diagnostics(pos):
    """Seberapa sering posisi tumpang tindih / saling hedge (hedging account)."""
    buy, sell = (pos["side"] == 0).astype(int), (pos["side"] == 1).astype(int)
    ev = pd.concat([
        pd.DataFrame({"t": pos["open_time"], "dn": 1, "dl": buy, "ds": sell}),
        pd.DataFrame({"t": pos["close_time"], "dn": -1, "dl": -buy, "ds": -sell}),
    ]).sort_values(["t", "dn"]).reset_index(drop=True)
    for c in ("dn", "dl", "ds"):
        ev[c] = ev[c].cumsum()
    dur = ev["t"].shift(-1).sub(ev["t"]).dt.total_seconds().fillna(0.0)
    active = dur[ev["dn"] >= 1].sum()
    if active == 0:
        return {"avg_concurrent_positions": 0.0, "pct_active_time_multi_position": 0.0,
                "hedge_fraction_of_active_time": 0.0}
    return {
        "avg_concurrent_positions": float((ev["dn"] * dur).sum() / active),
        "pct_active_time_multi_position": float(dur[ev["dn"] > 1].sum() / active),
        "hedge_fraction_of_active_time": float(dur[(ev["dl"] > 0) & (ev["ds"] > 0)].sum() / active),
    }


def bucket_pnl(pos, freq="1D", value_col="net_pnl"):
    """Agregasi P&L TERREALISASI per blok waktu (berdasarkan waktu close).
    value_col: "net_pnl" (mata uang akun, as-traded) atau "pnl_per_lot" (dinormalisasi per 1,0 lot).
    Close di Sabtu/Minggu digeser ke Senin supaya total P&L tidak hilang.
    Hari kerja tanpa aktivitas = bucket 0 (frekuensi trading adalah bagian dari prosesnya)."""
    t = pos["close_time"]
    shift_days = pd.Series(np.where(t.dt.dayofweek == 5, 2, np.where(t.dt.dayofweek == 6, 1, 0)),
                           index=t.index)
    t = t + pd.to_timedelta(shift_days, unit="D")
    s = pd.Series(pos[value_col].to_numpy(), index=pd.DatetimeIndex(t)).sort_index().resample(freq).sum()
    return s[s.index.dayofweek < 5]


def sufficiency_tier(n_positions, n_buckets, thr):
    """-> 'REJECT' | 'LOW_CONFIDENCE' | 'NORMAL' | 'UNCALIBRATED'.
    thr = {'reject_below': {'positions': .., 'buckets': ..}, 'normal_from': {...}} atau None.
    Ambang BELUM dikalibrasi (OI-19 / eksperimen E-10); angka apa pun di sini sementara."""
    if thr is None:
        return "UNCALIBRATED"
    if n_positions < thr["reject_below"]["positions"] or n_buckets < thr["reject_below"]["buckets"]:
        return "REJECT"
    if n_positions < thr["normal_from"]["positions"] or n_buckets < thr["normal_from"]["buckets"]:
        return "LOW_CONFIDENCE"
    return "NORMAL"


def homogeneity_diagnostics(groups, p_warn=0.01):
    """groups: {strategy_id: array P&L per lot}. Hanya PERINGATAN, bukan larangan pooling."""
    ids = list(groups)
    pairs = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            ks = ks_2samp(groups[ids[i]], groups[ids[j]])
            pairs.append({"a": ids[i], "b": ids[j],
                          "ks_stat": float(ks.statistic), "p_value": float(ks.pvalue)})
    return {"pairs": pairs, "warning": any(p["p_value"] < p_warn for p in pairs), "p_warn": p_warn}


def simulate_cum_pnl(bucket_values, n_paths, horizon, mean_block, rng):
    """Block bootstrap pada aliran P&L per blok waktu. Return kumulatif (n_paths, horizon+1), kolom 0 = 0."""
    sims = stationary_bootstrap_paths(np.asarray(bucket_values, float), n_paths, horizon, mean_block, rng)
    return np.concatenate([np.zeros((n_paths, 1)), np.cumsum(sims, axis=1)], axis=1)


def exposure_curve(cum, capital, factors, x_pct):
    """P(max drawdown > x%) untuk tiap faktor eksposur k (kelipatan ukuran historis). cum dipakai ulang
    di semua k (common random numbers) -> kurva monoton dan perbandingan antar-k adil."""
    out = {}
    for k in factors:
        flags = max_drawdown_pct(capital + k * cum) > x_pct / 100.0
        p, lo, hi = prob_with_ci(flags)
        out[float(k)] = {"p": float(p), "ci95": [float(lo), float(hi)]}
    return out


def solve_exposure_limit(cum, capital, x_pct, alpha, k_lo=1e-3, k_hi=64.0, iters=40):
    """k terbesar dengan BATAS ATAS CI95 dari P(DD > x%) <= alpha (konservatif). Bisection di skala log."""
    def upper(k):
        return prob_with_ci(max_drawdown_pct(capital + k * cum) > x_pct / 100.0)[2]
    if upper(k_lo) > alpha:
        return {"k_star": 0.0, "status": "INFEASIBLE_AT_K_LO"}
    if upper(k_hi) <= alpha:
        return {"k_star": float(k_hi), "status": "CAPPED_AT_K_HI"}
    lo, hi = k_lo, k_hi
    for _ in range(iters):
        mid = float(np.sqrt(lo * hi))
        if upper(mid) <= alpha:
            lo = mid
        else:
            hi = mid
    return {"k_star": float(lo), "status": "OK"}


def draw_task(args):
    """Satu outer draw (Mode L): replikasi dataset (ketidakpastian 'parameter' = distribusi empirisnya
    sendiri), lalu inner paths dari replikasi itu."""
    seed_seq, x, M, horizon, mean_block, dd_thr = args
    rng = np.random.default_rng(seed_seq)
    replicate = stationary_bootstrap_paths(x, 1, len(x), mean_block, rng)[0]
    paths = stationary_bootstrap_paths(replicate, M, horizon, mean_block, rng)
    eq = np.concatenate([np.zeros((M, 1)), np.cumsum(paths, axis=1)], axis=1)
    return float((max_drawdown_abs(eq) > dd_thr).mean())


def run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, root_seed, workers=3):
    """Wajib dipanggil dari dalam `if __name__ == "__main__":` (Windows memakai spawn)."""
    seeds = np.random.SeedSequence(root_seed).spawn(B)
    tasks = [(s, x, M, horizon, mean_block, dd_thr) for s in seeds]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return np.array(list(ex.map(draw_task, tasks, chunksize=1)))


def batch_means_ci(per_draw, z=1.96):
    """CI di level outer draw (path dalam satu draw berkorelasi, jadi jangan dianggap independen)."""
    m = per_draw.mean()
    se = per_draw.std(ddof=1) / np.sqrt(len(per_draw))
    return float(m), float(m - z * se), float(m + z * se)


def config_hash(cfg):
    """Hash konfigurasi run (kunci diurutkan) untuk jejak audit semua setelan GUI."""
    blob = json.dumps(cfg, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def to_jsonable(o):
    if isinstance(o, dict):
        return {str(k): to_jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return to_jsonable(o.tolist())
    if isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, float) and not np.isfinite(o):
        return None
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%dT%H:%M:%SZ")
    return o


def write_report(report, path):
    """JSON multi-baris (indent=2) agar mudah diaudit manusia; NaN/Inf -> null."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(report), f, indent=2, ensure_ascii=False, allow_nan=False)


# =====================================================================================
# BARU di FINAL: sizing, kebijakan edge, konversi lot, estimasi floating, waktu server
# =====================================================================================

# ---------- sizing per strategi (OI-11) ----------
# Ambang di bawah ini SEMENTARA (🟦): definisi operasional "fix lot" ditetapkan dari data nyata di E-15.
SIZING_THR = {"cv_near_fixed": 0.05, "rho_abs": 0.20, "rho_p": 0.01,
              "ratio_after_loss": 1.25, "min_positions": 30}


def classify_sizing(d, thr=SIZING_THR):
    """Satu-satunya klasifikasi keras: lot identik di semua posisi (FIX_LOT). Selebihnya memakai ambang sementara."""
    if d["distinct_lots"] == 1:
        return {"detected_mode": "FIX_LOT", "state_dependent": False, "direction": None}
    mode = "NEAR_FIXED" if d["lot_cv"] < thr["cv_near_fixed"] else "DYNAMIC_LOT"
    rho, p, ratio = d["spearman_lot_vs_prev_result"], d["spearman_p_value"], d["after_loss_vs_after_win_lot_ratio"]
    if d["n_positions"] < thr["min_positions"] or (rho is None and ratio is None):
        return {"detected_mode": mode, "state_dependent": None, "direction": None}   # tak dapat ditentukan
    by_rho = rho is not None and abs(rho) >= thr["rho_abs"] and p is not None and p < thr["rho_p"]
    by_ratio = ratio is not None and (ratio >= thr["ratio_after_loss"] or ratio <= 1.0 / thr["ratio_after_loss"])
    flag = bool(by_rho or by_ratio)
    direction = None
    if flag:
        up_after_loss = (rho is not None and rho < 0) if by_rho else (ratio is not None and ratio > 1.0)
        direction = "up_after_loss" if up_after_loss else "up_after_win"
    return {"detected_mode": mode, "state_dependent": flag, "direction": direction}


def sizing_diagnostics(pos, thr=SIZING_THR):
    """Per magic: apakah lot tetap, dan apakah lot bergantung pada hasil sebelumnya?
    'Hasil sebelumnya' = P&L posisi terakhir yang sudah ditutup (close <= waktu buka) pada magic yang sama.
    Basket yang ditutup serentak: urutan antar-posisi pada detik yang sama tak terdefinisi (keterbatasan)."""
    out = {}
    for magic, g in pos.groupby("magic"):
        g = g.sort_values("open_time")
        lots = g["volume"].to_numpy(float)
        d = {"n_positions": int(len(g)),
             "distinct_lots": int(np.unique(np.round(lots, 8)).size),
             "lot_min": float(lots.min()), "lot_median": float(np.median(lots)), "lot_max": float(lots.max()),
             "lot_cv": float(lots.std() / lots.mean())}
        by_close = g.sort_values("close_time")
        ct, cp, cid = by_close["close_time"].to_numpy(), by_close["net_pnl"].to_numpy(float), by_close["position_id"].to_numpy()
        idx = np.searchsorted(ct, g["open_time"].to_numpy(), side="right") - 1
        safe = np.clip(idx, 0, None)
        idx = np.where((idx >= 0) & (cid[safe] == g["position_id"].to_numpy()), idx - 1, idx)   # bukan dirinya sendiri
        prev = np.where(idx >= 0, cp[np.clip(idx, 0, None)], np.nan)
        ok = ~np.isnan(prev)
        rho = p = ratio = None
        if ok.sum() >= 10 and d["distinct_lots"] > 1:
            r = spearmanr(lots[ok], prev[ok])
            rho, p = float(r.statistic), float(r.pvalue)
        loss, win = ok & (prev < 0), ok & (prev > 0)
        if loss.sum() >= 5 and win.sum() >= 5:
            ratio = float(np.median(lots[loss]) / np.median(lots[win]))
        d.update(spearman_lot_vs_prev_result=rho, spearman_p_value=p, after_loss_vs_after_win_lot_ratio=ratio)
        d["classification"] = classify_sizing(d, thr)
        out[int(magic)] = d
    return out


def sizing_mismatch(declared, detected_mode, state_dependent):
    """Peringatan bila deklarasi pengguna bertentangan dengan data. Hanya peringatan, tidak pernah menolak."""
    w = []
    if declared == "FIX_LOT" and detected_mode == "DYNAMIC_LOT":
        w.append("declared_fix_lot_but_data_shows_dynamic_lot")
    if declared == "FIX_LOT" and state_dependent:
        w.append("declared_fix_lot_but_lot_depends_on_previous_result")
    if declared == "DYNAMIC_LOT" and detected_mode == "FIX_LOT":
        w.append("declared_dynamic_lot_but_data_shows_fix_lot")
    return w


# ---------- kebijakan edge Mode L (OI-26) ----------
EDGE_POLICIES = ("retain", "shrink", "shrink_point", "zero", "custom")


def edge_stats(x, mean_block, rng, s0=0.5, n_boot=400, periods_per_year=252):
    """Statistik shrinkage satu arah. x: P&L per blok waktu. s0 = prior skeptis (skala Sharpe tahunan)."""
    x = np.asarray(x, float)
    mu_hat, sigma = float(x.mean()), float(x.std(ddof=1))
    reps = stationary_bootstrap_paths(x, n_boot, len(x), mean_block, rng).mean(axis=1)
    se = float(reps.std(ddof=1))
    tau = s0 * sigma / np.sqrt(periods_per_year)
    denom = tau**2 + se**2
    lam = float(tau**2 / denom) if denom > 0 else 0.0
    mu_shrunk = min(lam * mu_hat, mu_hat)                  # hanya boleh MENURUNKAN nilai pusat
    return {"mu_hat": mu_hat, "sigma": sigma, "se": se, "tau": float(tau), "lambda": lam,
            "mu_shrunk": float(mu_shrunk), "post_sd": float(np.sqrt(lam) * se), "s0": s0}


def edge_target_mean(st, policy, custom_mu=None):
    mu_hat = st["mu_hat"]
    if policy == "retain":
        return mu_hat
    if policy in ("shrink", "shrink_point"):
        return st["mu_shrunk"]
    if policy == "zero":                                   # hilangkan edge POSITIF; edge negatif tidak dinaikkan
        return min(mu_hat, 0.0)
    if policy == "custom":
        return float(custom_mu)
    raise ValueError(policy)


def apply_edge_policy(cum, st, policy, rng=None, custom_mu=None, points_per_bucket=1):
    """Geser kumulatif P&L: cum + delta * t. Drift per blok = mean target; 'shrink' juga menarik drift
    per-path dari posterior N(mu_shrunk, post_sd^2) (ketidakpastian edge ikut disimulasikan)."""
    if policy == "retain":
        return cum
    t = np.arange(cum.shape[1]) / points_per_bucket
    target = edge_target_mean(st, policy, custom_mu)
    if policy == "shrink":
        if rng is None:
            raise ValueError("policy 'shrink' butuh rng")
        delta = rng.normal(target, st["post_sd"], size=(cum.shape[0], 1)) - st["mu_hat"]
    else:
        delta = target - st["mu_hat"]
    return cum + delta * t


def exposure_limits_by_policy(cum, capital, x_pct, alpha, st, seed,
                              policies=("retain", "shrink", "shrink_point", "zero"), points_per_bucket=1):
    """k* untuk tiap kebijakan edge pada kumpulan path yang SAMA (common random numbers)."""
    out = {}
    for pol in policies:
        shifted = apply_edge_policy(cum, st, pol, np.random.default_rng(seed), points_per_bucket=points_per_bucket)
        out[pol] = solve_exposure_limit(shifted, capital, x_pct, alpha)
    return out


def edge_dependence(k_live, ks):
    """ks = {'zero':..., 'shrink_point':..., 'retain':...} (k* pada alpha yang sama). Memakai varian TITIK karena
    hanya varian titik yang dijamin terurut zero <= shrink_point <= retain; varian 'shrink' (draw posterior) tidak."""
    if k_live <= ks["zero"]:
        return "NONE"                      # aman bahkan tanpa mengandalkan edge
    if k_live <= ks["shrink_point"]:
        return "PARTIAL"                   # aman hanya bila sebagian edge bertahan
    if k_live <= ks["retain"]:
        return "RETAIN_ONLY"               # aman hanya bila edge historis bertahan penuh
    return "EXCEEDS_ALL"


# ---------- lot <-> faktor eksposur (OI-11, OI-22) ----------
LOT_MIN = 0.01          # satu-satunya batas keras; TIDAK ada batas atas (100 lot pun diterima)


def floor_to_step(x, step=0.01):
    return round(float(np.floor(x / step + 1e-9)) * step, 8)


def k_to_lot(k_star, reference_lot=1.0, step=0.01):
    """lot* = floor_to_step(k* x reference_lot). Pada data yang dinormalisasi per lot, reference_lot = 1,0."""
    return floor_to_step(k_star * reference_lot, step)


def lot_to_k(lot, reference_lot=1.0):
    return float(lot) / float(reference_lot)


def validate_lot(lot, spec=None, large_lot_warn=10.0):
    """Minimum 0,01 (error keras); selain itu hanya PERINGATAN. spec (opsional, dari broker/akun):
    volume_min, volume_step, volume_max, margin_per_lot, free_margin."""
    try:
        v = float(lot)
    except (TypeError, ValueError):
        return {"ok": False, "lot": None, "errors": ["lot_not_a_number"], "warnings": []}
    if not np.isfinite(v):
        return {"ok": False, "lot": None, "errors": ["lot_not_finite"], "warnings": []}
    if v < LOT_MIN:
        return {"ok": False, "lot": v, "errors": ["lot_below_minimum_0.01"], "warnings": []}
    spec, w = spec or {}, []
    step = spec.get("volume_step", 0.01)
    if abs(v / step - round(v / step)) > 1e-6:
        w.append("lot_not_multiple_of_step")
    if v >= large_lot_warn:
        w.append("large_lot")
    if "volume_min" in spec and v < spec["volume_min"] - 1e-12:
        w.append("below_broker_volume_min")
    if "volume_max" in spec and v > spec["volume_max"] + 1e-12:
        w.append("above_broker_volume_max")
    if "margin_per_lot" in spec and "free_margin" in spec and v * spec["margin_per_lot"] > spec["free_margin"]:
        w.append("margin_insufficient_for_lot")
    return {"ok": True, "lot": v, "errors": [], "warnings": w}


# ---------- operasi balance dan modal referensi (OI-21) ----------
def balance_operations(deals):
    """Ringkas deposit/withdrawal (DEAL_TYPE_BALANCE = 2). Semuanya DIKELUARKAN dari P&L."""
    b = deals[deals["type"] == 2]
    dep, wd = b[b["profit"] > 0], b[b["profit"] < 0]
    return {"n_deposits": int(len(dep)), "total_deposits": float(dep["profit"].sum()),
            "n_withdrawals": int(len(wd)), "total_withdrawals": float(-wd["profit"].sum()),
            "excluded_from_pnl": True}


def suggest_reference_capital(balance_now, deals):
    """Saran modal referensi = saldo sekarang dikurangi semua mutasi dalam jendela (trading + balance).
    Bila jendela memuat pendanaan awal akun, hasilnya <= 0 -> tidak ada saran; pengguna wajib mengisi manual."""
    moved = float(deals[["profit", "commission", "swap", "fee"]].sum().sum())
    cap = float(balance_now) - moved
    if cap <= 0:
        return {"value": None, "reason": "window_includes_account_funding_set_manually"}
    return {"value": cap, "reason": "balance_now_minus_movements_in_window"}


# ---------- waktu server MT5 (OI-20) ----------
def detect_server_offset_hours(server_tick_epoch, utc_epoch):
    """Selisih waktu server terhadap UTC (jam), dibulatkan ke 30 menit. Panggil saat pasar buka."""
    return round((float(server_tick_epoch) - float(utc_epoch)) / 1800.0) * 0.5


def server_to_utc(ts_server, rule):
    """ts_server: Series datetime NAIF (waktu server). rule:
    {"type": "fixed", "hours": 2} | {"type": "zone", "name": "Europe/Athens"} | {"type": "ny_close_plus7"}.
    ny_close_plus7 = server GMT+2 musim dingin / GMT+3 musim panas dengan tanggal DST AS (umum di broker forex)."""
    s = pd.Series(pd.to_datetime(ts_server))
    kind = rule["type"]
    if kind == "fixed":
        return s - pd.to_timedelta(rule["hours"], unit="h")
    if kind == "zone":
        return s.dt.tz_localize(rule["name"], ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None)
    if kind == "ny_close_plus7":
        local = s - pd.Timedelta(hours=7)
        return local.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None)
    raise ValueError(kind)


# ---------- estimasi drawdown mengambang dari bar (OI-25) ----------
def floating_series(pos, bars, contract_size, fx_to_account=1.0):
    """ESTIMASI ekuitas intraposisi (P&L relatif terhadap awal jendela) dari bar OHLC.
    Konvensi: bar b memuat waktu t bila waktu_bar[b] <= t < waktu_bar[b+1] (searchsorted 'right' - 1).
    Posisi dibuka di bar i0 dan ditutup di bar i1:
      floating_close[b] = posisi terbuka pada PENUTUPAN bar b   -> b in [i0, i1-1]
      floating_worst[b] = harga terburuk di dalam bar b         -> b in [i0, i1]   (konservatif di bar buka/tutup)
      realized      masuk di bar i1 (tepat sekali, tanpa hitung ganda dengan floating)
    equity_close[b] = realized_cum[b]   + floating_close[b]
    equity_worst[b] = realized_cum[b-1] + floating_worst[b]
    Asumsi: kurs profit->akun = fx_to_account (konstan); komisi/swap hanya masuk saat close (via net_pnl)."""
    tb = bars["time"].to_numpy(dtype="datetime64[ns]")
    hi, lo, cl = (bars[c].to_numpy(float) for c in ("high", "low", "close"))
    n = len(tb)
    i0 = np.searchsorted(tb, pos["open_time"].to_numpy(dtype="datetime64[ns]"), side="right") - 1
    i1 = np.searchsorted(tb, pos["close_time"].to_numpy(dtype="datetime64[ns]"), side="right") - 1
    fl_close, fl_worst, real_at = np.zeros(n), np.zeros(n), np.zeros(n)
    for a, b, side, vol, px, pnl in zip(i0, i1, pos["side"].to_numpy(), pos["volume"].to_numpy(float),
                                         pos["open_price"].to_numpy(float), pos["net_pnl"].to_numpy(float)):
        if b < 0:
            continue                                   # ditutup sebelum data bar dimulai
        a = max(int(a), 0)
        b = min(int(b), n - 1)
        sign = 1.0 if side == 0 else -1.0              # 0 = buy, 1 = sell
        mult = sign * vol * contract_size * fx_to_account
        worst = lo if side == 0 else hi
        if b > a:
            fl_close[a:b] += mult * (cl[a:b] - px)
        fl_worst[a:b + 1] += mult * (worst[a:b + 1] - px)
        real_at[b] += pnl
    real_cum = np.cumsum(real_at)
    prev_cum = np.concatenate([[0.0], real_cum[:-1]])
    return pd.DataFrame({"realized_cum": real_cum, "floating_close": fl_close, "floating_worst": fl_worst,
                         "equity_close": real_cum + fl_close, "equity_worst": prev_cum + fl_worst},
                        index=pd.DatetimeIndex(bars["time"]))


def mtm_bucket(fs):
    """Blok harian dari estimasi ekuitas: delta = perubahan equity_close akhir blok; trough = titik terendah
    intrablok relatif terhadap akhir blok sebelumnya (selalu <= min(delta, 0)). Bar Sabtu/Minggu digeser ke Senin
    (sama seperti bucket_pnl) sehingga sum(delta) = equity_close terakhir."""
    t = fs.index.to_series()
    shift = np.where(t.dt.dayofweek == 5, 2, np.where(t.dt.dayofweek == 6, 1, 0))
    key = (t + pd.to_timedelta(shift, unit="D")).dt.normalize()
    g = fs.groupby(key.to_numpy())
    end, low = g["equity_close"].last(), g["equity_worst"].min()
    days = pd.bdate_range(end.index.min(), end.index.max())
    end = end.reindex(days).ffill()
    low = low.reindex(days)
    prev_end = end.shift(1).fillna(0.0)
    delta = end - prev_end
    low = low.fillna(end)
    trough = np.minimum(np.minimum(low - prev_end, delta), 0.0)
    return pd.DataFrame({"delta": delta, "trough": trough})


def simulate_cum_mtm(delta, trough, n_paths, horizon, mean_block, rng):
    """Block bootstrap atas PASANGAN (delta, trough) per blok. Kembalikan kumulatif 'berselang-seling':
    [0, dip_1, akhir_1, dip_2, akhir_2, ...] berbentuk (n_paths, 2*horizon+1) sehingga drawdown intrablok ikut terhitung.
    Pakai dengan exposure_curve / solve_exposure_limit seperti biasa; untuk kebijakan edge beri points_per_bucket=2."""
    pair = np.column_stack([np.asarray(delta, float), np.asarray(trough, float)])
    sims = stationary_bootstrap_paths(pair, n_paths, horizon, mean_block, rng)
    d, tr = sims[..., 0], sims[..., 1]
    cum = np.concatenate([np.zeros((n_paths, 1)), np.cumsum(d, axis=1)], axis=1)
    out = np.empty((n_paths, 2 * horizon + 1))
    out[:, 0] = 0.0
    out[:, 1::2] = cum[:, :-1] + tr
    out[:, 2::2] = cum[:, 1:]
    return out


# ---------- validator konfigurasi berbasis skema tunggal (Bagian 16) ----------
import math
import re


def _get(cfg, key, default=None):
    cur = cfg
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _set(cfg, key, value):
    cur = cfg
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _leaves(cfg, prefix=""):
    for k, v in cfg.items():
        path = f"{prefix}{k}"
        if isinstance(v, dict):
            yield from _leaves(v, path + ".")
        else:
            yield path, v


def _test(op, a, b=None):
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    if op == "in":
        return a in b
    if op == "isnull":
        return a is None
    if op == "notnull":
        return a is not None
    if a is None:
        return False
    return {"lt": a < b, "le": a <= b, "gt": a > b, "ge": a >= b}[op] if isinstance(a, (int, float)) else False


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _type_ok(p, v):
    t = p["type"]
    if t == "int":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "float":
        return _is_num(v)
    if t == "bool":
        return isinstance(v, bool)
    if t == "str":
        return isinstance(v, str)
    if t == "enum":
        return v in p["choices"]
    if t == "float_list":
        return isinstance(v, list) and all(_is_num(i) for i in v)
    if t == "int_list":
        return isinstance(v, list) and all(isinstance(i, int) and not isinstance(i, bool) for i in v)
    raise ValueError(t)


def validate_config(cfg, schema):
    """Validasi di SISI SERVER terhadap skema tunggal (form WebUI dibangkitkan dari skema yang sama).
    Hanya pelanggaran kontrak/rentang yang menjadi ERROR; prinsip yang dilanggar (mis. block length = 1) = PERINGATAN."""
    errors, warnings, ignored = [], [], []
    params = {p["key"]: p for p in schema["params"]}
    for path, _ in _leaves(cfg):
        if path not in params:
            errors.append({"key": path, "code": "unknown_parameter", "msg": "parameter tidak ada di skema"})
    eff = {}
    for key, p in params.items():
        req = p.get("requires")
        active = req is None or _test("in", _get(cfg, req["key"], params[req["key"]]["default"]), req["in"])
        given = _get(cfg, key, "__missing__")
        if not active:
            if given != "__missing__":
                ignored.append(key)
            _set(eff, key, p["default"])
            continue
        v = p["default"] if given == "__missing__" else given
        _set(eff, key, v)
        if v is None:
            if p.get("required"):
                errors.append({"key": key, "code": "required", "msg": "wajib diisi"})
            continue
        if not _type_ok(p, v):
            errors.append({"key": key, "code": "invalid_type_or_choice", "msg": f"harus bertipe {p['type']}" + (f" dari {p['choices']}" if p["type"] == "enum" else "")})
            continue
        if p["type"] == "str" and p.get("pattern") and not re.fullmatch(p["pattern"], v):
            errors.append({"key": key, "code": "pattern", "msg": p.get("pattern_msg", "format tidak valid")})
            continue
        items = v if isinstance(v, list) else [v]
        if p["type"] in ("int", "float", "float_list", "int_list"):
            for it in items:
                if "min" in p and it < p["min"]:
                    errors.append({"key": key, "code": "below_min", "msg": f"minimum {p['min']}"})
                    break
                if "max" in p and it > p["max"]:
                    errors.append({"key": key, "code": "above_max", "msg": f"maksimum {p['max']}"})
                    break
                if p.get("exclusive_min") is not None and it <= p["exclusive_min"]:
                    errors.append({"key": key, "code": "not_above_exclusive_min", "msg": f"harus > {p['exclusive_min']}"})
                    break
        for w in p.get("warn", []):
            if _test(w["op"], v, w.get("value")):
                warnings.append({"key": key, "msg": w["msg"]})
    for r in schema.get("rules", []):
        c = r["if"]
        if not _test(c["op"], _get(eff, c["key"]), c.get("value")):
            continue
        th = r.get("then")
        if th is None or not _test(th["op"], _get(eff, th["key"]), th.get("value")):
            (errors if r["severity"] == "error" else warnings).append({"key": r["id"], "code": r["id"], "msg": r["msg"]})
    changed = [k for k in params if _get(eff, k) != params[k]["default"]]
    return {"ok": not errors, "errors": errors, "warnings": warnings, "effective": eff,
            "changed_from_default": changed, "ignored_inactive": ignored}
