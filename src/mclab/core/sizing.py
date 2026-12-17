"""Diagnostik dan klasifikasi sizing (FINAL 7.12, 17.20)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

SIZING_THR = {
    "cv_near_fixed": 0.05,
    "rho_abs": 0.20,
    "rho_p": 0.01,
    "ratio_after_loss": 1.25,
    "min_positions": 30,
}


def classify_sizing(d: dict, thr: dict = SIZING_THR) -> dict:
    """Satu-satunya klasifikasi keras: lot identik di semua posisi (FIX_LOT). Selebihnya memakai ambang sementara."""
    if d["distinct_lots"] == 1:
        return {"detected_mode": "FIX_LOT", "state_dependent": False, "direction": None}
    mode = "NEAR_FIXED" if d["lot_cv"] < thr["cv_near_fixed"] else "DYNAMIC_LOT"
    rho, p, ratio = (
        d["spearman_lot_vs_prev_result"],
        d["spearman_p_value"],
        d["after_loss_vs_after_win_lot_ratio"],
    )
    if d["n_positions"] < thr["min_positions"] or (rho is None and ratio is None):
        return {"detected_mode": mode, "state_dependent": None, "direction": None}
    by_rho = rho is not None and abs(rho) >= thr["rho_abs"] and p is not None and p < thr["rho_p"]
    by_ratio = ratio is not None and (ratio >= thr["ratio_after_loss"] or ratio <= 1.0 / thr["ratio_after_loss"])
    flag = bool(by_rho or by_ratio)
    direction = None
    if flag:
        up_after_loss = (rho is not None and rho < 0) if by_rho else (ratio is not None and ratio > 1.0)
        direction = "up_after_loss" if up_after_loss else "up_after_win"
    return {"detected_mode": mode, "state_dependent": flag, "direction": direction}


def sizing_diagnostics(pos: pd.DataFrame, thr: dict = SIZING_THR) -> dict:
    """Per magic: apakah lot tetap, dan apakah lot bergantung pada hasil sebelumnya?
    'Hasil sebelumnya' = P&L posisi terakhir yang sudah ditutup (close <= waktu buka) pada magic yang sama.
    Basket yang ditutup serentak: urutan antar-posisi pada detik yang sama tak terdefinisi (keterbatasan)."""
    out = {}
    for magic, g in pos.groupby("magic"):
        g = g.sort_values("open_time")
        lots = g["volume"].to_numpy(float)
        d = {
            "n_positions": len(g),
            "distinct_lots": int(np.unique(np.round(lots, 8)).size),
            "lot_min": float(lots.min()),
            "lot_median": float(np.median(lots)),
            "lot_max": float(lots.max()),
            "lot_cv": float(lots.std() / lots.mean()),
        }
        by_close = g.sort_values("close_time")
        ct = by_close["close_time"].to_numpy()
        cp = by_close["net_pnl"].to_numpy(float)
        cid = by_close["position_id"].to_numpy()
        idx = np.searchsorted(ct, g["open_time"].to_numpy(), side="right") - 1
        safe = np.clip(idx, 0, None)
        idx = np.where((idx >= 0) & (cid[safe] == g["position_id"].to_numpy()), idx - 1, idx)  # bukan dirinya sendiri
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


def sizing_mismatch(declared: str, detected_mode: str, state_dependent: bool | None) -> list[str]:
    """Peringatan bila deklarasi pengguna bertentangan dengan data. Hanya peringatan, tidak pernah menolak."""
    w = []
    if declared == "FIX_LOT" and detected_mode == "DYNAMIC_LOT":
        w.append("declared_fix_lot_but_data_shows_dynamic_lot")
    if declared == "FIX_LOT" and state_dependent:
        w.append("declared_fix_lot_but_lot_depends_on_previous_result")
    if declared == "DYNAMIC_LOT" and detected_mode == "FIX_LOT":
        w.append("declared_dynamic_lot_but_data_shows_fix_lot")
    return w
