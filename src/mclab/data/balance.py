"""Operasi balance dan modal referensi (FINAL 7.13, 17.23)."""

from __future__ import annotations

import pandas as pd

from mclab.data.contracts import require_columns


def balance_operations(deals: pd.DataFrame) -> dict:
    """Ringkas deposit/withdrawal (DEAL_TYPE_BALANCE = 2). Semuanya DIKELUARKAN dari P&L."""
    require_columns(deals, ("type", "profit"), "deals")
    b = deals[deals["type"] == 2]
    dep, wd = b[b["profit"] > 0], b[b["profit"] < 0]
    return {
        "n_deposits": len(dep),
        "total_deposits": float(dep["profit"].sum()),
        "n_withdrawals": len(wd),
        "total_withdrawals": float(-wd["profit"].sum()),
        "excluded_from_pnl": True,
    }


def suggest_reference_capital(balance_now: float, deals: pd.DataFrame) -> dict:
    """Saran modal referensi = saldo sekarang dikurangi semua mutasi dalam jendela (trading + balance).
    Bila jendela memuat pendanaan awal akun, hasilnya <= 0 -> tidak ada saran; pengguna wajib mengisi manual."""
    require_columns(deals, ("profit", "commission", "swap", "fee"), "deals")
    moved = float(deals[["profit", "commission", "swap", "fee"]].sum().sum())
    cap = float(balance_now) - moved
    if cap <= 0:
        return {"value": None, "reason": "window_includes_account_funding_set_manually"}
    return {"value": cap, "reason": "balance_now_minus_movements_in_window"}
