import itertools

import numpy as np

from mclab.core.bootstrap import stationary_bootstrap_paths
from mclab.core.exposure import exposure_curve, solve_exposure_limit


def _cum(seed=0, n_paths=400, horizon=80):
    rng = np.random.default_rng(seed)
    x = rng.normal(-0.5, 10.0, 60)
    sims = stationary_bootstrap_paths(x, n_paths, horizon, 3.0, rng)
    return np.concatenate([np.zeros((n_paths, 1)), np.cumsum(sims, axis=1)], axis=1)


def test_ac_14_1_curve_non_decreasing_in_k():
    cum = _cum()
    grid = [0.1, 0.25, 0.5, 1.0, 2.0, 4.0]
    curve = exposure_curve(cum, 10_000.0, grid, 5.0)
    ps = [curve[float(k)]["p"] for k in grid]
    assert all(b >= a - 1e-12 for a, b in itertools.pairwise(ps))


def test_ac_14_2_k_star_consistent_with_alpha_boundary():
    cum = _cum(seed=2)
    res = solve_exposure_limit(cum, 10_000.0, 5.0, 0.10)
    assert res["status"] == "OK"
    k = res["k_star"]
    inside = exposure_curve(cum, 10_000.0, [k, k * 1.15], 5.0)
    assert inside[k]["ci95"][1] <= 0.10 + 1e-12
    assert inside[k * 1.15]["ci95"][1] > 0.10


def test_ac_14_3_capped_at_k_hi():
    cum = _cum(seed=3, n_paths=200)
    res = solve_exposure_limit(cum, 1_000_000.0, 50.0, 0.5, k_hi=8.0)
    assert res == {"k_star": 8.0, "status": "CAPPED_AT_K_HI"}


def test_infeasible_at_k_lo():
    cum = -np.abs(_cum(seed=4))
    res = solve_exposure_limit(cum, 1.0, 1.0, 0.0)
    assert res["status"] == "INFEASIBLE_AT_K_LO"
