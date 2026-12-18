"""Tes statis Recorder EA MQL5 dan skrip kompilasi (W2-S1, W2-S2; FINAL 7.17, 17.28)."""

import re
from pathlib import Path

from mclab.data.connectors.recorder_ea import EQUITY_COLUMNS, POSITION_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[2]
MQ5_PATH = REPO_ROOT / "mt5" / "MCLabRecorder.mq5"
PS1_PATH = REPO_ROOT / "scripts" / "compile_ea.ps1"

FORBIDDEN_TRADING_TOKENS = (
    "OrderSend",
    "OrderClose",
    "OrderModify",
    "OrderDelete",
    "OrderCheck",
    "OrderCalcMargin",
    "OrderCalcProfit",
    "OrderOpen",
    "PositionClose",
    "PositionClosePartial",
    "PositionModify",
    "CTrade",
    "Trade.mqh",
    "Trade\\",
    "MqlTradeRequest",
    "MqlTradeResult",
    "trade.Buy",
    "trade.Sell",
)

REQUIRED_READ_TOKENS = (
    "AccountInfoDouble",
    "AccountInfoInteger",
    "PositionsTotal",
    "PositionGetTicket",
    "PositionGetDouble",
    "PositionGetInteger",
    "PositionGetString",
    "FileOpen",
    "FileWriteString",
    "FileFlush",
    "FileClose",
)


def _strip_mql5_comments(source: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", no_block)


def _mql5_code() -> str:
    return _strip_mql5_comments(MQ5_PATH.read_text(encoding="utf-8"))


def test_mq5_file_exists_with_headers():
    assert MQ5_PATH.is_file(), "mt5/MCLabRecorder.mq5 harus ada"
    code = _mql5_code()
    equity_header = ";".join(EQUITY_COLUMNS)
    position_header = ";".join(POSITION_COLUMNS)
    assert f'"{equity_header}"' in code, "header equity harus persis kontrak recorder_ea.py"
    assert f'"{position_header}"' in code, "header posisi harus persis kontrak recorder_ea.py"


def test_mq5_forbids_trading_functions_case_insensitive():
    code = _mql5_code()
    lowered = code.lower()
    for token in FORBIDDEN_TRADING_TOKENS:
        assert token.lower() not in lowered, f"token terlarang ditemukan di MQL5: {token}"
    assert not re.search(r"#include\s*<Trade\\", code, flags=re.IGNORECASE)


def test_mq5_uses_only_read_apis_and_flushes_each_row():
    code = _mql5_code()
    for token in REQUIRED_READ_TOKENS:
        assert token in code, f"API baca wajib tidak ditemukan: {token}"
    assert code.count("FileFlush(") >= 2, "FileFlush harus dipanggil untuk header dan setiap baris"
    assert "OnTick" in code and "RecordSnapshot" in code, "snapshot ditulis pada tick melalui RecordSnapshot"


def test_mq5_has_daily_rotation_and_contract_filenames():
    code = _mql5_code()
    assert "TimeToStruct" in code, "rotasi harian membutuhkan tanggal dari waktu server"
    assert "%04d%02d%02d" in code, "kunci hari YYYYMMDD harus dibentuk dari waktu server"
    assert '"mclab_equity_" + g_login' in code
    assert '"mclab_positions_" + g_login' in code
    assert ".csv" in code
    assert "RotateIfNeeded" in code


def test_compile_script_exists_and_never_uses_registry():
    assert PS1_PATH.is_file(), "scripts/compile_ea.ps1 harus ada"
    text = PS1_PATH.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "/compile:" in text and "/log:" in text
    assert "metaeditor64.exe" in text
    assert re.search(r"(\d+)\s+error", text), "skrip harus memeriksa jumlah error di log"
    assert "[switch]$Install" in text and "MQL5\\Experts" in text
    assert "$env:APPDATA" in text
    forbidden = (
        r"hklm",
        r"hkcu",
        r"hkcr",
        r"registry::",
        r"get-itemproperty",
        r"new-itemproperty",
        r"reg\.exe",
        r"reg\s+query",
    )
    for pattern in forbidden:
        assert not re.search(pattern, lowered), f"skrip kompilasi tidak boleh memakai registry: {pattern}"
