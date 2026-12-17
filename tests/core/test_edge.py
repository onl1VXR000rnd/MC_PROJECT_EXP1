import numpy as np
import pytest

from mclab.core.edge import edge_dependence, edge_stats, edge_target_mean, headline_policy


def test_ac_13_2_negative_mean_variants_identical():
    x = np.random.default_rng(1).normal(-1.0, 2.0, 100)
    st = edge_stats(x, 3.0, np.random.default_rng(2), n_boot=50)
    assert st["mu_hat"] < 0 and st["mu_shrunk"] == st["mu_hat"]
    vals = [edge_target_mean(st, p) for p in ("retain", "shrink_point", "zero")]
    assert max(vals) - min(vals) < 1e-12


def test_ac_13_3_unknown_policy_raises():
    st = {"mu_hat": 1.0, "mu_shrunk": 0.5}
    with pytest.raises(ValueError):
        edge_target_mean(st, "bogus")


def test_ac_13_4_dependence_boundaries():
    kk = {"zero": 1.0, "shrink_point": 1.5, "retain": 2.0}
    assert [edge_dependence(v, kk) for v in (1.0, 1.2, 2.0, 2.1)] == [
        "NONE",
        "PARTIAL",
        "RETAIN_ONLY",
        "EXCEEDS_ALL",
    ]


def test_headline_auto_switch_for_state_dependent_sizing():
    assert headline_policy("shrink", True) == ("zero", "sizing_state_dependent_auto_switch_to_zero")
    assert headline_policy("shrink", False) == ("shrink", "default")
    assert headline_policy("retain", True) == ("retain", "user_selected")
