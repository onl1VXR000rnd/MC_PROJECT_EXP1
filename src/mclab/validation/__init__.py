"""Suite validasi V1-V6 (W4; PRD-Final Scope Plan W4).

Setiap cek mengembalikan {"id", "status": PASS|FAIL|WARN|INSUFFICIENT_DATA|NOT_DEMONSTRATED,
"findings": [...], "metrics": {...}}. Tidak ada klaim di luar angka yang dihitung.
"""

from __future__ import annotations

import itertools

import numpy as np
from scipy import stats

from mclab.core.generators import simulate_paths
from mclab.core.volmodels import fhs_paths_arch, fit_vol_model
from mclab.thresholds import load_thresholds


def _res(check_id, status, findings=None, metrics=None):
    return {"id": check_id, "status": status, "findings": list(findings or []), "metrics": metrics or {}}


def kupiec_pof(exceedances: int, n: int, alpha: float) -> float:
    """Kupiec POF LR test p-value (H0: frekuensi pelanggaran = alpha)."""
    if n <= 0 or not 0 < alpha < 1:
        raise ValueError("kupiec_pof: n > 0 dan 0 < alpha < 1 diperlukan")
    x = int(exceedances)
    if x == 0:
        lr = -2.0 * (n * np.log(1 - alpha))
    elif x == n:
        lr = -2.0 * (n * np.log(alpha))
    else:
        phat = x / n
        lr = -2.0 * (x * np.log(alpha / phat) + (n - x) * np.log((1 - alpha) / (1 - phat)))
    return float(stats.chi2.sf(max(lr, 0.0), df=1))


def christoffersen_independence(flags: np.ndarray) -> float:
    """Christoffersen independence test p-value untuk pelanggaran berurutan."""
    f = np.asarray(flags, int)
    if len(f) < 3:
        raise ValueError("christoffersen: minimal 3 observasi")
    prev, cur = f[:-1], f[1:]
    n00 = int(((prev == 0) & (cur == 0)).sum())
    n01 = int(((prev == 0) & (cur == 1)).sum())
    n10 = int(((prev == 1) & (cur == 0)).sum())
    n11 = int(((prev == 1) & (cur == 1)).sum())
    if n00 + n01 == 0 or n10 + n11 == 0:
        return 1.0
    pi01 = n01 / (n00 + n01)
    pi11 = n11 / (n10 + n11)
    pi = (n01 + n11) / (n00 + n01 + n10 + n11)

    def ll(a, b, q):
        out = 0.0
        if a > 0:
            out += a * np.log(max(1 - q, 1e-15))
        if b > 0:
            out += b * np.log(max(q, 1e-15))
        return float(out)

    lr = -2.0 * (ll(n00 + n10, n01 + n11, pi) - (ll(n00, n01, pi01) + ll(n10, n11, pi11)))
    return float(stats.chi2.sf(max(lr, 0.0), df=1))


def v1_ledger(report: dict, thr: dict | None = None) -> dict:
    thr = thr or load_thresholds()["values"]
    integ = report.get("validation", {}).get("ledger_integrity", {})
    n_pos = int(report.get("ledger", {}).get("data_sufficiency", {}).get("n_positions", 0))
    reject = thr["data_sufficiency"]["reject_below"]
    findings, status = [], "PASS"
    if integ.get("status") != "PASS":
        findings.append("ledger_integrity_not_pass")
        status = "FAIL"
    if n_pos < reject["positions"]:
        findings.append("positions_below_reject_threshold")
        status = "INSUFFICIENT_DATA"
    return _res("V1", status, findings, {"n_positions": n_pos, "ledger_integrity": integ.get("status")})


def v2_model(returns_pct: np.ndarray, generator: str = "iid", seed: int = 0) -> dict:
    x = np.asarray(returns_pct, float)
    if len(x) < 60:
        return _res("V2", "INSUFFICIENT_DATA", ["too_few_returns"])
    rng = np.random.default_rng(seed)
    h = min(20, max(5, len(x) // 50))
    if generator == "fhs":
        fit = fit_vol_model(x)
        paths = fhs_paths_arch(fit, h, 500, seed)
    else:
        paths = simulate_paths(generator, x, 500, h, rng)
    hist_vol = float(np.std(x))
    sim_vol = float(np.std(paths))
    vol_ratio = sim_vol / hist_vol if hist_vol > 0 else float("nan")
    mean_diff = abs(float(np.mean(paths)) - float(np.mean(x)))
    ok = 0.5 <= vol_ratio <= 2.0 and np.isfinite(mean_diff)
    findings = [] if ok else ["sim_moments_outside_tolerance"]
    return _res(
        "V2",
        "PASS" if ok else "FAIL",
        findings,
        {"vol_ratio_at_h": vol_ratio, "mean_abs_diff": mean_diff, "h": h},
    )


def v3_exposure(report: dict) -> dict:
    ea = report.get("results", {}).get("exposure_analysis", {})
    curve = ea.get("p_dd_gt_x", {})
    vals = [float(v) for _, v in sorted(curve.items(), key=lambda kv: float(kv[0]))]
    if len(vals) < 2:
        return _res("V3", "INSUFFICIENT_DATA", ["no_exposure_curve"])
    mono = all(b <= a + 1e-12 for a, b in itertools.pairwise(vals))
    by = ea.get("exposure_limit", {}).get("by_policy", {})
    finite = (
        all(np.isfinite(v.get("k_star", float("nan"))) for pol in by.values() for v in pol.values()) if by else True
    )
    ok = mono and finite and bool(ea.get("edge_dependence", {}).get("point_variants_ordered", True))
    return _res(
        "V3", "PASS" if ok else "FAIL", [] if ok else ["curve_not_monotone_or_unordered"], {"points": len(curve)}
    )


def v4_coverage(returns: np.ndarray, alpha: float, thr: dict | None = None) -> dict:
    """Uji cakupan VaR historis: Kupiec POF + Christoffersen independence."""
    thr = (thr or load_thresholds()["values"])["validation"]
    x = np.asarray(returns, float)
    if len(x) < 50:
        return _res("V4", "INSUFFICIENT_DATA", ["too_few_returns"])
    var = float(np.quantile(x, alpha))
    flags = (x < var).astype(int)
    n, exc = len(x), int(flags.sum())
    p_pof = kupiec_pof(exc, n, alpha)
    p_ind = christoffersen_independence(flags)
    ok = p_pof >= thr["kupiec_p_min"] and p_ind >= thr["christoffersen_p_min"]
    freq = exc / n
    findings = []
    if abs(freq - alpha) > thr["coverage_tol"]:
        findings.append("coverage_tolerance_exceeded")
    if not ok:
        findings.append("kupiec_or_christoffersen_rejected")
    return _res(
        "V4",
        "PASS" if ok and not findings else "FAIL",
        findings,
        {"n": n, "exceedances": exc, "freq": freq, "alpha": alpha, "p_kupiec": p_pof, "p_christoffersen": p_ind},
    )


def v5_regime(returns: np.ndarray) -> dict:
    x = np.asarray(returns, float)
    if len(x) < 100:
        return _res("V5", "INSUFFICIENT_DATA", ["too_few_returns"])
    mid = len(x) // 2
    a, b = x[:mid], x[mid:]
    vol_a, vol_b = float(np.std(a)), float(np.std(b))
    ratio = vol_b / vol_a if vol_a > 0 else float("nan")
    ok = np.isfinite(ratio) and 0.5 <= ratio <= 2.0
    return _res("V5", "PASS" if ok else "WARN", [] if ok else ["regime_vol_shift"], {"vol_ratio_2nd_over_1st": ratio})


def v6_determinism(fn, seed: int = 0) -> dict:
    a, b = fn(seed), fn(seed)
    ok = a == b
    return _res("V6", "PASS" if ok else "FAIL", [] if ok else ["non_deterministic_output"])


def run_suite(
    report: dict | None, returns_pct: np.ndarray, replay=None, *, generator="iid", alpha=0.05, seed=0, thr=None
) -> dict:
    checks = []
    if report is not None:
        checks.append(v1_ledger(report, thr))
        checks.append(v3_exposure(report))
    checks.append(v2_model(returns_pct, generator=generator, seed=seed))
    checks.append(v4_coverage(returns_pct, alpha, thr))
    checks.append(v5_regime(returns_pct))
    if replay is not None:
        checks.append(v6_determinism(replay, seed))
    statuses = [c["status"] for c in checks]
    overall = "FAIL" if "FAIL" in statuses else ("PASS" if all(s == "PASS" for s in statuses) else statuses[0])
    return {"suite": "V1-V6", "status": overall, "checks": checks}
