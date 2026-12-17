"""Tests for FR-M1-04 stationary bootstrap, block length, and prob_with_ci (AC-04.1..AC-04.5)."""

import numpy as np
import pytest

from mclab.core.bootstrap import (
    auto_block_length,
    block_length_sensitivity,
    prob_with_ci,
    stationary_bootstrap_paths,
)


def make_data():
    rng = np.random.default_rng(7)
    return rng.normal(0.0, 1.0, 120)


def test_ac_04_1_output_shape():
    x = make_data()
    out = stationary_bootstrap_paths(x, 50, 30, 8, np.random.default_rng(1))
    assert isinstance(out, np.ndarray)
    assert out.shape == (50, 30)


def test_ac_04_2_same_seed_identical_different_seed_differs():
    x = make_data()
    a = stationary_bootstrap_paths(x, 20, 40, 8, np.random.default_rng(11))
    b = stationary_bootstrap_paths(x, 20, 40, 8, np.random.default_rng(11))
    c = stationary_bootstrap_paths(x, 20, 40, 8, np.random.default_rng(12))
    np.testing.assert_array_equal(a, b)
    assert not np.array_equal(a, c)


def test_ac_04_4_bootstrap_values_come_from_original_data():
    x = np.arange(25, dtype=float)
    out = stationary_bootstrap_paths(x, 10, 50, 5, np.random.default_rng(3))
    assert set(np.unique(out)).issubset(set(x.tolist()))


def test_ac_04_3_prob_with_ci_wilson():
    flags = np.array([True, False, True] + [False] * 7)
    p, lo, hi = prob_with_ci(flags)
    assert p == pytest.approx(0.2)
    assert 0.0 <= lo < p < hi <= 1.0


def test_ac_04_5_block_length_sensitivity_one_entry_per_factor():
    x = make_data()
    factors = (0.5, 1.0, 2.0)
    sens = block_length_sensitivity(x, factors=factors)
    assert set(sens.keys()) == set(factors)
    b = auto_block_length(x)
    assert b >= 1.0
    for f in factors:
        assert sens[f] == max(1.0, b * f)


def test_auto_block_length_minimum_one():
    with np.errstate(invalid="ignore", divide="ignore"):
        assert auto_block_length(np.zeros(50)) == 1.0


def test_stationary_bootstrap_rejects_bad_input():
    with pytest.raises(ValueError):
        stationary_bootstrap_paths(np.array([]), 5, 10, 8, np.random.default_rng(1))
    with pytest.raises(ValueError):
        stationary_bootstrap_paths(np.arange(10), 5, 10, 0, np.random.default_rng(1))
    with pytest.raises(ValueError):
        prob_with_ci(np.array([]))
