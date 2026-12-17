"""Tests for FR-M1-03 drawdown (AC-03.1..AC-03.3, FINAL 17.2, 18.6)."""

import numpy as np

from mclab.core.drawdown import max_drawdown_abs, max_drawdown_pct


def naive_max_dd_pct(path):
    peak = path[0]
    worst = 0.0
    for value in path:
        if value > peak:
            peak = value
        dd = 1.0 - value / peak
        if dd > worst:
            worst = dd
    return worst


def naive_max_dd_abs(path):
    peak = path[0]
    worst = 0.0
    for value in path:
        if value > peak:
            peak = value
        dd = peak - value
        if dd > worst:
            worst = dd
    return worst


def test_ac_03_1_reference_example_pct():
    equity = np.array([[100.0, 120.0, 90.0, 110.0]])
    assert max_drawdown_pct(equity) == [0.25]


def test_ac_03_1_reference_example_abs():
    equity = np.array([[100.0, 120.0, 90.0, 110.0]])
    assert max_drawdown_abs(equity) == [30.0]


def test_ac_03_2_matches_naive_loop_on_random_paths():
    rng = np.random.default_rng(4242)
    equity = np.concatenate(
        [np.full((1000, 1), 100.0), 100.0 + np.cumsum(rng.normal(0, 1, (1000, 50)), axis=1)],
        axis=1,
    )
    pct = max_drawdown_pct(equity)
    ab = max_drawdown_abs(equity)
    assert pct.shape == (1000,)
    assert ab.shape == (1000,)
    assert (pct >= 0).all()
    assert (ab >= 0).all()
    for i in range(equity.shape[0]):
        assert abs(pct[i] - naive_max_dd_pct(equity[i])) < 1e-12
        assert abs(ab[i] - naive_max_dd_abs(equity[i])) < 1e-12


def test_ac_03_3_equity_touching_or_below_zero_gives_at_least_one():
    equity = np.array(
        [
            [100.0, 50.0, 0.0],  # touches zero
            [100.0, 80.0, -20.0],  # goes below zero
            [100.0, 90.0, 95.0],  # never below
        ]
    )
    dd = max_drawdown_pct(equity)
    assert dd[0] >= 1.0
    assert dd[1] >= 1.0
    assert dd[2] < 1.0
    assert max_drawdown_pct(np.array([[100.0, -100.0]]))[0] >= 1.0
