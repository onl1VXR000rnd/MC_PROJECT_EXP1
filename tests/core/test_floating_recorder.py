"""Tes seri floating dari snapshot Recorder EA (W2-S3)."""

from __future__ import annotations

import pandas as pd
import pytest

from mclab.core.floating_recorder import (
    floating_series_from_snapshots,
    gap_report,
    load_recorder_dir,
    mtm_buckets_daily,
    snapshot_consistency,
)
from mclab.thresholds import load_thresholds

EQ_HEADER = "time_server;balance;equity;margin;free_margin;positions\n"
POS_HEADER = "time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap\n"


def _ts(day: str, hour: int = 0, minute: int = 0) -> int:
    return int(pd.Timestamp(f"{day} {hour:02d}:{minute:02d}").timestamp())


def _write_dir(
    root,
    equity_rows,
    position_rows,
    *,
    login: str = "123",
    dated: str | None = None,
):
    suffix = f"_{dated}" if dated else ""
    eq = root / f"mclab_equity_{login}{suffix}.csv"
    pos = root / f"mclab_positions_{login}{suffix}.csv"
    eq.write_text(
        EQ_HEADER + "".join(";".join(str(v) for v in row) + "\n" for row in equity_rows),
        encoding="utf-8",
    )
    pos.write_text(
        POS_HEADER + "".join(";".join(str(v) for v in row) + "\n" for row in position_rows),
        encoding="utf-8",
    )
    return eq, pos


def _basic_rows():
    t0, t1 = _ts("2026-12-07", 10, 0), _ts("2026-12-07", 10, 5)
    equity_rows = [
        (t0, 10000, 10005, 100, 9900, 1),
        (t1, 10000, 9990, 100, 9900, 1),
    ]
    position_rows = [
        (t0, 555, "XAUUSD", 1001, 0, 0.10, 2650.0, 2651.0, 5.0, 0.0),
        (t1, 555, "XAUUSD", 1001, 0, 0.10, 2650.0, 2649.0, -10.0, 0.0),
    ]
    return equity_rows, position_rows


def test_load_recorder_dir_concatenates_daily_files_and_sorts(tmp_path):
    _write_dir(
        tmp_path,
        [(1700000600, 10000, 10010, 100, 9900, 0)],
        [],
        dated="20261207",
    )
    _write_dir(
        tmp_path,
        [(1700000000, 10000, 10000, 100, 9900, 0)],
        [],
        dated="20261206",
    )
    snaps = load_recorder_dir(tmp_path)
    assert snaps["login"] == "123"
    assert list(snaps["equity"]["time_server"]) == [
        pd.Timestamp(1700000000, unit="s"),
        pd.Timestamp(1700000600, unit="s"),
    ]
    assert list(snaps["positions"].columns)[:3] == ["time_server", "ticket", "symbol"]


def test_load_recorder_dir_rejects_missing_and_mixed_logins(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_recorder_dir(tmp_path)
    with pytest.raises(FileNotFoundError):
        load_recorder_dir(tmp_path / "tidak_ada")

    eq_rows, pos_rows = _basic_rows()
    _write_dir(tmp_path, eq_rows, pos_rows, login="123")
    (tmp_path / "mclab_positions_123.csv").unlink()
    with pytest.raises(FileNotFoundError, match="positions"):
        load_recorder_dir(tmp_path)

    _write_dir(tmp_path, eq_rows, pos_rows, login="123")
    _write_dir(
        tmp_path,
        [(1700000000, 10000, 10000, 100, 9900, 0)],
        [],
        login="456",
    )
    with pytest.raises(ValueError, match="beberapa login"):
        load_recorder_dir(tmp_path)


def test_snapshot_consistency_ok_and_mismatch_detected():
    eq_rows, pos_rows = _basic_rows()
    t1 = eq_rows[1][0]
    eq = pd.DataFrame(eq_rows, columns=["time_server", "balance", "equity", "margin", "free_margin", "positions"])
    pos = pd.DataFrame(
        pos_rows,
        columns=[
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
        ],
    )
    eq["time_server"] = pd.to_datetime(eq["time_server"], unit="s")
    pos["time_server"] = pd.to_datetime(pos["time_server"], unit="s")
    ok = snapshot_consistency({"equity": eq, "positions": pos})
    assert ok["consistent"] is True and ok["issues"] == []

    bad_pos = pos[pos["time_server"] != pd.Timestamp(t1, unit="s")]
    report = snapshot_consistency({"equity": eq, "positions": bad_pos})
    assert report["consistent"] is False
    kinds = [i["kind"] for i in report["issues"]]
    assert "position_count_mismatch" in kinds
    mismatch = next(i for i in report["issues"] if i["kind"] == "position_count_mismatch")
    assert mismatch["expected"] == 1 and mismatch["actual"] == 0

    dup = pd.concat([eq, eq.iloc[[0]]], ignore_index=True)
    dup_report = snapshot_consistency({"equity": dup, "positions": pos})
    assert any(i["kind"] == "duplicate_equity_timestamp" for i in dup_report["issues"])


def test_floating_series_from_snapshots_computes_floating_and_rejects_wrong_symbol(tmp_path):
    eq_rows, pos_rows = _basic_rows()
    _write_dir(tmp_path, eq_rows, pos_rows)
    snaps = load_recorder_dir(tmp_path)
    fs = floating_series_from_snapshots(snaps, "XAUUSD")
    assert list(fs.columns) == [
        "balance",
        "equity",
        "margin",
        "free_margin",
        "positions",
        "floating",
        "equity_minus_balance",
    ]
    assert list(fs["floating"]) == [5.0, -10.0]
    assert list(fs["equity_minus_balance"]) == [5.0, -10.0]
    assert fs.attrs["symbol"] == "XAUUSD"
    assert fs.attrs["login"] == "123"

    with pytest.raises(ValueError, match="simbol lain"):
        floating_series_from_snapshots(snaps, "EURUSD")

    mixed = snaps["positions"].copy()
    mixed.loc[mixed.index[1], "symbol"] = "EURUSD"
    with pytest.raises(ValueError, match="simbol lain"):
        floating_series_from_snapshots({"equity": snaps["equity"], "positions": mixed}, "XAUUSD")
    with pytest.raises(ValueError, match="simbol"):
        floating_series_from_snapshots(snaps, "")


def test_floating_series_reports_gap_without_filling(tmp_path):
    t0, t1, t2 = _ts("2026-11-30", 23, 55), _ts("2026-12-01", 0, 0), _ts("2026-12-07", 0, 0)
    eq_rows = [
        (t0, 10000, 10000, 0, 10000, 0),
        (t1, 10000, 10000, 0, 10000, 0),
        (t2, 10000, 10000, 0, 10000, 0),
    ]
    _write_dir(tmp_path, eq_rows, [])
    snaps = load_recorder_dir(tmp_path)
    fs = floating_series_from_snapshots(snaps, "XAUUSD", max_gap_days=3)
    assert len(fs) == 3, "celah tidak boleh diisi baris sintetis"
    gaps = fs.attrs["gaps"]
    assert len(gaps) == 1
    assert gaps[0]["start_time_server"] == t1
    assert gaps[0]["end_time_server"] == t2
    assert gaps[0]["gap_days"] == 6.0
    assert gap_report(fs, max_gap_days=6) == []
    assert gap_report(fs, max_gap_days=5) == gaps


def test_default_gap_threshold_comes_from_frozen_thresholds(tmp_path):
    default = load_thresholds()["values"]["floating"]["max_gap_days"]
    t0, t1 = _ts("2026-12-01", 0, 0), _ts("2026-12-05", 0, 0)
    eq_rows = [(t0, 10000, 10000, 0, 10000, 0), (t1, 10000, 10000, 0, 10000, 0)]
    _write_dir(tmp_path, eq_rows, [])
    fs = floating_series_from_snapshots(load_recorder_dir(tmp_path), "XAUUSD")
    assert fs.attrs["max_gap_days"] == float(default)
    assert len(fs.attrs["gaps"]) == (1 if default < 4 else 0)


def test_floating_series_raises_on_inconsistent_snapshot(tmp_path):
    eq_rows, pos_rows = _basic_rows()
    _write_dir(tmp_path, eq_rows, pos_rows[:1])
    snaps = load_recorder_dir(tmp_path)
    with pytest.raises(ValueError, match="tidak konsisten"):
        floating_series_from_snapshots(snaps, "XAUUSD")


def test_mtm_buckets_daily_and_weekend_shift(tmp_path):
    rows = [
        (_ts("2026-12-07", 0, 0), 10000, 10000, 0, 10000, 0),
        (_ts("2026-12-07", 12, 0), 10000, 9950, 0, 10000, 0),
        (_ts("2026-12-07", 23, 0), 10000, 10050, 0, 10000, 0),
        (_ts("2026-12-08", 0, 0), 10000, 10020, 0, 10000, 0),
        (_ts("2026-12-08", 12, 0), 10000, 9980, 0, 10000, 0),
        (_ts("2026-12-08", 23, 0), 10000, 10100, 0, 10000, 0),
        (_ts("2026-12-12", 10, 0), 10000, 10080, 0, 10000, 0),
    ]
    _write_dir(tmp_path, rows, [])
    fs = floating_series_from_snapshots(load_recorder_dir(tmp_path), "XAUUSD")
    buckets = mtm_buckets_daily(fs)
    assert list(buckets.columns) == ["equity_end", "equity_low", "delta", "trough", "n_snapshots"]
    assert list(buckets.index) == [
        pd.Timestamp("2026-12-07"),
        pd.Timestamp("2026-12-08"),
        pd.Timestamp("2026-12-14"),
    ]
    assert list(buckets["n_snapshots"]) == [3, 3, 1]
    assert list(buckets["equity_end"]) == [10050.0, 10100.0, 10080.0]
    assert list(buckets["equity_low"]) == [9950.0, 9980.0, 10080.0]
    assert list(buckets["delta"]) == [50.0, 50.0, -20.0]
    assert list(buckets["trough"]) == [-50.0, -70.0, -20.0]
    assert "2026-12-09" not in {str(day.date()) for day in buckets.index}
    assert buckets.attrs["gaps"] == fs.attrs["gaps"]

    empty = mtm_buckets_daily(fs.iloc[0:0])
    assert empty.empty and list(empty.columns) == list(buckets.columns)


def test_floating_recorder_is_deterministic(tmp_path):
    eq_rows, pos_rows = _basic_rows()
    _write_dir(tmp_path, eq_rows, pos_rows)
    first = floating_series_from_snapshots(load_recorder_dir(tmp_path), "XAUUSD", max_gap_days=3)
    second = floating_series_from_snapshots(load_recorder_dir(tmp_path), "XAUUSD", max_gap_days=3)
    pd.testing.assert_frame_equal(first, second)
    assert first.attrs == second.attrs
