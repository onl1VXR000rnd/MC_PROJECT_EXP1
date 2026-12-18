"""Tes analisis ekor EVT (GPD POT, FINAL 10.2 / 17.5): fit, skenario, determinisme, data kurang."""

import numpy as np
import pytest

from mclab.core import tails


def make_returns(n=400, seed=123):
    rng = np.random.default_rng(seed)
    return 0.5 * rng.standard_t(4, n)


def test_fit_gpd_tail_threshold_excesses_and_determinism():
    returns = make_returns()
    losses = -returns
    fit = tails.fit_gpd_tail(losses, threshold_quantile=0.9)
    threshold = float(np.quantile(losses, 0.9))
    assert fit["threshold"] == threshold
    assert fit["threshold_quantile"] == 0.9
    assert fit["n_obs"] == len(losses)
    assert fit["n_excesses"] == int((losses > threshold).sum())
    assert fit["n_excesses"] >= tails.MIN_EXCESSES
    assert fit["loc"] == 0.0
    assert np.isfinite(fit["shape"]) and fit["shape"] == fit["xi"]
    assert np.isfinite(fit["scale"]) and fit["scale"] > 0.0
    assert tails.fit_gpd_tail(losses, threshold_quantile=0.9) == fit


def test_fit_gpd_tail_custom_quantile_and_min_excesses():
    losses = -make_returns()
    fit = tails.fit_gpd_tail(losses, threshold_quantile=0.8, min_excesses=5)
    assert fit["threshold"] == float(np.quantile(losses, 0.8))
    assert fit["n_excesses"] >= 5
    assert fit["threshold_quantile"] == 0.8


def test_fit_gpd_tail_accepts_small_sample_with_enough_excesses():
    fit = tails.fit_gpd_tail(-make_returns(50, seed=9))
    assert fit["n_obs"] == 50
    assert fit["n_excesses"] >= tails.MIN_EXCESSES
    assert np.isfinite(fit["shape"]) and fit["scale"] > 0.0


def test_fit_gpd_tail_rejects_insufficient_or_bad_data():
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(np.array([]))
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(np.array([1.0, np.nan, 2.0]))
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(np.ones((10, 10)))
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(np.arange(20.0), threshold_quantile=0.9)
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(-make_returns(), threshold_quantile=0.0)
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(-make_returns(), threshold_quantile=1.0)
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(-make_returns(), min_excesses=0)
    with pytest.raises(ValueError):
        tails.fit_gpd_tail(np.ones(200))


def test_tail_risk_scenarios_values_and_monotonicity():
    returns = make_returns()
    scenarios = tails.tail_risk_scenarios(returns)
    assert set(scenarios) == {0.95, 0.99, 0.999}
    losses = []
    fit = tails.fit_gpd_tail(-returns, threshold_quantile=0.9)
    for q, entry in scenarios.items():
        assert entry["quantile"] == q
        assert entry["exceedance_probability"] == pytest.approx(1.0 - q)
        assert entry["return_scenario"] == pytest.approx(-entry["loss"])
        assert np.isfinite(entry["loss"]) and entry["loss"] > 0.0
        es = entry["expected_shortfall_loss"]
        if fit["shape"] < 1.0:
            assert es is not None and es > entry["loss"]
        else:
            assert es is None
        losses.append(entry["loss"])
    assert losses[0] <= losses[1] <= losses[2]


def test_tail_risk_scenarios_deterministic_and_custom_quantiles():
    returns = make_returns()
    first = tails.tail_risk_scenarios(returns, quantiles=(0.92, 0.98))
    second = tails.tail_risk_scenarios(returns, quantiles=(0.92, 0.98))
    assert first == second
    assert set(first) == {0.92, 0.98}
    custom = tails.tail_risk_scenarios(returns, quantiles=(0.95,), threshold_quantile=0.8, min_excesses=5)
    assert custom[0.95]["loss"] > 0.0


def test_tail_risk_scenarios_rejects_bad_inputs():
    returns = make_returns()
    with pytest.raises(ValueError):
        tails.tail_risk_scenarios(np.array([]))
    with pytest.raises(ValueError):
        tails.tail_risk_scenarios(np.array([0.1, np.nan]))
    with pytest.raises(ValueError):
        tails.tail_risk_scenarios(returns, quantiles=())
    with pytest.raises(ValueError):
        tails.tail_risk_scenarios(returns, quantiles=(0.5,))
    with pytest.raises(ValueError):
        tails.tail_risk_scenarios(returns, quantiles=(1.0,))
    with pytest.raises(ValueError):
        tails.tail_risk_scenarios(np.arange(20.0))


def test_extreme_scenarios_shape_order_and_determinism():
    returns = make_returns()
    out = tails.extreme_scenarios(returns, n_scenarios=4, seed=7)
    assert isinstance(out, np.ndarray)
    assert out.shape == (5,)
    assert np.isfinite(out).all()
    assert np.all(np.diff(out) >= 0.0)
    assert out[0] == pytest.approx(float(returns.min()))
    again = tails.extreme_scenarios(returns, n_scenarios=4, seed=7)
    np.testing.assert_array_equal(out, again)
    other = tails.extreme_scenarios(returns, n_scenarios=4, seed=8)
    assert not np.array_equal(out, other)
    without_worst = tails.extreme_scenarios(returns, n_scenarios=4, seed=7, include_historical_worst=False)
    assert without_worst.shape == (4,)
    np.testing.assert_array_equal(without_worst, out[1:])


def test_extreme_scenarios_rejects_bad_inputs():
    returns = make_returns()
    with pytest.raises(ValueError):
        tails.extreme_scenarios(returns, n_scenarios=0)
    with pytest.raises(ValueError):
        tails.extreme_scenarios(np.array([]))
    with pytest.raises(ValueError):
        tails.extreme_scenarios(np.arange(20.0))
    with pytest.raises(ValueError):
        tails.extreme_scenarios(np.array([0.1, np.inf, -0.2]))
