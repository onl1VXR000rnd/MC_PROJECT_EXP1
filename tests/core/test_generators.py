"""Tes generator Mode P (FINAL 17.3, 17.18): determinisme, kesetaraan golden, validasi input."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

from mclab.core import generators as gen
from mclab.core.volmodels import fhs_paths_arch, fit_vol_model


def _load_golden(filename):
    path = Path(__file__).resolve().parents[1] / "golden" / filename
    spec = importlib.util.spec_from_file_location(f"golden_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GOLDEN = _load_golden("snip_final.py")


def make_returns(n=140, seed=7):
    rng = np.random.default_rng(seed)
    return rng.standard_t(5, n)


def test_stationary_bootstrap_matches_golden_and_is_deterministic():
    x = make_returns()
    ours = gen.stationary_bootstrap_paths(x, 12, 25, 4.0, np.random.default_rng(99))
    golden = GOLDEN.stationary_bootstrap_paths(x, 12, 25, 4.0, np.random.default_rng(99))
    np.testing.assert_array_equal(ours, golden)
    again = gen.stationary_bootstrap_paths(x, 12, 25, 4.0, np.random.default_rng(99))
    np.testing.assert_array_equal(ours, again)
    assert ours.shape == (12, 25)
    assert set(np.unique(ours)).issubset(set(x.tolist()))


def test_auto_block_length_and_sensitivity_match_golden():
    x = make_returns()
    assert gen.auto_block_length(x) == GOLDEN.auto_block_length(x)
    sens = gen.block_length_sensitivity(x)
    golden_sens = GOLDEN.block_length_sensitivity(x)
    assert sens == golden_sens
    assert set(sens) == {0.5, 1.0, 2.0}
    b = gen.auto_block_length(x)
    for factor, value in sens.items():
        assert value == max(1.0, b * factor)
    assert gen.block_length_sensitivity(x, factors=(0.25, 3.0)) == {
        0.25: max(1.0, b * 0.25),
        3.0: max(1.0, b * 3.0),
    }
    with np.errstate(invalid="ignore", divide="ignore"):
        assert gen.auto_block_length(np.zeros(50)) == 1.0


def test_shuffle_paths_shape_values_and_golden_formula():
    x = make_returns()
    got = gen.shuffle_paths(x, 7, np.random.default_rng(5))
    expected = np.random.default_rng(5).permuted(np.tile(x, (7, 1)), axis=1)
    np.testing.assert_array_equal(got, expected)
    assert got.shape == (7, len(x))
    for row in got:
        np.testing.assert_array_equal(np.sort(row), np.sort(x))
    again = gen.shuffle_paths(x, 7, np.random.default_rng(5))
    np.testing.assert_array_equal(got, again)
    other = gen.shuffle_paths(x, 7, np.random.default_rng(6))
    assert not np.array_equal(got, other)


def test_iid_paths_shape_values_and_golden_formula():
    x = make_returns()
    got = gen.iid_paths(x, 9, np.random.default_rng(21))
    expected = np.random.default_rng(21).choice(x, size=(9, len(x)), replace=True)
    np.testing.assert_array_equal(got, expected)
    assert got.shape == (9, len(x))
    assert set(np.unique(got)).issubset(set(x.tolist()))
    again = gen.iid_paths(x, 9, np.random.default_rng(21))
    np.testing.assert_array_equal(got, again)
    assert not np.array_equal(got, gen.iid_paths(x, 9, np.random.default_rng(22)))


def test_simulate_paths_shuffle_and_iid_respect_horizon():
    x = make_returns()
    n = len(x)
    sh = gen.simulate_paths("shuffle", x, 5, n, np.random.default_rng(3))
    np.testing.assert_array_equal(sh, gen.shuffle_paths(x, 5, np.random.default_rng(3)))
    short = gen.simulate_paths("shuffle", x, 5, 10, np.random.default_rng(4))
    assert short.shape == (5, 10)
    assert set(np.unique(short)).issubset(set(x.tolist()))
    long = gen.simulate_paths("shuffle", x, 5, n + 15, np.random.default_rng(4))
    assert long.shape == (5, n + 15)
    iid = gen.simulate_paths("iid", x, 6, n, np.random.default_rng(8))
    np.testing.assert_array_equal(iid, gen.iid_paths(x, 6, np.random.default_rng(8)))
    assert gen.simulate_paths("iid", x, 6, 13, np.random.default_rng(8)).shape == (6, 13)


def test_simulate_paths_stationary_bootstrap_and_determinism():
    x = make_returns()
    block = gen.auto_block_length(x)
    got = gen.simulate_paths("stationary_bootstrap", x, 4, 30, np.random.default_rng(13))
    expected = gen.stationary_bootstrap_paths(x, 4, 30, block, np.random.default_rng(13))
    np.testing.assert_array_equal(got, expected)
    explicit = gen.simulate_paths("stationary_bootstrap", x, 4, 30, np.random.default_rng(13), mean_block=3.0)
    direct = gen.stationary_bootstrap_paths(x, 4, 30, 3.0, np.random.default_rng(13))
    np.testing.assert_array_equal(explicit, direct)
    again = gen.simulate_paths("stationary_bootstrap", x, 4, 30, np.random.default_rng(13))
    np.testing.assert_array_equal(got, again)


def test_simulate_paths_fhs_uses_fitted_model_and_is_deterministic():
    ret_pct = make_returns(140, seed=11)
    fitted = fit_vol_model(ret_pct, model="garch", dist="t")
    got = gen.simulate_paths("fhs", fitted, 6, 5, np.random.default_rng(17))
    seed = np.random.default_rng(17).integers(0, 2**32 - 1)
    expected = fhs_paths_arch(fitted, 5, 6, int(seed))
    np.testing.assert_array_equal(got, expected)
    assert got.shape == (6, 5)
    assert np.isfinite(got).all()
    again = gen.simulate_paths("fhs", fitted, 6, 5, np.random.default_rng(17))
    np.testing.assert_array_equal(got, again)
    raw = gen.simulate_paths("fhs", ret_pct, 4, 3, np.random.default_rng(19))
    raw_again = gen.simulate_paths("fhs", ret_pct, 4, 3, np.random.default_rng(19))
    np.testing.assert_array_equal(raw, raw_again)
    assert raw.shape == (4, 3)


def test_generators_do_not_depend_on_global_numpy_rng_state():
    x = make_returns()
    np.random.seed(1)
    first = gen.simulate_paths("stationary_bootstrap", x, 3, 12, np.random.default_rng(42))
    np.random.seed(2)
    second = gen.simulate_paths("stationary_bootstrap", x, 3, 12, np.random.default_rng(42))
    np.testing.assert_array_equal(first, second)


def test_generators_reject_bad_inputs():
    x = make_returns(30)
    rng = np.random.default_rng(1)
    for bad in (np.array([]), np.array([1.0, np.nan]), np.ones((3, 3))):
        with pytest.raises(ValueError):
            gen.stationary_bootstrap_paths(bad, 2, 5, 2.0, rng)
        with pytest.raises(ValueError):
            gen.shuffle_paths(bad, 2, rng)
        with pytest.raises(ValueError):
            gen.iid_paths(bad, 2, rng)
        with pytest.raises(ValueError):
            gen.simulate_paths("iid", bad, 2, 5, rng)
    with pytest.raises(ValueError):
        gen.stationary_bootstrap_paths(x, 0, 5, 2.0, rng)
    with pytest.raises(ValueError):
        gen.stationary_bootstrap_paths(x, 2, 0, 2.0, rng)
    with pytest.raises(ValueError):
        gen.stationary_bootstrap_paths(x, 2, 5, 0.0, rng)
    with pytest.raises(ValueError):
        gen.simulate_paths("unknown", x, 2, 5, rng)
    with pytest.raises(ValueError):
        gen.simulate_paths("iid", x, 2, 0, rng)
    with pytest.raises(ValueError):
        gen.block_length_sensitivity(x, factors=())
    with pytest.raises(ValueError):
        gen.block_length_sensitivity(x, factors=(0.0,))
    with pytest.raises(TypeError):
        gen.shuffle_paths(x, 2, np.random.RandomState(1))
