"""Tes pembaca berkas Recorder EA (format FINAL 7.17, pemisah ';')."""

import pandas as pd
import pytest

from mclab.data.connectors.recorder_ea import (
    EQUITY_COLUMNS,
    POSITION_COLUMNS,
    find_recorder_files,
    load_equity_snapshots,
    load_position_snapshots,
)


def test_equity_snapshot_parsed_and_sorted(tmp_path):
    p = tmp_path / "mclab_equity_123.csv"
    p.write_text(
        "time_server;balance;equity;margin;free_margin;positions\n"
        "1700000600;10010;10060;100;9900;2\n"
        "1700000000;10000;10050;100;9900;1\n",
        encoding="utf-8",
    )
    df = load_equity_snapshots(p)
    assert list(df.columns) == list(EQUITY_COLUMNS)
    assert len(df) == 2
    assert df["time_server"].iloc[0] == pd.Timestamp(1700000000, unit="s")
    assert df["equity"].iloc[0] == 10050.0
    assert str(df["positions"].dtype) == "int64"


def test_position_snapshot_parsed(tmp_path):
    p = tmp_path / "mclab_positions_123.csv"
    p.write_text(
        "time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap\n"
        "1700000000;555;XAUUSD;1001;0;0.1;2650.5;2651.0;5.0;-0.2\n",
        encoding="utf-8",
    )
    df = load_position_snapshots(p)
    assert list(df.columns) == list(POSITION_COLUMNS)
    assert df["symbol"].iloc[0] == "XAUUSD"
    assert df["ticket"].iloc[0] == 555 and df["magic"].iloc[0] == 1001
    assert df["profit"].iloc[0] == 5.0


def test_missing_column_and_missing_file_fail_loud(tmp_path):
    bad = tmp_path / "mclab_equity_1.csv"
    bad.write_text("time_server;balance\n1700000000;1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required column"):
        load_equity_snapshots(bad)
    with pytest.raises(FileNotFoundError):
        load_equity_snapshots(tmp_path / "tidak_ada.csv")


def test_find_recorder_files_picks_latest(tmp_path):
    (tmp_path / "mclab_equity_1.csv").write_text("x\n", encoding="utf-8")
    (tmp_path / "mclab_equity_2.csv").write_text("x\n", encoding="utf-8")
    (tmp_path / "mclab_positions_2.csv").write_text("x\n", encoding="utf-8")
    found = find_recorder_files(tmp_path)
    assert found["equity"].name == "mclab_equity_2.csv"
    assert found["positions"].name == "mclab_positions_2.csv"
    assert find_recorder_files(tmp_path / "kosong") == {}
