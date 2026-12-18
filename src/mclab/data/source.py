"""Pemilihan sumber data E2 untuk pipeline (M3): `mt5_api` (default) atau `file_import`.

Satu tempat untuk memutuskan dari mana deals/bars diambil agar CLI, WebUI, dan
launcher berperilaku sama. Bila `connector.source` = `mt5_api` tetapi konektor
tidak tersedia (bukan Windows / paket belum ada), berkas CSV yang dikonfigurasi
tetap dipakai dengan catatan eksplisit (bukan fallback diam-diam).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from mclab.data.connectors.file_import import load_bars_csv, load_deals_csv
from mclab.data.connectors.mt5_api import MT5Connector, check_mt5_status
from mclab.data.connectors.recorder_ea import (
    find_recorder_files,
    load_equity_snapshots,
    load_position_snapshots,
)

SOURCE_MT5 = "mt5_api"
SOURCE_FILE = "file_import"
SOURCE_RECORDER = "recorder_ea"


def configured_source(cfg: dict | None) -> str:
    connector = (cfg or {}).get("connector") or {}
    return connector.get("source") or SOURCE_MT5


def wants_recorder(cfg: dict | None) -> bool:
    """Snapshot Recorder EA dibutuhkan bila source recorder_ea atau floating.mode=recorder."""
    floating = (cfg or {}).get("floating") or {}
    return configured_source(cfg) == SOURCE_RECORDER or floating.get("mode") == "recorder"


def resolve_source(cfg: dict | None, *, deals_path: str | None = None) -> dict[str, Any]:
    """Tentukan sumber efektif: {source, notice, mt5}."""
    source = configured_source(cfg)
    status = check_mt5_status()
    if source == SOURCE_FILE:
        return {"source": SOURCE_FILE, "notice": None, "mt5": status, "recorder": wants_recorder(cfg)}
    if source == SOURCE_RECORDER:
        if deals_path:
            return {
                "source": SOURCE_FILE,
                "notice": f"recorder_ea merekam snapshot equity/posisi; deals/bar dibaca dari CSV: {deals_path}",
                "mt5": status,
                "recorder": True,
            }
        if status["available"]:
            return {
                "source": SOURCE_MT5,
                "notice": (
                    "recorder_ea: deals/bar dibaca dari terminal MT5; snapshot equity/posisi dicari di folder data"
                ),
                "mt5": status,
                "recorder": True,
            }
        raise ValueError(
            "recorder_ea hanya merekam snapshot equity/posisi; deals/bar tetap butuh berkas CSV "
            "(isi path deals di panel SUMBER DATA atau jalankan dengan --deals)"
        )
    if source != SOURCE_MT5:
        raise ValueError(f"connector.source tidak dikenal: {source}")
    if status["available"]:
        return {"source": SOURCE_MT5, "notice": None, "mt5": status, "recorder": wants_recorder(cfg)}
    if deals_path:
        return {
            "source": SOURCE_FILE,
            "notice": f"MT5 tidak tersedia ({status['detail']}); memakai berkas CSV: {deals_path}",
            "mt5": status,
            "recorder": wants_recorder(cfg),
        }
    return {"source": SOURCE_MT5, "notice": None, "mt5": status, "recorder": wants_recorder(cfg)}


def history_window(cfg: dict | None, now=None) -> tuple[pd.Timestamp, pd.Timestamp]:
    now_ts = pd.Timestamp(now or datetime.now())
    lookback = int(((cfg or {}).get("history") or {}).get("lookback_days") or 365)
    start = now_ts - timedelta(days=lookback)
    end = now_ts + timedelta(days=1)
    return start, end


def load_inputs(
    cfg: dict,
    *,
    deals_path: str | None = None,
    bars_path: str | None = None,
    balance_now: float | None = None,
    emit=None,
    mt5_connector: MT5Connector | None = None,
    now=None,
) -> dict[str, Any]:
    """Muat deals/bars sesuai `connector.source`.

    Hasil: {deals, bars, balance_now, source, notice}. Gagal harus keras:
    bila MT5 tidak tersedia dan tidak ada CSVs, ValueError menyebut `--deals`.
    `emit` opsional dipanggil dengan (stage, pct, msg).
    """
    decision = resolve_source(cfg, deals_path=deals_path)
    source = decision["source"]
    notice = decision["notice"]
    if emit is not None and notice:
        emit("LOADING_DATA", 5, notice)
    if source == SOURCE_MT5 and not decision["mt5"]["available"]:
        raise ValueError(
            f"MT5 tidak tersedia: {decision['mt5']['detail']}; "
            "sediakan berkas CSV di panel SUMBER DATA (atau jalankan dengan --deals)"
        )
    if source == SOURCE_FILE:
        if not deals_path:
            raise ValueError(
                "sumber data file_import butuh path deals CSV; isi di panel SUMBER DATA (atau jalankan dengan --deals)"
            )
        if emit is not None:
            emit("LOADING_DATA", 5, f"file_import: memuat deals {deals_path}")
        deals = load_deals_csv(deals_path)
        bars = load_bars_csv(bars_path) if bars_path else None
        out = {"deals": deals, "bars": bars, "balance_now": balance_now, "source": source, "notice": notice}
        if decision.get("recorder"):
            out["recorder"] = _load_recorder_snapshots(Path(deals_path).parent)
        return out

    symbol = cfg.get("symbol")
    if not symbol:
        raise ValueError("mt5_api butuh parameter 'symbol' di config")
    connector = mt5_connector or MT5Connector(symbol=symbol)
    start, end = history_window(cfg, now=now)
    if emit is not None:
        emit("LOADING_DATA", 5, f"mt5_api: membaca riwayat {symbol} {start:%Y-%m-%d}..{end:%Y-%m-%d} dari terminal")
    deals = connector.deals(symbol, start, end)
    bars = connector.bars(symbol, cfg.get("timeframe") or "M15", start, end)
    if bars is not None and len(bars) == 0:
        bars = None
    if balance_now is None:
        balance_now = connector.account_info().get("balance")
    out = {
        "deals": deals,
        "bars": bars,
        "balance_now": balance_now,
        "source": SOURCE_MT5,
        "notice": notice,
    }
    if decision.get("recorder"):
        out["recorder"] = _load_recorder_snapshots(Path(deals_path).parent if deals_path else Path("data"))
    return out


def _load_recorder_snapshots(directory: Path) -> dict[str, pd.DataFrame | None]:
    files = find_recorder_files(directory)
    out: dict[str, pd.DataFrame | None] = {"equity": None, "positions": None}
    if "equity" in files:
        out["equity"] = load_equity_snapshots(files["equity"])
    if "positions" in files:
        out["positions"] = load_position_snapshots(files["positions"])
    return out
