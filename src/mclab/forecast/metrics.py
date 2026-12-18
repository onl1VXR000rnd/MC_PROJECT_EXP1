"""Skor probabilistik, kalibrasi, FDR, ukuran sampel (Addendum A01; port golden snip_addendum)."""

from __future__ import annotations

import numpy as np
from scipy import stats

SKILL_THR = {
    "bss_ci_low_min": 0.0,
    "slope_lo": 0.8,
    "slope_hi": 1.2,
    "fdr_q": 0.10,
    "n_eff_min": 600,
    "n_eff_min_ea": 250,
    "forward_n_min": 100,
}


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def brier_skill(p, y, p_ref):
    b0 = brier(p_ref, y)
    return float("nan") if b0 <= 0 else float(1.0 - brier(p, y) / b0)


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def logistic_fit(X, y, l2=1.0, iters=50, tol=1e-8):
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
            out.append(
                {
                    "bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}",
                    "n": int(m.sum()),
                    "p_mean": float(p[m].mean()),
                    "freq": float(y[m].mean()),
                }
            )
    return out


def block_resample_idx(n, block, rng):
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


def bh_fdr(p, q=0.10):
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / np.arange(1, m + 1)
    adj = np.minimum(np.minimum.accumulate(ranked[::-1])[::-1], 1.0)
    out = np.empty(m)
    out[order] = adj
    return {"p_adj": out, "reject": out <= q}


def n_required(p1, p0=0.5, alpha=0.05, power=0.80):
    za, zb = stats.norm.ppf(1 - alpha), stats.norm.ppf(power)
    return int(np.ceil(((za * np.sqrt(p0 * (1 - p0)) + zb * np.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2))
