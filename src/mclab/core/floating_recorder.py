"""Seri floating dari snapshot Recorder EA (FINAL 7.17, 17.28; PRD-Final Scope Plan W2-S3).

Kontrak berkas mengikuti ``mclab.data.connectors.recorder_ea``:
- ``mclab_equity_<login>[_<YYYYMMDD>].csv``
- ``mclab_positions_<login>[_<YYYYMMDD>].csv``
Pemisah ``;``, kolom persis ``EQUITY_COLUMNS`` / ``POSITION_COLUMNS``. Modul ini hanya membaca
berkas; tidak menghubungi terminal atau EA (D-36).

Celah data tidak diisi diam-diam: snapshot disimpan apa adanya dan jarak waktu lebih besar dari
``max_gap_days`` dilaporkan lewat ``gap_report`` serta ``DataFrame.attrs["gaps"]``.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from mclab.data.connectors.recorder_ea import (
    EQUITY_COLUMNS,
    POSITION_COLUMNS,
    load_equity_snapshots,
    load_position_snapshots,
)
from mclab.thresholds import load_thresholds

_FILE_RE = re.compile(r"^mclab_(?:equity|positions)_(.+)\.csv$")
_DATED_RE = re.compile(r"^(.+)_\d{8}$")


def _login_from_name(name: str) -> str:
    match = _FILE_RE.match(name)
    if not match:
        raise ValueError(f"floating_recorder: nama berkas tidak dikenali: {name}")
    stem = match.group(1)
    dated = _DATED_RE.match(stem)
    return dated.group(1) if dated else stem


def _resolve_max_gap_days(max_gap_days: float | None) -> float:
    value = load_thresholds()["values"]["floating"]["max_gap_days"] if max_gap_days is None else max_gap_days
    value = float(value)
    if not np.isfinite(value) or value < 0:
        raise ValueError(f"floating_recorder: max_gap_days harus angka >= 0, dapat {max_gap_days!r}")
    return value


def _to_naive(ts: object) -> pd.Timestamp:
    t = pd.Timestamp(ts)
    if t.tzinfo is not None:
        t = t.tz_convert("UTC").tz_localize(None)
    return t


def _epoch(ts: object) -> int:
    t = _to_naive(ts)
    return int((t - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1))


def _unpack(snaps: Mapping[str, object] | Sequence[pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if isinstance(snaps, Mapping):
        if "equity" not in snaps or "positions" not in snaps:
            raise ValueError("floating_recorder: snaps harus memuat kunci 'equity' dan 'positions'")
        equity, positions = snaps["equity"], snaps["positions"]
    elif isinstance(snaps, Sequence) and not isinstance(snaps, (str, bytes)) and len(snaps) == 2:
        equity, positions = snaps[0], snaps[1]
    else:
        raise ValueError("floating_recorder: snaps harus mapping {'equity','positions'} atau pasangan DataFrame")
    if not isinstance(equity, pd.DataFrame) or not isinstance(positions, pd.DataFrame):
        raise ValueError("floating_recorder: equity dan positions harus DataFrame")
    missing_eq = [c for c in EQUITY_COLUMNS if c not in equity.columns]
    missing_pos = [c for c in POSITION_COLUMNS if c not in positions.columns]
    if missing_eq or missing_pos:
        raise ValueError(
            "floating_recorder: kolom snapshot tidak lengkap "
            f"(equity missing={missing_eq}, positions missing={missing_pos})"
        )
    eq = equity.copy()
    pos = positions.copy()
    eq["time_server"] = pd.to_datetime(eq["time_server"])
    pos["time_server"] = pd.to_datetime(pos["time_server"])
    eq = eq.sort_values("time_server", kind="mergesort").reset_index(drop=True)
    pos = pos.sort_values(["time_server", "ticket"], kind="mergesort").reset_index(drop=True)
    return eq, pos


def load_recorder_dir(path: str | Path) -> dict[str, object]:
    """Baca semua snapshot Recorder EA di ``path`` untuk satu akun (login).

    Mengembalikan dict ``{"login": str, "equity": DataFrame, "positions": DataFrame}`` berisi
    gabungan seluruh berkas harian yang terurut ``time_server``. Gagal keras
    (``FileNotFoundError`` / ``ValueError``) bila folder/berkas hilang, login tercampur, atau
    berkas equity/posisi tidak ada.
    """
    root = Path(path)
    if not root.is_dir():
        raise FileNotFoundError(f"floating_recorder: folder tidak ditemukan: {root}")

    files: dict[str, list[Path]] = {"equity": [], "positions": []}
    logins: dict[str, set[str]] = {"equity": set(), "positions": set()}
    for kind, pattern in (("equity", "mclab_equity_*.csv"), ("positions", "mclab_positions_*.csv")):
        for file in sorted(root.glob(pattern)):
            if not file.is_file():
                continue
            files[kind].append(file)
            logins[kind].add(_login_from_name(file.name))

    all_logins = logins["equity"] | logins["positions"]
    if not all_logins:
        raise FileNotFoundError(f"floating_recorder: tidak ada snapshot recorder di {root}")
    if len(all_logins) > 1:
        raise ValueError(f"floating_recorder: snapshot dari beberapa login tercampur: {sorted(all_logins)}")
    login = next(iter(all_logins))
    for kind in ("equity", "positions"):
        if not files[kind]:
            raise FileNotFoundError(f"floating_recorder: berkas {kind} tidak ditemukan untuk login {login} di {root}")

    eq_frames = [load_equity_snapshots(f) for f in files["equity"]]
    pos_frames = [load_position_snapshots(f) for f in files["positions"]]
    equity = pd.concat(eq_frames, ignore_index=True).sort_values("time_server", kind="mergesort")
    positions = pd.concat(pos_frames, ignore_index=True).sort_values(["time_server", "ticket"], kind="mergesort")
    equity = equity.reset_index(drop=True)
    positions = positions.reset_index(drop=True)
    if equity.empty:
        raise ValueError(f"floating_recorder: snapshot equity kosong untuk login {login} di {root}")
    if positions.empty and (equity["positions"].astype("int64") != 0).any():
        raise ValueError(
            f"floating_recorder: berkas posisi kosong padahal equity mencatat posisi terbuka (login {login})"
        )
    return {"login": login, "equity": equity, "positions": positions}


def snapshot_consistency(snaps: Mapping[str, object] | Sequence[pd.DataFrame]) -> dict[str, object]:
    """Periksa konsistensi snapshot equity vs posisi.

    Mengembalikan ``{"consistent": bool, "n_snapshots": int, "n_position_rows": int,
    "issues": list[dict]}``. Jenis issue: ``duplicate_equity_timestamp``,
    ``duplicate_position_row``, ``position_count_mismatch``, ``position_without_equity_snapshot``.
    """
    equity, positions = _unpack(snaps)
    issues: list[dict[str, object]] = []

    eq_counts = equity["time_server"].value_counts()
    for ts, count in eq_counts.items():
        if int(count) > 1:
            issues.append({"kind": "duplicate_equity_timestamp", "time_server": _epoch(ts), "count": int(count)})

    if not positions.empty:
        pos_dup = positions.duplicated(subset=["time_server", "ticket"], keep=False)
        for ts, ticket in positions.loc[pos_dup, ["time_server", "ticket"]].drop_duplicates().itertuples(index=False):
            issues.append(
                {
                    "kind": "duplicate_position_row",
                    "time_server": _epoch(ts),
                    "ticket": int(ticket),
                }
            )

    pos_counts = positions.groupby("time_server", sort=True).size().to_dict() if not positions.empty else {}
    eq_times = set(equity["time_server"])
    for row in equity.itertuples(index=False):
        ts = row.time_server
        expected = int(row.positions)
        actual = int(pos_counts.get(ts, 0))
        if expected != actual:
            issues.append(
                {
                    "kind": "position_count_mismatch",
                    "time_server": _epoch(ts),
                    "expected": expected,
                    "actual": actual,
                }
            )
    for ts in sorted(set(pos_counts) - eq_times):
        issues.append(
            {
                "kind": "position_without_equity_snapshot",
                "time_server": _epoch(ts),
                "rows": int(pos_counts[ts]),
            }
        )

    issues.sort(key=lambda item: (int(item.get("time_server", -1)), str(item["kind"]), str(item.get("ticket", ""))))
    return {
        "consistent": not issues,
        "n_snapshots": len(equity),
        "n_position_rows": len(positions),
        "issues": issues,
    }


def gap_report(
    series: pd.DataFrame | pd.Series | pd.DatetimeIndex | Sequence[object], *, max_gap_days: float | None = None
) -> list[dict[str, object]]:
    """Laporkan jarak antar snapshot yang melebihi ``max_gap_days`` (tidak mengisi apa pun).

    Menerima ``DataFrame``/``Series`` ber-index waktu atau deretan waktu. Mengembalikan daftar
    ``{"start_time_server": int, "end_time_server": int, "gap_days": float}`` terurut waktu.
    Ambang default dibaca dari ambang beku ``values.floating.max_gap_days``.
    """
    limit_days = _resolve_max_gap_days(max_gap_days)
    if isinstance(series, (pd.DataFrame, pd.Series)):
        times = list(series.index)
    elif isinstance(series, pd.DatetimeIndex):
        times = list(series)
    else:
        times = list(series)
    if len(times) < 2:
        return []
    ordered = sorted(_to_naive(t) for t in times)
    limit = pd.Timedelta(days=limit_days)
    gaps: list[dict[str, object]] = []
    for prev, cur in itertools.pairwise(ordered):
        delta = cur - prev
        if delta > limit:
            gaps.append(
                {
                    "start_time_server": _epoch(prev),
                    "end_time_server": _epoch(cur),
                    "gap_days": round(float(delta / pd.Timedelta(days=1)), 6),
                }
            )
    return gaps


def floating_series_from_snapshots(
    snaps: Mapping[str, object] | Sequence[pd.DataFrame],
    symbol: str,
    *,
    max_gap_days: float | None = None,
) -> pd.DataFrame:
    """Bangun seri floating per waktu ``time_server`` dari snapshot equity/posisi.

    Semua posisi dalam snapshot harus milik ``symbol``; simbol lain atau campuran simbol ditolak
    dengan ``ValueError``. Snapshot yang tidak konsisten (jumlah posisi vs baris posisi) juga
    ditolak keras. Kolom hasil: ``balance, equity, margin, free_margin, positions, floating,
    equity_minus_balance`` dengan ``floating = sum(profit + swap)`` pada snapshot tersebut.
    Index tidak diisi ulang untuk celah; gap > ``max_gap_days`` ada di ``attrs["gaps"]``.
    """
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("floating_recorder: simbol harus string tidak kosong")
    limit_days = _resolve_max_gap_days(max_gap_days)
    equity, positions = _unpack(snaps)

    symbols = sorted(set(positions["symbol"].astype(str)))
    other = [s for s in symbols if s != symbol]
    if other:
        raise ValueError(f"floating_recorder: snapshot memuat simbol lain {other}; diharapkan hanya {symbol!r}")

    report = snapshot_consistency({"equity": equity, "positions": positions})
    if not report["consistent"]:
        issues = report["issues"]
        raise ValueError(f"floating_recorder: snapshot tidak konsisten ({len(issues)} issue): {issues[:3]}")

    if positions.empty:
        floating = pd.Series(dtype=float)
    else:
        profit = pd.to_numeric(positions["profit"], errors="raise").astype(float)
        swap = pd.to_numeric(positions["swap"], errors="raise").astype(float)
        floating = (profit + swap).groupby(positions["time_server"]).sum().sort_index()

    eq = equity.set_index("time_server")
    series = pd.DataFrame(index=eq.index)
    series.index.name = "time_server"
    series["balance"] = pd.to_numeric(eq["balance"], errors="raise").astype(float)
    series["equity"] = pd.to_numeric(eq["equity"], errors="raise").astype(float)
    series["margin"] = pd.to_numeric(eq["margin"], errors="raise").astype(float)
    series["free_margin"] = pd.to_numeric(eq["free_margin"], errors="raise").astype(float)
    series["positions"] = eq["positions"].astype("int64")
    series["floating"] = floating.reindex(series.index).fillna(0.0).astype(float)
    series["equity_minus_balance"] = series["equity"] - series["balance"]

    gaps = gap_report(series, max_gap_days=limit_days)
    series.attrs["max_gap_days"] = limit_days
    series.attrs["gaps"] = gaps
    series.attrs["symbol"] = symbol
    if isinstance(snaps, Mapping) and "login" in snaps:
        series.attrs["login"] = snaps["login"]
    return series


def mtm_buckets_daily(series: pd.DataFrame) -> pd.DataFrame:
    """Blok MTM harian dari seri hasil ``floating_series_from_snapshots``.

    Sabtu/Minggu digeser ke Senin (seperti ``floating.mtm_bucket``). Kolom: ``equity_end``,
    ``equity_low``, ``delta`` (perubahan equity_close terhadap akhir blok sebelumnya; blok
    pertama relatif terhadap equity pertama), ``trough`` (<= min(delta, 0)), ``n_snapshots``.
    Hari tanpa snapshot tidak diisi ulang; celah tetap ada di ``attrs["gaps"]``.
    """
    if "equity" not in series.columns:
        raise ValueError("floating_recorder: series harus memuat kolom 'equity'")
    if series.empty:
        empty = pd.DataFrame(
            columns=["equity_end", "equity_low", "delta", "trough", "n_snapshots"],
            index=pd.DatetimeIndex([], name="day"),
        )
        empty.attrs["gaps"] = list(series.attrs.get("gaps", []))
        return empty

    ts = pd.DatetimeIndex([_to_naive(t) for t in series.index])
    shift = np.where(ts.dayofweek == 5, 2, np.where(ts.dayofweek == 6, 1, 0))
    keys = (ts + pd.to_timedelta(shift, unit="D")).normalize()
    eq = pd.Series(pd.to_numeric(series["equity"], errors="raise").to_numpy(float), index=keys)
    grouped = eq.groupby(level=0, sort=True)
    end = grouped.last()
    low = grouped.min()
    first = grouped.first()
    count = grouped.count().astype("int64")
    end = end.sort_index()
    low = low.reindex(end.index)
    first = first.reindex(end.index)
    count = count.reindex(end.index)

    prev_end = end.shift(1)
    prev_end.iloc[0] = first.iloc[0]
    delta = end - prev_end
    trough = np.minimum(np.minimum(low - prev_end, delta), 0.0)
    out = pd.DataFrame(
        {
            "equity_end": end.astype(float),
            "equity_low": low.astype(float),
            "delta": delta.astype(float),
            "trough": trough.astype(float),
            "n_snapshots": count,
        }
    )
    out.index.name = "day"
    out.attrs["gaps"] = list(series.attrs.get("gaps", []))
    return out
