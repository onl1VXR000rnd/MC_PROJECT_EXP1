"""Drawdown primitives (FINAL 17.2, FR-M1-03).

equity: array-like of shape (n_paths, T+1); column 0 is the starting capital.
Both functions return one value per path and are always >= 0.
"""

from __future__ import annotations

import numpy as np


def max_drawdown_pct(equity: np.ndarray) -> np.ndarray:
    """Maximum drawdown as a fraction of the running peak (0.2 = 20%).

    Values >= 1 mean equity touched or fell below zero (FINAL 18.6).
    """
    eq = np.atleast_2d(np.asarray(equity, dtype=float))
    peak = np.maximum.accumulate(eq, axis=1)
    return (1.0 - eq / peak).max(axis=1)


def max_drawdown_abs(equity: np.ndarray) -> np.ndarray:
    """Maximum drawdown in additive P&L units (same unit as equity)."""
    eq = np.atleast_2d(np.asarray(equity, dtype=float))
    peak = np.maximum.accumulate(eq, axis=1)
    return (peak - eq).max(axis=1)
