"""Kontrak data E2 (FINAL 7.17, PRD-00 §6).

Deals dan Bars adalah DataFrame dengan kolom tetap di bawah ini. Connector
hanya membaca (D-36): tidak ada metode yang mengirim order.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import pandas as pd

DEALS_COLUMNS: tuple[str, ...] = (
    "time",
    "type",
    "entry",
    "magic",
    "position_id",
    "volume",
    "price",
    "commission",
    "swap",
    "profit",
    "fee",
    "symbol",
    "comment",
)
BARS_COLUMNS: tuple[str, ...] = ("time", "open", "high", "low", "close")
# Kolom yang WAJIB ada saat impor: hanya yang dikonsumsi pipeline Mode L
# (floating_series 17.25 memakai time/high/low/close; `open` belum dipakai
# modul mana pun, jadi CSV ekspor broker tanpa `open` tetap diterima).
BARS_REQUIRED: tuple[str, ...] = ("time", "high", "low", "close")


@dataclass(frozen=True)
class AccountInfo:
    """Informasi akun (FINAL 7.17). mode: 'demo' | 'real' | 'contest' | 'unknown'."""

    mode: str
    currency: str
    leverage: int
    balance: float | None = None


@dataclass(frozen=True)
class SymbolSpec:
    """Spesifikasi simbol broker (FINAL 7.17)."""

    contract_size: float
    volume_min: float
    volume_step: float
    volume_max: float
    margin_per_lot: float | None = None
    digits: int | None = None


@dataclass(frozen=True)
class ServerClock:
    """Epoch tick server dan UTC untuk deteksi offset (FINAL 7.14, 17.24)."""

    server_tick_epoch: float
    utc_epoch: float


@runtime_checkable
class Connector(Protocol):
    """Sumber data E2. HANYA membaca (D-36): tidak ada metode yang mengirim order."""

    name: str

    def deals(self, symbol: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame: ...

    def bars(self, symbol: str, timeframe: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame: ...

    def account_info(self) -> dict: ...

    def symbol_spec(self, symbol: str) -> dict: ...

    def server_clock(self) -> dict: ...


def require_columns(df: pd.DataFrame, columns: tuple[str, ...], kind: str) -> None:
    """Lempar ValueError yang menyebut setiap kolom wajib yang hilang."""
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"{kind}: missing required column(s): {', '.join(missing)}")
