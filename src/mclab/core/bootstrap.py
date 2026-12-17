"""Stationary bootstrap, block length, and probability with CI (FINAL 17.3, 17.7, 17.15).

Shuffle and iid bootstrap are intentionally NOT built in M1 (planned for M5).
"""

from __future__ import annotations

import numpy as np
from arch.bootstrap import optimal_block_length


def stationary_bootstrap_paths(
    x: np.ndarray,
    n_paths: int,
    length: int,
    mean_block: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Politis-Romano stationary bootstrap: return array of shape (n_paths, length)."""
    values = np.asarray(x)
    n = len(values)
    if n == 0:
        raise ValueError("stationary_bootstrap_paths: x must not be empty")
    if mean_block <= 0:
        raise ValueError("stationary_bootstrap_paths: mean_block must be > 0")
    p = 1.0 / mean_block
    idx = np.empty((n_paths, length), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n, n_paths)
    restart = rng.random((n_paths, length)) < p
    jumps = rng.integers(0, n, (n_paths, length))
    for t in range(1, length):
        idx[:, t] = np.where(restart[:, t], jumps[:, t], (idx[:, t - 1] + 1) % n)
    return values[idx]


def prob_with_ci(flags: np.ndarray, z: float = 1.96) -> tuple[float, float, float]:
    """Probability plus Wilson score interval (assumes independent paths)."""
    arr = np.asarray(flags, dtype=float)
    n = arr.size
    if n == 0:
        raise ValueError("prob_with_ci: flags must not be empty")
    p = float(arr.mean())
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return p, float(centre - half), float(centre + half)


def auto_block_length(x: np.ndarray) -> float:
    """Politis-White automatic mean block length (stationary bootstrap variant)."""
    obl = optimal_block_length(np.asarray(x))
    value = float(obl["stationary"].iloc[0])
    if not np.isfinite(value):
        return 1.0
    return max(1.0, value)


def block_length_sensitivity(x: np.ndarray, factors: tuple[float, ...] = (0.5, 1.0, 2.0)) -> dict[float, float]:
    """One entry per factor: automatic block length scaled by that factor (floor 1.0)."""
    b = auto_block_length(x)
    return {f: max(1.0, b * f) for f in factors}
