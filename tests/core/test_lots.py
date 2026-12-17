import numpy as np

from mclab.core.lots import floor_to_step, k_to_lot, lot_to_k, validate_lot


def test_ac_12_1_validate_lot_below_minimum():
    assert validate_lot(0.005)["ok"] is False
    assert validate_lot(0.005)["errors"] == ["lot_below_minimum_0.01"]


def test_ac_12_2_validate_lot_no_hard_max():
    assert validate_lot(100)["ok"] is True


def test_ac_12_3_floor_to_step():
    assert floor_to_step(0.057) == 0.05


def test_ac_12_4_roundtrip_never_exceeds_k():
    rng = np.random.default_rng(5)
    ks = rng.uniform(0.01, 50, 1000)
    for ref in (0.1, 1.0, 2.5):
        for k in ks:
            assert lot_to_k(k_to_lot(float(k), ref), ref) <= float(k) + 1e-12
