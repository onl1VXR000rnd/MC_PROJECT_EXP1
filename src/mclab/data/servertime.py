"""Waktu server MT5 -> UTC (FINAL 7.14, 17.24; OI-20)."""

from __future__ import annotations

import pandas as pd


def detect_server_offset_hours(server_tick_epoch: float, utc_epoch: float) -> float:
    """Selisih waktu server terhadap UTC (jam), dibulatkan ke 30 menit. Panggil saat pasar buka."""
    return round((float(server_tick_epoch) - float(utc_epoch)) / 1800.0) * 0.5


def server_to_utc(ts_server, rule: dict) -> pd.Series:
    """ts_server: Series datetime NAIF (waktu server). rule:
    {"type": "fixed", "hours": 2} | {"type": "zone", "name": "Europe/Athens"} | {"type": "ny_close_plus7"}.
    ny_close_plus7 = server GMT+2 musim dingin / GMT+3 musim panas dengan tanggal DST AS (umum di broker forex).
    Jam ambigu/tak ada saat pergantian DST -> NaT (FINAL 7.14)."""
    s = pd.Series(pd.to_datetime(ts_server))
    kind = rule["type"]
    if kind == "fixed":
        return s - pd.to_timedelta(rule["hours"], unit="h")
    if kind == "zone":
        return (
            s.dt.tz_localize(rule["name"], ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
        )
    if kind == "ny_close_plus7":
        local = s - pd.Timedelta(hours=7)
        return (
            local.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
            .dt.tz_convert("UTC")
            .dt.tz_localize(None)
        )
    raise ValueError(kind)


def unconverted_count(ts_utc: pd.Series) -> int:
    """Jumlah deal/bar yang jatuh pada jam ambigu/tak ada (hasil NaT, FINAL 7.14)."""
    return int(pd.Series(ts_utc).isna().sum())
