"""Model biaya transaksi (W6; estimasi dengan stres, bukan klaim)."""

from __future__ import annotations


def cost_model(
    spread_points: float,
    point_value: float,
    commission_per_lot: float,
    lots: float,
    slippage_points: float = 0.0,
    stress: float = 1.5,
) -> dict:
    """Biaya round-turn dalam mata uang dan per unit posisi.

    spread_points & slippage_points dalam point harga; point_value = nilai 1 point per 1 lot.
    stress mengalikan total biaya (default 1.5). Input negatif -> ValueError.
    """
    values = {
        "spread_points": spread_points,
        "point_value": point_value,
        "commission_per_lot": commission_per_lot,
        "lots": lots,
        "slippage_points": slippage_points,
        "stress": stress,
    }
    for name, v in values.items():
        if v is None or v < 0:
            raise ValueError(f"cost_model: {name} harus >= 0, dapat {v!r}")
    if stress < 1.0:
        raise ValueError("cost_model: stress harus >= 1.0")
    spread_cost = spread_points * point_value * lots
    slip_cost = slippage_points * point_value * lots
    commission = commission_per_lot * lots
    total = spread_cost + slip_cost + commission
    return {
        "spread_cost": float(spread_cost),
        "slippage_cost": float(slip_cost),
        "commission": float(commission),
        "total": float(total),
        "total_stress": float(total * stress),
        "stress": float(stress),
        "currency_per_lot": float(total / lots) if lots > 0 else 0.0,
    }
