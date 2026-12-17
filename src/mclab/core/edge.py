"""Kebijakan edge Mode L dan k* per kebijakan (FINAL 10.4, 17.21, OI-26)."""

from __future__ import annotations

import numpy as np

from mclab.core.bootstrap import stationary_bootstrap_paths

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
    mu_shrunk = min(lam * mu_hat, mu_hat)  # hanya boleh MENURUNKAN nilai pusat
    return {
        "mu_hat": mu_hat,
        "sigma": sigma,
        "se": se,
        "tau": float(tau),
        "lambda": lam,
        "mu_shrunk": float(mu_shrunk),
        "post_sd": float(np.sqrt(lam) * se),
        "s0": s0,
    }


def edge_target_mean(st, policy, custom_mu=None):
    mu_hat = st["mu_hat"]
    if policy == "retain":
        return mu_hat
    if policy in ("shrink", "shrink_point"):
        return st["mu_shrunk"]
    if policy == "zero":  # hilangkan edge POSITIF; edge negatif tidak dinaikkan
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


def edge_dependence(k_live, ks):
    """ks = {'zero':..., 'shrink_point':..., 'retain':...} (k* pada alpha yang sama). Memakai varian TITIK karena
    hanya varian titik yang dijamin terurut zero <= shrink_point <= retain; varian 'shrink' (draw posterior) tidak."""
    if k_live <= ks["zero"]:
        return "NONE"  # aman bahkan tanpa mengandalkan edge
    if k_live <= ks["shrink_point"]:
        return "PARTIAL"  # aman hanya bila sebagian edge bertahan
    if k_live <= ks["retain"]:
        return "RETAIN_ONLY"  # aman hanya bila edge historis bertahan penuh
    return "EXCEEDS_ALL"


def headline_policy(effective_policy, state_dependent):
    """Judul kebijakan: shrink default; bila state_dependent dan shrink -> zero."""
    if effective_policy == "shrink" and state_dependent:
        return "zero", "sizing_state_dependent_auto_switch_to_zero"
    return effective_policy, "default" if effective_policy == "shrink" else "user_selected"
