"""F2 ramalan kipas probabilistik (Mode F; estimasi dengan ketidakpastian, bukan klaim edge)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from mclab.forecast.cost import cost_model
from mclab.forecast.metrics import (
    block_resample_idx,
    brier,
    brier_skill,
    bss_ci,
    calibration_fit,
    reliability_bins,
)
from mclab.forecast.status import skill_status
from mclab.forecast.walkforward import simulate_logret_paths, walk_forward_forecast

NOTE = "Estimasi probabilistik dengan ketidakpastian; bukan klaim akurasi atau edge."


def fan_features(bars: pd.DataFrame, windows=(4, 16)) -> np.ndarray:
    """Fitur tanpa look-ahead pada bar t: momentum & realized vol jendela pendek."""
    close = bars["close"].to_numpy(float)
    n = len(close)
    logret = np.zeros(n)
    if n > 1:
        logret[1:] = np.diff(np.log(close))
    cols = []
    for w in windows:
        momentum = np.full(n, np.nan)
        vol = np.full(n, np.nan)
        for t in range(w, n):
            momentum[t] = close[t] / close[t - w] - 1.0
            vol[t] = float(np.std(logret[t - w + 1 : t + 1]))
        cols.extend([momentum, vol])
    return np.column_stack(cols)


def _bss_boot(p, y, p_ref, block, n_boot, seed):
    rng = np.random.default_rng(seed)
    vals = np.empty(n_boot)
    for i in range(n_boot):
        ix = block_resample_idx(len(y), block, rng)
        vals[i] = brier_skill(p[ix], y[ix], p_ref[ix])
    vals = vals[np.isfinite(vals)]
    return float(np.mean(vals <= 0.0)) if len(vals) else float("nan")


def forecast_fan(
    bars: pd.DataFrame,
    horizons=(1, 4, 16),
    *,
    windows=(4, 16),
    train_min=250,
    step=20,
    l2=1.0,
    n_boot=200,
    seed=0,
) -> dict:
    """Tabel horizon -> p_up, p_ref, BSS+CI, kalibrasi, reliability bins, n_eff, dan status jujur."""
    close = bars["close"].to_numpy(float)
    times = bars["time"].to_numpy() if "time" in bars.columns else np.arange(len(close))
    n = len(close)
    feats = fan_features(bars, windows)
    max_w = max(windows)
    rows, pvals = [], []
    for h in horizons:
        h = int(h)
        idx = np.arange(max_w, n - h)
        if len(idx) < 30:
            rows.append({"horizon_bars": h, "n": 0, "status": "INSUFFICIENT_DATA", "reasons": ["too_few_bars"]})
            pvals.append(float("nan"))
            continue
        X = feats[idx]
        y = (close[idx + h] > close[idx]).astype(float)
        p, p_ref = walk_forward_forecast(X, y, horizon=h, train_min=train_min, step=step, l2=l2)
        mask = np.isfinite(p) & np.isfinite(p_ref)
        if int(mask.sum()) < 30:
            rows.append(
                {"horizon_bars": h, "n": int(mask.sum()), "status": "INSUFFICIENT_DATA", "reasons": ["no_test_obs"]}
            )
            pvals.append(float("nan"))
            continue
        pv, yv, refv = p[mask], y[mask], p_ref[mask]
        boot = bss_ci(pv, yv, refv, block=h, n_boot=n_boot, rng=np.random.default_rng(seed + h))
        pval = _bss_boot(pv, yv, refv, block=h, n_boot=n_boot, seed=seed + 1000 + h)
        cal = calibration_fit(pv, yv)
        test_idx = idx[mask]
        row = {
            "horizon_bars": h,
            "n": len(yv),
            "n_eff": len(np.unique(test_idx // h)),
            "brier": brier(pv, yv),
            "bss": boot["bss"],
            "bss_ci": boot["ci"],
            "bss_p": pval,
            "calibration": cal,
            "reliability_bins": reliability_bins(pv, yv),
            "p_up_last": float(pv[-1]),
            "p_ref_last": float(refv[-1]),
            "as_of": str(pd.Timestamp(times[int(test_idx[-1])])),
            "note": NOTE,
        }
        rows.append(row)
        pvals.append(pval)
    if pvals:
        from mclab.forecast.metrics import bh_fdr

        finite = [v if np.isfinite(v) else 1.0 for v in pvals]
        adj = bh_fdr(finite, q=0.10)["p_adj"]
        for row, pa in zip(rows, adj, strict=True):
            row["p_adj"] = float(pa)
            if "calibration" in row:
                ev = {
                    "n_eff": row["n_eff"],
                    "bss_ci": row["bss_ci"],
                    "calibration": row["calibration"],
                    "p_adj": float(pa),
                }
                row.update(skill_status(ev))
    return {
        "note": NOTE,
        "symbol": None,
        "as_of": str(pd.Timestamp(times[-1])) if len(times) else None,
        "horizons": rows,
    }


def forecast_setups(
    p_up: float,
    p_ref: float,
    sigma_step: float,
    entry: float,
    tp_r: float,
    sl_r: float,
    cost_r: float = 0.0,
    n_paths: int = 2000,
    steps: int = 16,
    seed: int = 0,
) -> dict:
    """EV LONG dan SHORT satu setup dari jalur Student-t (ev_excess dikurangi kontrol drift nol)."""
    out = {}
    tp, sl = entry * tp_r, entry * sl_r
    for side_name, side in (("LONG", 1), ("SHORT", -1)):
        paths = simulate_logret_paths(n_paths, steps, sigma_step, 0.0, 6, np.random.default_rng(seed + side))
        ctrl = np.zeros((n_paths, steps))
        from mclab.forecast.walkforward import ev_setup

        out[side_name] = ev_setup(paths, entry, tp, sl, side, cost=cost_r * sl, cum_ctrl=ctrl)
    return out


__all__ = ["NOTE", "cost_model", "fan_features", "forecast_fan", "forecast_setups"]
