"""Tes model volatilitas Mode P (FINAL 17.4, 17.18): port golden, diagnostics, forecast."""

import importlib.util
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from mclab.core import volmodels as vm


def _load_golden(filename):
    path = Path(__file__).resolve().parents[1] / "golden" / filename
    spec = importlib.util.spec_from_file_location(f"golden_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GOLDEN = _load_golden("snip_final.py")


@lru_cache(maxsize=1)
def make_ret_pct():
    rng = np.random.default_rng(5)
    n = 160
    z = rng.standard_t(6, n) / np.sqrt(6.0 / 4.0)
    out = np.empty(n)
    variance = 1.0
    for t in range(n):
        eps = np.sqrt(variance) * z[t]
        out[t] = 0.02 + eps
        variance = 0.05 + 0.08 * eps * eps + 0.88 * variance
    return out


@lru_cache(maxsize=8)
def cached_fit(model, dist="t"):
    return vm.fit_vol_model(make_ret_pct(), model=model, dist=dist)


def test_vol_specs_match_golden():
    assert vm.VOL_SPECS == GOLDEN.VOL_SPECS
    assert set(vm.VOL_SPECS) == {"garch", "gjr", "egarch"}


def test_fit_vol_model_matches_golden():
    ret_pct = make_ret_pct()
    ours = cached_fit("garch", "t")
    golden = GOLDEN.fit_vol_model(ret_pct, model="garch", dist="t")
    np.testing.assert_allclose(ours.params.values, golden.params.values, rtol=0, atol=1e-12)
    assert list(ours.params.index) == list(golden.params.index)
    assert ours.loglikelihood == pytest.approx(golden.loglikelihood, abs=1e-10)
    assert ours.aic == pytest.approx(golden.aic, abs=1e-10)
    assert ours.bic == pytest.approx(golden.bic, abs=1e-10)


@pytest.mark.parametrize("model", ["garch", "gjr", "egarch"])
def test_fit_vol_model_accepts_each_spec(model):
    res = cached_fit(model, "t")
    expected_index = {
        "garch": ["mu", "omega", "alpha[1]", "beta[1]", "nu"],
        "gjr": ["mu", "omega", "alpha[1]", "gamma[1]", "beta[1]", "nu"],
        "egarch": ["mu", "omega", "alpha[1]", "gamma[1]", "beta[1]", "nu"],
    }[model]
    assert list(res.params.index) == expected_index
    assert np.isfinite(res.params.values).all()


def test_fhs_paths_arch_matches_golden_shape_and_seed():
    fitted = cached_fit("garch", "t")
    ours = vm.fhs_paths_arch(fitted, horizon=5, n_paths=8, seed=123)
    golden = GOLDEN.fhs_paths_arch(fitted, horizon=5, n_paths=8, seed=123)
    np.testing.assert_allclose(ours, golden, rtol=0, atol=1e-12)
    assert ours.shape == (8, 5)
    assert np.isfinite(ours).all()
    again = vm.fhs_paths_arch(fitted, horizon=5, n_paths=8, seed=123)
    np.testing.assert_array_equal(ours, again)
    other = vm.fhs_paths_arch(fitted, horizon=5, n_paths=8, seed=124)
    assert not np.array_equal(ours, other)
    assert np.abs(ours).max() < 100.0


def test_fhs_paths_arch_rejects_bad_inputs():
    fitted = cached_fit("garch", "t")
    with pytest.raises(ValueError):
        vm.fhs_paths_arch(fitted, horizon=0, n_paths=4, seed=1)
    with pytest.raises(ValueError):
        vm.fhs_paths_arch(fitted, horizon=3, n_paths=0, seed=1)
    with pytest.raises(ValueError):
        vm.fhs_paths_arch(fitted, horizon=3, n_paths=4, seed="1")


def test_model_risk_diagnostics_summary_and_persistence():
    ret_pct = make_ret_pct()
    for model in ("garch", "gjr", "egarch"):
        diag = vm.model_risk_diagnostics(ret_pct, model=model, dist="t")
        res = cached_fit(model, "t")
        assert diag["model"] == model
        assert diag["dist"] == "t"
        assert diag["n_obs"] == len(ret_pct)
        assert diag["loglike"] == pytest.approx(res.loglikelihood)
        assert diag["aic"] == pytest.approx(res.aic)
        assert diag["bic"] == pytest.approx(res.bic)
        assert diag["df"] == pytest.approx(res.params["nu"])
        assert diag["omega"] == pytest.approx(res.params["omega"])
        assert diag["alpha"] == pytest.approx(res.params["alpha[1]"])
        assert diag["beta"] == pytest.approx(res.params["beta[1]"])
        assert np.isfinite(diag["persistence"])
        if model == "garch":
            assert diag["gamma"] is None
            assert diag["persistence"] == pytest.approx(diag["alpha"] + diag["beta"])
        elif model == "gjr":
            assert diag["gamma"] == pytest.approx(res.params["gamma[1]"])
            expected = diag["alpha"] + diag["beta"] + 0.5 * diag["gamma"]
            assert diag["persistence"] == pytest.approx(expected)
        else:
            assert diag["gamma"] == pytest.approx(res.params["gamma[1]"])
            assert diag["persistence"] == pytest.approx(diag["beta"])
        json.dumps(diag)


def test_model_risk_diagnostics_normal_has_no_df():
    diag = vm.model_risk_diagnostics(make_ret_pct(), model="garch", dist="normal")
    assert diag["df"] is None
    assert "nu" not in diag["params"]


def test_forecast_vol_path_garch_matches_analytic_and_is_deterministic():
    fitted = cached_fit("garch", "t")
    path = vm.forecast_vol_path(fitted, horizon=6)
    expected = np.sqrt(fitted.forecast(horizon=6).variance.values[-1])
    np.testing.assert_allclose(path, expected, rtol=0, atol=1e-12)
    assert path.shape == (6,)
    assert np.isfinite(path).all() and (path > 0).all()
    again = vm.forecast_vol_path(fitted, horizon=6)
    np.testing.assert_array_equal(path, again)


def test_forecast_vol_path_egarch_multistep_fallback():
    fitted = cached_fit("egarch", "t")
    path = vm.forecast_vol_path(fitted, horizon=5)
    assert path.shape == (5,)
    assert np.isfinite(path).all() and (path > 0).all()
    again = vm.forecast_vol_path(fitted, horizon=5)
    np.testing.assert_array_equal(path, again)


def test_forecast_vol_path_rejects_bad_horizon():
    fitted = cached_fit("garch", "t")
    for bad in (0, -3, 1.5, True):
        with pytest.raises(ValueError):
            vm.forecast_vol_path(fitted, bad)


def test_fit_vol_model_rejects_bad_inputs():
    ret_pct = make_ret_pct()
    with pytest.raises(ValueError):
        vm.fit_vol_model(ret_pct, model="heston")
    with pytest.raises(ValueError):
        vm.fit_vol_model(ret_pct, dist="laplace")
    with pytest.raises(ValueError):
        vm.fit_vol_model(np.array([0.1, -0.2, 0.3]))
    with pytest.raises(ValueError):
        vm.fit_vol_model(np.array([]))
    bad = ret_pct.copy()
    bad[3] = np.nan
    with pytest.raises(ValueError):
        vm.fit_vol_model(bad)
    with pytest.raises(ValueError):
        vm.fit_vol_model(np.ones((40, 2)))
