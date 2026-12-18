"""Kurva eksposur dan solusi k* (FINAL 10.2, 17.16)."""

from __future__ import annotations

import numpy as np

from mclab.core.bootstrap import prob_with_ci, stationary_bootstrap_paths
from mclab.core.drawdown import max_drawdown_pct
from mclab.core.edge import apply_edge_policy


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


def exposure_limits_by_policy(
    cum,
    capital,
    x_pct,
    alpha,
    st,
    seed,
    policies=("retain", "shrink", "shrink_point", "zero"),
    points_per_bucket=1,
):
    """k* untuk tiap kebijakan edge pada kumpulan path yang SAMA (common random numbers)."""
    out = {}
    for pol in policies:
        shifted = apply_edge_policy(cum, st, pol, np.random.default_rng(seed), points_per_bucket=points_per_bucket)
        out[pol] = solve_exposure_limit(shifted, capital, x_pct, alpha)
    return out
