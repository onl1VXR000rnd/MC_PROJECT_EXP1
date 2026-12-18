"""Konektor `mt5_api`: baca riwayat dari terminal MetaTrader 5 lokal (FINAL 7.17, 17.12; FR M3).

Hanya membaca (D-36, D-50): tidak ada fungsi trading. Semua panggilan ke paket
`MetaTrader5` lewat daftar putih `READ_ONLY_CALLS`. Paket diimpor malas (lazy)
dan hanya tersedia di Windows; di OS lain konstruktor tetap aman, kegagalan
baru muncul saat konektor dipakai dengan pesan yang jelas.
"""

from __future__ import annotations

import importlib
import sys
import time
from contextlib import contextmanager, suppress
from datetime import datetime
from typing import Any

import pandas as pd

from mclab.data.contracts import BARS_COLUMNS, DEALS_COLUMNS
from mclab.data.mt5_status import check_mt5_status

READ_ONLY_CALLS = frozenset(
    {
        "initialize",
        "shutdown",
        "last_error",
        "version",
        "terminal_info",
        "history_deals_get",
        "copy_rates_range",
        "account_info",
        "symbol_info",
        "symbol_info_tick",
    }
)

TRADE_MODE = {0: "demo", 1: "contest", 2: "real"}


class MT5UnavailableError(RuntimeError):
    """Terminal/paket MetaTrader 5 tidak dapat dihubungi."""


class MT5DataError(RuntimeError):
    """Terminal MT5 menjawab, tetapi data tidak tersedia atau gagal dibaca."""


__all__ = [
    "READ_ONLY_CALLS",
    "MT5Connector",
    "MT5DataError",
    "MT5UnavailableError",
    "check_mt5_status",
]


def _call(api, name: str, *args):
    if name not in READ_ONLY_CALLS:
        raise PermissionError(f"mt5_api: panggilan '{name}' dilarang (konektor hanya membaca, D-36)")
    fn = getattr(api, name)
    return fn(*args)


def _to_dt(value, default: datetime | None = None) -> datetime | None:
    if value is None:
        return default
    ts = pd.Timestamp(value)
    if ts.tzinfo is not None:
        ts = ts.tz_convert("UTC").tz_localize(None)
    return ts.to_pydatetime()


class MT5Connector:
    """Konektor MetaTrader 5 yang memenuhi Protocol Connector (read-only)."""

    name = "mt5_api"

    def __init__(self, symbol: str | None = None, *, mt5_module: Any = None) -> None:
        self.symbol = symbol
        self._mt5_module = mt5_module

    def _import_api(self):
        if self._mt5_module is not None:
            return self._mt5_module
        if sys.platform != "win32":
            raise MT5UnavailableError(
                "mt5_api hanya berjalan di Windows; pakai berkas CSV di panel SUMBER DATA atau --deals"
            )
        try:
            return importlib.import_module("MetaTrader5")
        except ImportError as exc:
            raise MT5UnavailableError("paket MetaTrader5 belum terpasang; jalankan: pip install MetaTrader5") from exc

    @contextmanager
    def _session(self):
        api = self._import_api()
        if not _call(api, "initialize"):
            err = _call(api, "last_error")
            raise MT5UnavailableError(
                f"gagal terhubung ke terminal MetaTrader 5: {err}; pastikan terminal terbuka dan sudah login"
            )
        try:
            yield api
        finally:
            with suppress(Exception):
                _call(api, "shutdown")

    def _window(self, df: pd.DataFrame, start, end) -> pd.DataFrame:
        t = pd.to_datetime(df["time"])
        mask = pd.Series(True, index=df.index)
        if start is not None:
            mask &= t >= pd.Timestamp(start)
        if end is not None:
            mask &= t <= pd.Timestamp(end)
        return df.loc[mask].reset_index(drop=True)

    def deals(self, symbol: str, start=None, end=None) -> pd.DataFrame:
        date_from = _to_dt(start, datetime(2000, 1, 1))
        date_to = _to_dt(end, datetime.now())
        with self._session() as api:
            raw = _call(api, "history_deals_get", date_from, date_to)
            last_error = _call(api, "last_error")
        if raw is None:
            raise MT5DataError(f"history_deals_get gagal: {last_error}")
        rows = [d._asdict() if hasattr(d, "_asdict") else dict(d) for d in raw]
        if not rows:
            return pd.DataFrame(columns=list(DEALS_COLUMNS))
        df = pd.DataFrame(rows)
        defaults = {
            "time": 0,
            "type": 0,
            "entry": 0,
            "magic": 0,
            "position_id": 0,
            "volume": 0.0,
            "price": 0.0,
            "commission": 0.0,
            "swap": 0.0,
            "profit": 0.0,
            "fee": 0.0,
            "symbol": "",
            "comment": "",
        }
        for col in DEALS_COLUMNS:
            if col not in df.columns:
                df[col] = defaults[col]
        df = df[list(DEALS_COLUMNS)]
        if pd.api.types.is_numeric_dtype(df["time"]):
            df["time"] = pd.to_datetime(df["time"], unit="s")
        else:
            df["time"] = pd.to_datetime(df["time"])
        for col in ("volume", "price", "commission", "swap", "profit", "fee"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        for col in ("type", "entry", "magic", "position_id"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int64")
        df["symbol"] = df["symbol"].fillna("").astype(str)
        df["comment"] = df["comment"].fillna("").astype(str)
        if symbol is not None:
            mask = (df["symbol"] == symbol) | (df["type"] == 2)
            df = df.loc[mask].reset_index(drop=True)
        df = self._window(df, start, end)
        return df.sort_values("time", kind="mergesort").reset_index(drop=True)

    def bars(self, symbol: str, timeframe: str, start=None, end=None) -> pd.DataFrame:
        date_from = _to_dt(start, datetime(2000, 1, 1))
        date_to = _to_dt(end, datetime.now())
        with self._session() as api:
            tf_const = getattr(api, f"TIMEFRAME_{timeframe}", None)
            if tf_const is None:
                raise ValueError(f"timeframe tidak didukung mt5_api: {timeframe}")
            raw = _call(api, "copy_rates_range", symbol, tf_const, date_from, date_to)
            last_error = _call(api, "last_error")
        if raw is None:
            raise MT5DataError(f"copy_rates_range gagal untuk {symbol} {timeframe}: {last_error}")
        if len(raw) == 0:
            return pd.DataFrame(columns=list(BARS_COLUMNS))
        df = pd.DataFrame(raw)
        if pd.api.types.is_numeric_dtype(df["time"]):
            df["time"] = pd.to_datetime(df["time"], unit="s")
        else:
            df["time"] = pd.to_datetime(df["time"])
        for col in ("open", "high", "low", "close"):
            if col not in df.columns:
                raise MT5DataError(f"copy_rates_range tidak mengembalikan kolom '{col}'")
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df[list(BARS_COLUMNS)]
        df = self._window(df, start, end)
        return df.sort_values("time", kind="mergesort").reset_index(drop=True)

    def account_info(self) -> dict:
        with self._session() as api:
            ai = _call(api, "account_info")
        if ai is None:
            raise MT5DataError("account_info kosong; terminal belum login")
        return {
            "mode": TRADE_MODE.get(int(getattr(ai, "trade_mode", -1)), "unknown"),
            "currency": str(getattr(ai, "currency", "")),
            "leverage": int(getattr(ai, "leverage", 0) or 0),
            "balance": float(getattr(ai, "balance", 0.0) or 0.0),
        }

    def symbol_spec(self, symbol: str) -> dict:
        with self._session() as api:
            si = _call(api, "symbol_info", symbol)
        if si is None:
            raise MT5DataError(f"simbol '{symbol}' tidak ditemukan di terminal MetaTrader 5")
        margin = getattr(si, "margin_initial", None)
        return {
            "contract_size": float(si.trade_contract_size),
            "volume_min": float(si.volume_min),
            "volume_step": float(si.volume_step),
            "volume_max": float(si.volume_max),
            "margin_per_lot": float(margin) if margin else None,
            "digits": int(si.digits) if getattr(si, "digits", None) is not None else None,
        }

    def server_clock(self, symbol: str | None = None) -> dict:
        sym = symbol or self.symbol
        if not sym:
            raise ValueError("server_clock mt5_api butuh simbol")
        with self._session() as api:
            tick = _call(api, "symbol_info_tick", sym)
        if tick is None or not getattr(tick, "time", 0):
            raise MT5DataError(
                f"tick terakhir {sym} tidak tersedia (pasar tutup atau simbol tidak aktif); "
                "offset server tidak dideteksi"
            )
        return {"server_tick_epoch": float(tick.time), "utc_epoch": time.time()}
