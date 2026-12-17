"""Konversi lot <-> faktor eksposur dan validasi lot (FINAL 7.12.5, 17.22, D-27, D-28)."""

from __future__ import annotations

import numpy as np

LOT_MIN = 0.01  # satu-satunya batas keras; TIDAK ada batas atas (100 lot pun diterima)


def floor_to_step(x: float, step: float = 0.01) -> float:
    return round(float(np.floor(x / step + 1e-9)) * step, 8)


def k_to_lot(k_star: float, reference_lot: float = 1.0, step: float = 0.01) -> float:
    """lot* = floor_to_step(k* x reference_lot). Pada data yang dinormalisasi per lot, reference_lot = 1,0."""
    return floor_to_step(k_star * reference_lot, step)


def lot_to_k(lot: float, reference_lot: float = 1.0) -> float:
    return float(lot) / float(reference_lot)


def validate_lot(lot, spec: dict | None = None, large_lot_warn: float = 10.0) -> dict:
    """Minimum 0,01 (error keras); selain itu hanya PERINGATAN. spec (opsional, dari broker/akun):
    volume_min, volume_step, volume_max, margin_per_lot, free_margin."""
    try:
        v = float(lot)
    except (TypeError, ValueError):
        return {"ok": False, "lot": None, "errors": ["lot_not_a_number"], "warnings": []}
    if not np.isfinite(v):
        return {"ok": False, "lot": None, "errors": ["lot_not_finite"], "warnings": []}
    if v < LOT_MIN:
        return {"ok": False, "lot": v, "errors": ["lot_below_minimum_0.01"], "warnings": []}
    spec, w = spec or {}, []
    step = spec.get("volume_step", 0.01)
    if abs(v / step - round(v / step)) > 1e-6:
        w.append("lot_not_multiple_of_step")
    if v >= large_lot_warn:
        w.append("large_lot")
    if "volume_min" in spec and v < spec["volume_min"] - 1e-12:
        w.append("below_broker_volume_min")
    if "volume_max" in spec and v > spec["volume_max"] + 1e-12:
        w.append("above_broker_volume_max")
    if "margin_per_lot" in spec and "free_margin" in spec and v * spec["margin_per_lot"] > spec["free_margin"]:
        w.append("margin_insufficient_for_lot")
    return {"ok": True, "lot": v, "errors": [], "warnings": w}
