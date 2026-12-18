"""Analisis ekor EVT sederhana dengan GPD (Peaks-Over-Threshold) untuk Mode P (FINAL 10.2, 17.5).

Semua hasil adalah estimasi berbasis model dengan ketidakpastian; tidak ada klaim akurasi.
Data yang terlalu sedikit ditolak dengan ValueError (tidak mengarang angka).
"""

from __future__ import annotations

import numpy as np
from scipy.stats import genpareto

MIN_EXCESSES = 5


def _series_1d(values: np.ndarray, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    if arr.size == 0:
        raise ValueError(f"{name} must not be empty")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _positive_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be a positive integer")
    out = int(value)
    if out <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return out


def fit_gpd_tail(
    losses: np.ndarray,
    threshold_quantile: float = 0.9,
    min_excesses: int = MIN_EXCESSES,
) -> dict:
    """Fit GPD (MLE, loc=0) pada eksedan di atas kuantil threshold dari `losses`.

    `losses` adalah besaran kerugian (skala apa pun, konsisten dengan pemanggil).
    Return dict berisi threshold, jumlah observasi/eksedan, shape (xi), dan scale.
    """
    values = _series_1d(losses, "losses")
    if not np.isfinite(threshold_quantile) or not 0.0 < threshold_quantile < 1.0:
        raise ValueError("threshold_quantile must be in (0, 1)")
    min_excesses = _positive_int(min_excesses, "min_excesses")
    threshold = float(np.quantile(values, threshold_quantile))
    excesses = values[values > threshold] - threshold
    if excesses.size < min_excesses:
        raise ValueError(f"fit_gpd_tail: need at least {min_excesses} excesses above threshold, got {excesses.size}")
    try:
        shape, loc, scale = genpareto.fit(excesses, floc=0.0)
    except Exception as exc:
        raise ValueError(f"fit_gpd_tail: GPD fit failed: {exc}") from exc
    shape, loc, scale = float(shape), float(loc), float(scale)
    if not np.isfinite([shape, loc, scale]).all() or scale <= 0.0:
        raise ValueError("fit_gpd_tail: GPD fit returned non-finite or non-positive parameters")
    return {
        "threshold": threshold,
        "threshold_quantile": float(threshold_quantile),
        "n_obs": int(values.size),
        "n_excesses": int(excesses.size),
        "shape": shape,
        "xi": shape,
        "loc": loc,
        "scale": scale,
    }


def _gpd_quantile_loss(fit: dict, q: float) -> float:
    if not 0.0 < q < 1.0:
        raise ValueError("quantile must be in (0, 1)")
    if q <= fit["threshold_quantile"]:
        raise ValueError("quantile must be greater than threshold_quantile")
    threshold = fit["threshold"]
    scale = fit["scale"]
    shape = fit["shape"]
    p_exceed = fit["n_excesses"] / fit["n_obs"]
    ratio = (1.0 - q) / p_exceed
    excess = -scale * np.log(ratio) if abs(shape) < 1e-12 else (scale / shape) * (ratio ** (-shape) - 1.0)
    if not np.isfinite(excess) or excess < 0.0:
        raise ValueError("GPD tail extrapolation did not yield a valid positive excess")
    return float(threshold + excess)


def _expected_shortfall_loss(fit: dict, var_loss: float) -> float | None:
    shape = fit["shape"]
    if shape >= 1.0:
        return None
    scale = fit["scale"]
    threshold = fit["threshold"]
    return float(var_loss + (scale + shape * (var_loss - threshold)) / (1.0 - shape))


def tail_risk_scenarios(
    returns: np.ndarray,
    quantiles: tuple[float, ...] = (0.95, 0.99, 0.999),
    threshold_quantile: float = 0.9,
    min_excesses: int = MIN_EXCESSES,
) -> dict[float, dict]:
    """Skenario tail (loss dan return) untuk tiap confidence level `quantiles`.

    `returns`: deret return 1D (mis. log return persen). Loss = -returns. Threshold GPD
    diambil pada kuantil `threshold_quantile` distribusi loss; tiap `q` harus > threshold.
    Expected shortfall bernilai None bila shape >= 1 (rata-rata ekor tidak terhingga).
    Hasil adalah estimasi POT-GPD, bukan jaminan/klaim akurasi.
    """
    values = _series_1d(returns, "returns")
    if len(quantiles) == 0:
        raise ValueError("quantiles must not be empty")
    qs = []
    for q in quantiles:
        qf = float(q)
        if not np.isfinite(qf) or not 0.0 < qf < 1.0:
            raise ValueError("every quantile must be in (0, 1)")
        if qf <= threshold_quantile:
            raise ValueError("every quantile must be greater than threshold_quantile")
        qs.append(qf)
    losses = -values
    fit = fit_gpd_tail(losses, threshold_quantile=threshold_quantile, min_excesses=min_excesses)
    out: dict[float, dict] = {}
    for q in qs:
        var_loss = _gpd_quantile_loss(fit, q)
        out[q] = {
            "quantile": q,
            "exceedance_probability": float(1.0 - q),
            "loss": var_loss,
            "return_scenario": float(-var_loss),
            "expected_shortfall_loss": _expected_shortfall_loss(fit, var_loss),
        }
    return out


def extreme_scenarios(
    returns: np.ndarray,
    n_scenarios: int = 5,
    threshold_quantile: float = 0.9,
    min_excesses: int = MIN_EXCESSES,
    seed: int = 0,
    include_historical_worst: bool = True,
) -> np.ndarray:
    """Sampel skenario return ekstrem dari ekor kiri GPD yang ditambah kerugian historis terburuk.

    Deterministik untuk `seed` yang sama (RNG lokal, tanpa state global). Urutan menaik
    (paling negatif lebih dulu). Ini sampel berbasis model, bukan prediksi.
    """
    values = _series_1d(returns, "returns")
    n_scenarios = _positive_int(n_scenarios, "n_scenarios")
    losses = -values
    fit = fit_gpd_tail(losses, threshold_quantile=threshold_quantile, min_excesses=min_excesses)
    rng = np.random.default_rng(seed)
    excess_draws = genpareto.rvs(
        fit["shape"],
        loc=0.0,
        scale=fit["scale"],
        size=n_scenarios,
        random_state=rng,
    )
    scenario_losses = fit["threshold"] + np.asarray(excess_draws, dtype=float)
    scenario_returns = -scenario_losses
    if include_historical_worst:
        scenario_returns = np.concatenate([scenario_returns, [float(values.min())]])
    if not np.isfinite(scenario_returns).all():
        raise ValueError("extreme_scenarios: sampled non-finite scenarios")
    return np.sort(scenario_returns)
