import pandas as pd
import pytest

from mclab.data.connectors.file_import import FileImportConnector, load_bars_csv, load_deals_csv
from mclab.data.contracts import BARS_COLUMNS, BARS_REQUIRED, DEALS_COLUMNS, Connector

DEAL_ROW = {
    "time": "2026-03-02 08:00",
    "type": 0,
    "entry": 0,
    "magic": 1001,
    "position_id": 1,
    "volume": 0.1,
    "price": 2000.0,
    "commission": -0.7,
    "swap": 0.0,
    "profit": 0.0,
    "fee": 0.0,
    "symbol": "XAUUSD",
    "comment": "e",
}


def _csv(tmp_path, rows, name="deals.csv"):
    path = tmp_path / name
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_ac_06_1_missing_magic_column_rejected(tmp_path):
    row = {k: v for k, v in DEAL_ROW.items() if k != "magic"}
    path = _csv(tmp_path, [row])
    with pytest.raises(ValueError, match="magic"):
        load_deals_csv(path)


def test_ac_06_2_full_csv_read_with_datetime_time(tmp_path):
    row2 = dict(DEAL_ROW, time="2026-03-02 09:00", entry=1, type=1, profit=12.5)
    path = _csv(tmp_path, [DEAL_ROW, row2])
    df = load_deals_csv(path)
    assert list(df.columns) == list(DEALS_COLUMNS)
    assert pd.api.types.is_datetime64_any_dtype(df["time"])


def test_ac_06_3_file_import_connector_satisfies_protocol(tmp_path):
    deals = _csv(tmp_path, [DEAL_ROW])
    bars = _csv(
        tmp_path,
        [{"time": "2026-03-02 08:00", "open": 1, "high": 2, "low": 0.5, "close": 1.5}],
        "bars.csv",
    )
    conn = FileImportConnector(deals, bars)
    assert isinstance(conn, Connector)
    d = conn.deals("XAUUSD", pd.Timestamp("2026-03-02"), pd.Timestamp("2026-03-03"))
    assert len(d) == 1
    b = conn.bars("XAUUSD", "M1", pd.Timestamp("2026-03-02"), pd.Timestamp("2026-03-03"))
    assert list(b.columns) == list(BARS_COLUMNS)
    with pytest.raises(NotImplementedError):
        conn.server_clock()


def test_ac_06_4_parquet_rejected_clearly(tmp_path):
    path = tmp_path / "deals.parquet"
    path.write_bytes(b"PAR1")
    with pytest.raises(ValueError, match="Parquet"):
        load_deals_csv(path)
    with pytest.raises(ValueError, match="CSV"):
        conn = FileImportConnector(bars_path=path)
        conn.bars("XAUUSD", "M1")
    with pytest.raises(ValueError, match="Parquet"):
        FileImportConnector(bars_path=path)


def test_unconfigured_metadata_raises_not_implemented():
    conn = FileImportConnector()
    with pytest.raises(NotImplementedError, match="account_info"):
        conn.account_info()
    with pytest.raises(NotImplementedError, match="symbol_spec"):
        conn.symbol_spec("XAUUSD")
    with pytest.raises(NotImplementedError, match="server_clock"):
        conn.server_clock()


def test_bars_without_open_column_accepted(tmp_path):
    """`open` opsional: pipeline hanya memakai time/high/low/close (fixture kit tanpa open)."""
    path = _csv(tmp_path, [{"time": "2026-03-02 08:00", "high": 2, "low": 0.5, "close": 1.5}], "bars.csv")
    df = load_bars_csv(path)
    assert list(df.columns) == list(BARS_REQUIRED)
    assert pd.api.types.is_datetime64_any_dtype(df["time"])


def test_bars_missing_consumed_column_still_rejected(tmp_path):
    path = _csv(tmp_path, [{"time": "2026-03-02 08:00", "open": 1, "close": 1.5}], "bars.csv")
    with pytest.raises(ValueError, match="high"):
        load_bars_csv(path)
