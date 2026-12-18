"""Model volatilitas Mode P: GARCH, GJR-GARCH, EGARCH, dan FHS lewat `arch` (FINAL 17.4, 17.18).

`ret_pct` selalu log return dalam PERSEN agar optimizer `arch` stabil.
"""

from __future__ import annotations

import numpy as np
from arch import arch_model

VOL_SPECS = {
    "garch": dict(vol="GARCH", p=1, o=0, q=1),  # default baseline
    "gjr": dict(vol="GARCH", p=1, o=1, q=1),  # GJR-GARCH (asimetri)
    "egarch": dict(vol="EGARCH", p=1, o=1, q=1),  # EGARCH
}

DISTS = ("t", "skewt", "normal")
_MIN_FIT_OBS = 20


def _validate_ret_pct(ret_pct: np.ndarray) -> np.ndarray:
    values = np.asarray(ret_pct, dtype=float)
    if values.ndim != 1:
        raise ValueError("ret_pct must be one-dimensional")
    if values.size < _MIN_FIT_OBS:
        raise ValueError(f"ret_pct needs at least {_MIN_FIT_OBS} observations")
    if not np.isfinite(values).all():
        raise ValueError("ret_pct must contain only finite values")
    return values


def fit_vol_model(ret_pct: np.ndarray, model: str = "garch", dist: str = "t"):
    """Fit model volatilitas lewat `arch`; ret_pct = log return dalam PERSEN.

    dist: 't' (default) | 'skewt' | 'normal'. Parameter dan seed optimizer sama dengan
    golden FINAL 17.18 sehingga hasil identik untuk input yang sama.
    """
    if model not in VOL_SPECS:
        raise ValueError(f"unknown model {model!r}; expected one of {tuple(VOL_SPECS)}")
    if dist not in DISTS:
        raise ValueError(f"unknown dist {dist!r}; expected one of {DISTS}")
    values = _validate_ret_pct(ret_pct)
    am = arch_model(values, mean="Constant", dist=dist, **VOL_SPECS[model])
    return am.fit(disp="off")


def fhs_paths_arch(res, horizon: int, n_paths: int, seed: int) -> np.ndarray:
    """FHS lewat `arch`: bootstrap residual terstandarisasi; return (n_paths, horizon), persen."""
    if horizon <= 0 or n_paths <= 0:
        raise ValueError("horizon and n_paths must be positive integers")
    if not isinstance(seed, (int, np.integer)) or isinstance(seed, bool):
        raise ValueError("seed must be an integer")
    f = res.forecast(
        horizon=int(horizon),
        method="bootstrap",
        simulations=int(n_paths),
        random_state=np.random.RandomState(int(seed)),
    )
    return f.simulations.values[-1]


def _persistence(model: str, params: dict[str, float]) -> float:
    alpha = params.get("alpha[1]", 0.0)
    beta = params.get("beta[1]", 0.0)
    gamma = params.get("gamma[1]", 0.0)
    if model == "egarch":
        # EGARCH: log sigma^2 mengikuti AR(1) dengan koefisien beta[1].
        return float(beta)
    if model == "gjr":
        # GJR-GARCH: alpha + beta + gamma/2 (bobot setengah untuk suku leverage).
        return float(alpha + beta + 0.5 * gamma)
    return float(alpha + beta)


def model_risk_diagnostics(ret_pct: np.ndarray, model: str = "garch", dist: str = "t") -> dict:
    """Ringkasan fit model: parameter, persistensi, loglike, AIC/BIC, df (bila ada)."""
    res = fit_vol_model(ret_pct, model=model, dist=dist)
    params = {str(name): float(value) for name, value in res.params.items()}
    numeric = [*params.values(), float(res.loglikelihood), float(res.aic), float(res.bic)]
    if not np.isfinite(numeric).all():
        raise ValueError("volatility model fit returned non-finite estimates")
    df = params.get("nu")
    if df is None:
        df = params.get("eta")
    return {
        "model": model,
        "dist": dist,
        "n_obs": int(res.nobs),
        "params": params,
        "omega": params.get("omega"),
        "alpha": params.get("alpha[1]"),
        "beta": params.get("beta[1]"),
        "gamma": params.get("gamma[1]"),
        "persistence": _persistence(model, params),
        "loglike": float(res.loglikelihood),
        "aic": float(res.aic),
        "bic": float(res.bic),
        "df": df,
    }


def forecast_vol_path(res, horizon: int, simulations: int = 1000, seed: int = 0) -> np.ndarray:
    """Ramalan volatilitas kondisional (standar deviasi) sepanjang horizon, bentuk (horizon,).

    Satuan sama dengan `ret_pct` (persen), yaitu akar dari variance forecast `arch`.
    Memakai forecast analitik bila tersedia (GARCH/GJR). Untuk model yang tidak punya
    forecast analitik multi-langkah (EGARCH horizon > 1), memakai forecast bootstrap
    residual deterministik dengan seed tetap (arch mensyaratkan >100 observasi; bukan
    klaim akurasi).
    """
    if isinstance(horizon, bool) or not isinstance(horizon, (int, np.integer)) or horizon <= 0:
        raise ValueError("horizon must be a positive integer")
    horizon = int(horizon)
    try:
        forecast = res.forecast(horizon=horizon, method="analytic")
    except ValueError as exc:
        if "Analytic forecasts not available" not in str(exc):
            raise
        if isinstance(simulations, bool) or not isinstance(simulations, (int, np.integer)) or simulations <= 0:
            raise ValueError("simulations must be a positive integer") from exc
        try:
            forecast = res.forecast(
                horizon=horizon,
                method="bootstrap",
                simulations=int(simulations),
                random_state=np.random.RandomState(int(seed)),
            )
        except ValueError as boot_exc:
            raise ValueError(
                f"forecast_vol_path: analytic forecast unavailable and bootstrap fallback failed: {boot_exc}"
            ) from boot_exc
    variance = np.asarray(forecast.variance.values[-1], dtype=float)
    if variance.shape != (horizon,):
        raise ValueError(f"unexpected variance forecast shape {variance.shape}")
    if not np.isfinite(variance).all() or (variance < 0).any():
        raise ValueError("volatility forecast returned non-finite or negative variance")
    return np.sqrt(variance)
