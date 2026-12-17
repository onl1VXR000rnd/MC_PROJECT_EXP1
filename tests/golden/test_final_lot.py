from mclab.core.lots import floor_to_step, k_to_lot, lot_to_k, validate_lot


def test_final_lot():
    # ---------------- 4. lot ----------------
    assert floor_to_step(1.439, 0.01) == 1.43 and floor_to_step(0.07, 0.01) == 0.07 and floor_to_step(0.29, 0.01) == 0.29
    assert k_to_lot(1.43, 1.0) == 1.43 and k_to_lot(1.43, 0.1) == 0.14 and k_to_lot(0.004, 1.0) == 0.0
    assert lot_to_k(0.5, 0.1) == 5.0
    v = validate_lot(100)
    assert v["ok"] and v["warnings"] == ["large_lot"], v
    assert validate_lot(1_000_000)["ok"], "tidak boleh ada batas atas"
    assert validate_lot(0.01) == {"ok": True, "lot": 0.01, "errors": [], "warnings": []}
    assert validate_lot(0.07)["warnings"] == []
    assert validate_lot(0.009)["errors"] == ["lot_below_minimum_0.01"] and not validate_lot(0.009)["ok"]
    assert validate_lot(float("nan"))["errors"] == ["lot_not_finite"]
    assert validate_lot("abc")["errors"] == ["lot_not_a_number"]
    spec = {
        "volume_min": 0.01,
        "volume_step": 0.01,
        "volume_max": 50.0,
        "margin_per_lot": 1000.0,
        "free_margin": 20_000.0,
    }
    w = validate_lot(250.0, spec)["warnings"]
    assert set(w) == {"large_lot", "above_broker_volume_max", "margin_insufficient_for_lot"}, w
    assert "lot_not_multiple_of_step" in validate_lot(0.015, spec)["warnings"]
