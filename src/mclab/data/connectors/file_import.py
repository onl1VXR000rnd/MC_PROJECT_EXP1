"""Konektor `file_import`: CSV deal dan bar (FR-M1-06, FINAL 7.17, 17.29)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from mclab.data.contracts import BARS_REQUIRED, DEALS_COLUMNS, require_columns


def _check_csv(path: str | Path) -> Path:
    p = Path(path)
    if p.suffix.lower() != ".csv":
        raise ValueError(
            f"file_import hanya mendukung CSV; berkas ditolak: {p.name} "
            "(Parquet tidak didukung karena pyarrow tidak tersedia)"
        )
    if not p.is_file():
        raise FileNotFoundError(f"file_import: berkas tidak ditemukan: {p}")
    return p


def load_deals_csv(path: str | Path) -> pd.DataFrame:
    """Impor deal CSV (E2, sumber 'file_import'): kolom sama dengan history_deals_get."""
    p = _check_csv(path)
    df = pd.read_csv(p, parse_dates=["time"])
    require_columns(df, DEALS_COLUMNS, "deals")
    return df


def load_bars_csv(path: str | Path) -> pd.DataFrame:
    """Impor bar CSV; kolom time bertipe datetime.

    Wajib hanya kolom yang dikonsumsi pipeline (BARS_REQUIRED); `open` opsional
    karena belum ada modul yang memakainya (fixture kit pun tanpa `open`).
    """
    p = _check_csv(path)
    df = pd.read_csv(p, parse_dates=["time"])
    require_columns(df, BARS_REQUIRED, "bars")
    return df


class _UnconfiguredSourceError(NotImplementedError):
    """Sumber metadata tidak tersedia di `file_import` (FINAL 7.17, M3)."""


class FileImportConnector:
    """Konektor file CSV yang memenuhi Protocol Connector (FR-M1-06).

    `account_info`, `symbol_spec`, dan `server_clock` mengembalikan objek dari
    argumen pengguna; bila tidak diberikan, melempar NotImplementedError (M3).
    """

    name = "file_import"

    def __init__(
        self,
        deals_path: str | Path | None = None,
        bars_path: str | Path | None = None,
        *,
        account_info: dict[str, Any] | None = None,
        symbol_specs: dict[str, dict[str, Any]] | None = None,
        server_clock: dict[str, Any] | None = None,
    ) -> None:
        self._deals_path = _check_csv(deals_path) if deals_path is not None else None
        self._bars_path = _check_csv(bars_path) if bars_path is not None else None
        self._account_info = account_info
        self._symbol_specs = symbol_specs or {}
        self._server_clock = server_clock

    def _window(self, df: pd.DataFrame, start: pd.Timestamp | None, end: pd.Timestamp | None) -> pd.DataFrame:
        t = pd.to_datetime(df["time"])
        mask = pd.Series(True, index=df.index)
        if start is not None:
            mask &= t >= pd.Timestamp(start)
        if end is not None:
            mask &= t <= pd.Timestamp(end)
        return df.loc[mask].reset_index(drop=True)

    def deals(self, symbol: str, start: pd.Timestamp | None = None, end: pd.Timestamp | None = None) -> pd.DataFrame:
        if self._deals_path is None:
            raise ValueError("file_import: deals_path is required and was not configured")
        df = load_deals_csv(self._deals_path)
        return self._window(df[df["symbol"] == symbol], start, end)

    def bars(
        self,
        symbol: str,
        timeframe: str,
        start: pd.Timestamp | None = None,
        end: pd.Timestamp | None = None,
    ) -> pd.DataFrame:
        if self._bars_path is None:
            raise ValueError("file_import: bars_path is required for bars() and was not configured")
        df = load_bars_csv(self._bars_path)
        return self._window(df, start, end)

    def account_info(self) -> dict:
        if self._account_info is None:
            raise _UnconfiguredSourceError(
                "file_import: account_info not supplied; use mt5_api (M3) or configure it manually"
            )
        return dict(self._account_info)

    def symbol_spec(self, symbol: str) -> dict:
        if symbol not in self._symbol_specs:
            raise _UnconfiguredSourceError(
                f"file_import: symbol_spec for '{symbol}' not supplied; use mt5_api (M3) or configure it"
            )
        return dict(self._symbol_specs[symbol])

    def server_clock(self) -> dict:
        if self._server_clock is None:
            raise _UnconfiguredSourceError(
                "file_import: server_clock not supplied; auto-detect is only available via mt5_api (M3)"
            )
        return dict(self._server_clock)
