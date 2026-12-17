import numpy as np

from mclab.data.ledger import homogeneity_diagnostics, sufficiency_tier


def test_ac_08_1_uncalibrated_when_no_thresholds():
    assert sufficiency_tier(500, 200, None) == "UNCALIBRATED"


def test_ac_08_2_all_tiers_with_test_thresholds():
    thr = {
        "reject_below": {"positions": 30, "buckets": 20},
        "normal_from": {"positions": 100, "buckets": 60},
    }
    assert sufficiency_tier(29, 100, thr) == "REJECT"
    assert sufficiency_tier(100, 19, thr) == "REJECT"
    assert sufficiency_tier(50, 30, thr) == "LOW_CONFIDENCE"
    assert sufficiency_tier(100, 59, thr) == "LOW_CONFIDENCE"
    assert sufficiency_tier(100, 60, thr) == "NORMAL"


def test_ac_08_3_homogeneity_identical_vs_far():
    rng = np.random.default_rng(11)
    a = rng.normal(0, 1, 400)
    same = homogeneity_diagnostics({"a": a, "b": a.copy()})
    assert same["warning"] is False
    far = homogeneity_diagnostics({"a": a, "b": rng.normal(8, 1, 400)})
    assert far["warning"] is True
    assert len(far["pairs"]) == 1
    assert "ks_stat" in far["pairs"][0] and "p_value" in far["pairs"][0]
