"""Walk-forward berpurge dan EV setup (Addendum A01; port golden snip_addendum)."""

from __future__ import annotations

import numpy as np

from mclab.forecast.metrics import logistic_fit, logistic_predict


def walk_forward_forecast(X, y, horizon, train_min=250, step=20, embargo=0, l2=1.0):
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


def simulate_logret_paths(n, steps, sigma_step, mu_step=0.0, df=6, rng=None):
    rng = rng or np.random.default_rng(0)
    z = rng.standard_t(df, (n, steps)) * np.sqrt((df - 2) / df)
    return np.cumsum(mu_step + sigma_step * z, axis=1)


def _setup_pnl(cum_logret, entry, tp, sl, side):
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
    pnl, tp_first, sl_first = _setup_pnl(cum_logret, entry, tp, sl, side)
    raw = float(pnl.mean())
    ctrl = float(_setup_pnl(cum_ctrl, entry, tp, sl, side)[0].mean()) if cum_ctrl is not None else 0.0
    excess = raw - ctrl
    n = len(pnl)
    p_tp = float(tp_first.mean())
    se = float(np.sqrt(p_tp * (1 - p_tp) / n))
    return {
        "p_tp": p_tp,
        "p_sl": float(sl_first.mean()),
        "p_timeout": float(1.0 - tp_first.mean() - sl_first.mean()),
        "p_tp_ci95": [p_tp - 1.96 * se, p_tp + 1.96 * se],
        "ev_gross": raw,
        "ev_gross_control": ctrl,
        "ev_excess": excess,
        "ev_net": excess - cost,
        "ev_net_stress": excess - cost * stress,
        "ev_net_r": (excess - cost) / sl,
        "ev_net_r_stress": (excess - cost * stress) / sl,
        "break_even_cost": excess,
    }
