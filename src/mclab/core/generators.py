"""Generator jalur return untuk Mode P (FINAL 17.3, 17.18).

Semua generator deterministik untuk seed yang sama, tanpa state global, dan menerima
`np.random.Generator` secara eksplisit sehingga aman untuk multiproses `spawn`.
"""

from __future__ import annotations

import numpy as np

from mclab.core.bootstrap import (
    auto_block_length as _auto_block_length,
)
from mclab.core.bootstrap import (
    block_length_sensitivity as _block_length_sensitivity,
)
from mclab.core.bootstrap import (
    stationary_bootstrap_paths as _stationary_bootstrap_paths,
)

MODELS = ("shuffle", "iid", "stationary_bootstrap", "fhs")


def _check_rng(rng: np.random.Generator) -> np.random.Generator:
    if not isinstance(rng, np.random.Generator):
        raise TypeError("rng must be a numpy.random.Generator")
    return rng


def _positive_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be a positive integer")
    out = int(value)
    if out <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return out


def _series_1d(x: np.ndarray, name: str = "x") -> np.ndarray:
    values = np.asarray(x, dtype=float)
    if values.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    if values.size == 0:
        raise ValueError(f"{name} must not be empty")
    if not np.isfinite(values).all():
        raise ValueError(f"{name} must contain only finite values")
    return values


def stationary_bootstrap_paths(
    x: np.ndarray,
    n_paths: int,
    length: int,
    mean_block: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Stationary bootstrap (Politis-Romano); bentuk (n_paths, length).

    Port semantik dari FINAL 17.3 / golden: urutan pemanggilan RNG sama sehingga
    hasil identik untuk seed yang sama.
    """
    values = _series_1d(x)
    n_paths = _positive_int(n_paths, "n_paths")
    length = _positive_int(length, "length")
    _check_rng(rng)
    if not np.isfinite(mean_block) or mean_block <= 0:
        raise ValueError("mean_block must be > 0")
    return _stationary_bootstrap_paths(values, n_paths, length, float(mean_block), rng)


def auto_block_length(x: np.ndarray) -> float:
    """Panjang blok rata-rata otomatis (Politis-White, varian stationary bootstrap)."""
    values = _series_1d(x)
    return _auto_block_length(values)


def block_length_sensitivity(
    x: np.ndarray,
    factors: tuple[float, ...] = (0.5, 1.0, 2.0),
) -> dict[float, float]:
    """Panjang blok otomatis diskalakan tiap faktor (lantai 1.0)."""
    values = _series_1d(x)
    if len(factors) == 0:
        raise ValueError("factors must not be empty")
    for f in factors:
        if not np.isfinite(f) or f <= 0:
            raise ValueError("factors must be finite and > 0")
    return _block_length_sensitivity(values, factors=tuple(factors))


def shuffle_paths(x: np.ndarray, n_paths: int, rng: np.random.Generator) -> np.ndarray:
    """Acak urutan seluruh observasi per path tanpa penggantian; bentuk (n_paths, len(x))."""
    values = _series_1d(x)
    n_paths = _positive_int(n_paths, "n_paths")
    _check_rng(rng)
    return rng.permuted(np.tile(values, (n_paths, 1)), axis=1)


def iid_paths(x: np.ndarray, n_paths: int, rng: np.random.Generator) -> np.ndarray:
    """Bootstrap i.i.d. dengan penggantian; bentuk (n_paths, len(x))."""
    values = _series_1d(x)
    n_paths = _positive_int(n_paths, "n_paths")
    _check_rng(rng)
    return rng.choice(values, size=(n_paths, len(values)), replace=True)


def simulate_paths(
    model: str,
    x: np.ndarray,
    n_paths: int,
    horizon: int,
    rng: np.random.Generator,
    mean_block: float | None = None,
) -> np.ndarray:
    """Pilih generator berdasarkan nama model; return berbentuk (n_paths, horizon).

    model:
      - "shuffle": permutasi tanpa penggantian per blok sepanjang len(x); bila
        horizon == len(x) identik dengan shuffle golden.
      - "iid": resampling i.i.d. dengan penggantian.
      - "stationary_bootstrap": blok stasioner; mean_block default = auto_block_length(x).
      - "fhs": Filtered Historical Simulation lewat `arch`. `x` boleh berupa deret
        return (persen) yang akan difit GARCH(1,1)-t, atau hasil fit `fit_vol_model`.
        Seed untuk `arch` diturunkan nilainya dari `rng` secara deterministik.
    """
    if model not in MODELS:
        raise ValueError(f"unknown model {model!r}; expected one of {MODELS}")
    n_paths = _positive_int(n_paths, "n_paths")
    horizon = _positive_int(horizon, "horizon")
    _check_rng(rng)

    if model == "fhs":
        if hasattr(x, "forecast") and hasattr(x, "params"):
            fitted = x
        else:
            from mclab.core.volmodels import fit_vol_model

            fitted = fit_vol_model(_series_1d(x), model="garch", dist="t")
        from mclab.core.volmodels import fhs_paths_arch

        seed = int(rng.integers(0, 2**32 - 1))
        return fhs_paths_arch(fitted, horizon, n_paths, seed)

    values = _series_1d(x)
    if model == "iid":
        return rng.choice(values, size=(n_paths, horizon), replace=True)
    if model == "shuffle":
        n = len(values)
        if horizon <= n:
            tiled = np.tile(values, (n_paths, 1))
            return rng.permuted(tiled, axis=1)[:, :horizon]
        blocks = []
        for _ in range(int(np.ceil(horizon / n))):
            blocks.append(rng.permuted(np.tile(values, (n_paths, 1)), axis=1))
        return np.concatenate(blocks, axis=1)[:, :horizon]

    if mean_block is None:
        mean_block = auto_block_length(values)
    return stationary_bootstrap_paths(values, n_paths, horizon, mean_block, rng)
