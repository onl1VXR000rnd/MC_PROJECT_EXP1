"""Pembaca berkas Recorder EA (pasif): snapshot equity dan posisi terbuka.

Format kontrak FINAL 7.17 (pemisah `;`, kolom `time_server` = epoch detik waktu
server):
- mclab_equity_<login>.csv:    time_server;balance;equity;margin;free_margin;positions
- mclab_positions_<login>.csv: time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap

Hanya membaca berkas (D-36): tidak menghubungi EA atau terminal.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

EQUITY_COLUMNS = ("time_server", "balance", "equity", "margin", "free_margin", "positions")
POSITION_COLUMNS = (
    "time_server",
    "ticket",
    "symbol",
    "magic",
    "type",
    "volume",
    "price_open",
    "price_current",
    "profit",
    "swap",
)
_SEMICOLON = ";"


def _read_snapshot(path: str | Path, columns: tuple[str, ...], numeric: tuple[str, ...]) -> pd.DataFrame:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"recorder_ea: berkas tidak ditemukan: {p}")
    df = pd.read_csv(p, sep=_SEMICOLON, dtype=str)
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"recorder_ea: missing required column(s): {', '.join(missing)}")
    df = df[list(columns)].copy()
    if df.empty:
        return df
    raw_time = pd.to_numeric(df["time_server"], errors="coerce")
    if raw_time.notna().all():
        df["time_server"] = pd.to_datetime(raw_time, unit="s")
    else:
        df["time_server"] = pd.to_datetime(df["time_server"])
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if "symbol" in df.columns:
        df["symbol"] = df["symbol"].fillna("").astype(str)
    if "type" in df.columns:
        df["type"] = df["type"].fillna(0).astype("int64")
    return df.sort_values("time_server", kind="mergesort").reset_index(drop=True)


def load_equity_snapshots(path: str | Path) -> pd.DataFrame:
    numeric = ("balance", "equity", "margin", "free_margin", "positions")
    df = _read_snapshot(path, EQUITY_COLUMNS, numeric)
    if not df.empty:
        df["positions"] = df["positions"].astype("int64")
    return df


def load_position_snapshots(path: str | Path) -> pd.DataFrame:
    numeric = ("ticket", "magic", "volume", "price_open", "price_current", "profit", "swap")
    df = _read_snapshot(path, POSITION_COLUMNS, numeric)
    if not df.empty:
        for col in ("ticket", "magic"):
            df[col] = df[col].astype("int64")
    return df


def find_recorder_files(directory: str | Path) -> dict[str, Path]:
    """Cari berkas `mclab_equity_*.csv` / `mclab_positions_*.csv` di folder."""
    root = Path(directory)
    found: dict[str, Path] = {}
    for key, pattern in (("equity", "mclab_equity_*.csv"), ("positions", "mclab_positions_*.csv")):
        matches = sorted(root.glob(pattern)) if root.is_dir() else []
        if matches:
            found[key] = matches[-1]
    return found
