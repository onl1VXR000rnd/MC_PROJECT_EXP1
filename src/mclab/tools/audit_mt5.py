"""Audit riwayat deal MT5: E-15 (rekonsiliasi) dan E-22 (ringkasan per magic).

W1-S2 PRD-Final Scope Plan. Panggilan MT5 hanya lewat konektor read-only
`mt5_api` (D-36). Semua temuan dilaporkan apa adanya: data yang tidak ada
menghasilkan INSUFFICIENT_DATA, bukan angka karangan.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from mclab.data.contracts import DEALS_COLUMNS

_NUMERIC_COLUMNS = (
    "type",
    "entry",
    "magic",
    "position_id",
    "volume",
    "price",
    "commission",
    "swap",
    "profit",
    "fee",
)
_TRADE_ENTRIES = (0, 1, 2, 3)
_TRADE_TYPES = (0, 1)
_BALANCE_TYPE = 2
_VALID_MODES = {"demo", "live", "contest", "real", "0", "1", "2"}


def _finding(code: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"code": code, "severity": severity, "message": message}
    out.update(extra)
    return out


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is pd.NA or value is pd.NaT:
        return None
    return value


def _write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_jsonable(payload), ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return path


def _parse_today(value: Any) -> date:
    if value is None:
        return datetime.now(UTC).date()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    try:
        return datetime.strptime(text, "%Y%m%d").date()
    except ValueError as exc:
        raise ValueError(f"tanggal tidak valid (pakai YYYY-MM-DD atau YYYYMMDD): {value!r}") from exc


def _resolve_output_path(out_arg: str | Path | None, stem: str, today: date, suffix: str = "") -> Path:
    if out_arg is None or str(out_arg) == "":
        return Path("runs") / "verify" / f"{stem}{suffix}.json"
    p = Path(out_arg)
    if p.suffix.lower() == ".json":
        return p.with_name(f"{p.stem}{suffix}.json")
    return p / f"{stem}{suffix}.json"


def _coerce_deals(deals: Any) -> tuple[pd.DataFrame | None, list[dict[str, Any]], bool]:
    """Kembalikan (frame, findings, structured_failure)."""
    findings: list[dict[str, Any]] = []
    if deals is None:
        return None, [_finding("deals_missing", "error", "deals tidak diberikan")], True
    if isinstance(deals, pd.DataFrame):
        df = deals.copy()
    elif isinstance(deals, (list, tuple)) and (not deals or isinstance(deals[0], dict)):
        df = pd.DataFrame(list(deals))
    else:
        return (
            None,
            [
                _finding(
                    "invalid_deals_input", "error", f"deals harus DataFrame/list dict, dapat {type(deals).__name__}"
                )
            ],
            True,
        )

    missing = [c for c in DEALS_COLUMNS if c not in df.columns]
    if missing:
        if "magic" in missing:
            findings.append(
                _finding("missing_magic_column", "error", "kolom wajib 'magic' tidak ada pada deal history")
            )
        findings.append(_finding("missing_columns", "error", f"kolom deal wajib tidak ada: {', '.join(missing)}"))
        return df, findings, True

    if len(df) == 0:
        return df, findings, False

    df = df.reset_index(drop=True)
    time_raw = df["time"]
    if pd.api.types.is_numeric_dtype(time_raw):
        df["time"] = pd.to_datetime(time_raw, unit="s", errors="coerce")
    else:
        df["time"] = pd.to_datetime(time_raw, errors="coerce")
    bad_time = int(df["time"].isna().sum())
    if bad_time:
        findings.append(_finding("invalid_time", "error", f"{bad_time} deal punya waktu yang tidak bisa diparse"))

    for col in _NUMERIC_COLUMNS:
        raw = df[col]
        converted = pd.to_numeric(raw, errors="coerce")
        bad = converted.isna()
        if bad.any():
            findings.append(
                _finding(
                    "non_numeric_values",
                    "error",
                    f"kolom '{col}' punya {int(bad.sum())} nilai non-numerik/kosong",
                    column=col,
                    count=int(bad.sum()),
                )
            )
        df[col] = converted
    df["symbol"] = df["symbol"].fillna("").astype(str)
    df["comment"] = df["comment"].fillna("").astype(str)
    return df, findings, False


def _net(df: pd.DataFrame) -> pd.Series:
    return (
        df["profit"].astype(float) + df["commission"].astype(float) + df["swap"].astype(float) + df["fee"].astype(float)
    )


def _empty_e15(status: str, findings: list[dict[str, Any]], summary: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"check": "E-15", "status": status, "findings": findings, "summary": summary or {}}


def audit_e15(deals: pd.DataFrame | list[dict] | None, account: dict | None = None) -> dict[str, Any]:
    """Audit E-15: kolom deal, posisi tertutup, balance operasi, rekonsiliasi akun.

    Mengembalikan dict dengan `status` PASS/FAIL/INSUFFICIENT_DATA, `findings`,
    dan `summary`. Tidak mengisi data yang hilang.
    """
    df, findings, structured_failure = _coerce_deals(deals)
    if structured_failure:
        return _empty_e15("FAIL", findings, {"n_deals": 0 if df is None else len(df)})
    if df is None or len(df) == 0:
        return _empty_e15(
            "INSUFFICIENT_DATA",
            [*findings, _finding("no_deals", "info", "tidak ada deal pada riwayat yang diberikan")],
            {"n_deals": 0},
        )
    if any(f["severity"] == "error" for f in findings):
        return _empty_e15("FAIL", findings, {"n_deals": len(df)})

    from mclab.data.ledger import assemble_positions

    n_deals = len(df)
    balance_mask = df["type"].astype(int) == _BALANCE_TYPE
    trade_mask = (~balance_mask) & df["entry"].isin(_TRADE_ENTRIES) & df["symbol"].ne("")
    trade_deals = df.loc[trade_mask].copy()
    balance_deals = df.loc[balance_mask].copy()

    if df["magic"].isna().any():
        findings.append(_finding("missing_magic_values", "error", "ada deal dengan magic kosong/null"))
    if balance_deals.empty:
        findings.append(
            _finding(
                "no_balance_operations",
                "warning",
                "tidak ada deal tipe balance (deposit/withdrawal) pada riwayat",
            )
        )

    try:
        positions, counts = assemble_positions(df)
    except Exception as exc:  # kegagalan perakitan harus terlihat dan gagal keras
        findings.append(_finding("ledger_assembly_failed", "error", f"assemble_positions gagal: {exc}"))
        return _empty_e15("FAIL", findings, {"n_deals": n_deals})

    n_closed = len(positions)
    dropped = int(counts.get("positions_dropped_no_entry_in_window", 0))
    if dropped:
        findings.append(
            _finding(
                "history_incomplete_no_entry",
                "error",
                f"{dropped} posisi tertutup tidak punya deal entry pada jendela riwayat",
                count=dropped,
            )
        )

    if n_closed == 0:
        findings.append(_finding("no_closed_positions", "info", "tidak ada posisi tertutup yang bisa direkonsiliasi"))
        summary = {
            "n_deals": n_deals,
            "n_trade_deals": len(trade_deals),
            "n_balance_ops": len(balance_deals),
            "n_positions_closed": 0,
            "positions_still_open": int(counts.get("positions_still_open", 0)),
            "positions_dropped_no_entry_in_window": dropped,
        }
        return _empty_e15("INSUFFICIENT_DATA", findings, summary)

    closed_ids = set(positions["position_id"].tolist())
    closed_deals = trade_deals.loc[trade_deals["position_id"].isin(closed_ids)]
    net_closed_deals = float(_net(closed_deals).sum()) if len(closed_deals) else 0.0
    ledger_net = float(positions["net_pnl"].astype(float).sum()) if "net_pnl" in positions else net_closed_deals
    ledger_diff = ledger_net - net_closed_deals
    if abs(ledger_diff) > 1e-6:
        findings.append(
            _finding(
                "ledger_deal_mismatch",
                "error",
                f"total net ledger ({ledger_net:.6f}) tidak sama dengan jumlah net deal posisi tertutup "
                f"({net_closed_deals:.6f}); selisih {ledger_diff:.6f}",
                ledger_net=ledger_net,
                deal_net=net_closed_deals,
                difference=ledger_diff,
            )
        )

    total_commission = float(trade_deals["commission"].astype(float).sum()) if len(trade_deals) else 0.0
    total_swap = float(trade_deals["swap"].astype(float).sum()) if len(trade_deals) else 0.0
    total_fee = float(trade_deals["fee"].astype(float).sum()) if len(trade_deals) else 0.0
    total_profit = float(trade_deals["profit"].astype(float).sum()) if len(trade_deals) else 0.0
    total_net_trade = float(_net(trade_deals).sum()) if len(trade_deals) else 0.0
    balance_ops_total = float(balance_deals["profit"].astype(float).sum()) if len(balance_deals) else 0.0
    if len(balance_deals) and "commission" in balance_deals:
        balance_ops_total += float(balance_deals["commission"].astype(float).sum())
        balance_ops_total += float(balance_deals["swap"].astype(float).sum())
        balance_ops_total += float(balance_deals["fee"].astype(float).sum())

    magic_distribution: dict[str, dict[str, Any]] = {}
    if len(positions):
        positions = positions.copy()
        positions["magic_key"] = positions["magic"].fillna(-1).astype(int).astype(str)
        for magic_key, sub in positions.groupby("magic_key", sort=True):
            vol = sub["volume"].astype(float)
            magic_distribution[str(magic_key)] = {
                "n_positions": len(sub),
                "volume_total": float(vol.sum()),
                "volume_mean": float(vol.mean()),
                "volume_min": float(vol.min()),
                "volume_max": float(vol.max()),
                "net_pnl": float(sub["net_pnl"].astype(float).sum()) if "net_pnl" in sub else 0.0,
            }

    account_info: dict[str, Any] = {}
    account_reconciliation: dict[str, Any] = {"status": "INSUFFICIENT_DATA"}
    if not isinstance(account, dict) or not account:
        findings.append(
            _finding(
                "account_missing", "warning", "account_info tidak diberikan; rekonsiliasi saldo akun tidak lengkap"
            )
        )
    else:
        for key, val in account.items():
            account_info[str(key)] = _jsonable(val)
        mode = account.get("mode", account.get("trade_mode"))
        if mode is not None and str(mode).strip().lower() not in _VALID_MODES:
            findings.append(_finding("account_mode_invalid", "error", f"mode akun tidak dikenal: {mode!r}"))
        balance_raw = account.get("balance")
        if balance_raw is not None:
            try:
                balance = float(balance_raw)
                if not math.isfinite(balance) or balance < 0:
                    raise ValueError("balance tidak finite/negatif")
            except (TypeError, ValueError) as exc:
                findings.append(_finding("invalid_account_balance", "error", f"balance akun tidak valid: {exc}"))
                balance = None
        else:
            balance = None

        account_reconciliation = {
            "status": "INSUFFICIENT_DATA",
            "account_balance": balance,
            "balance_ops_total": balance_ops_total,
            "trade_net_total": total_net_trade,
        }
        if balance is not None:
            initial_raw = None
            for key in ("initial_balance", "starting_balance", "balance_start"):
                if key in account:
                    initial_raw = account[key]
                    break
            if initial_raw is not None:
                try:
                    initial = float(initial_raw)
                except (TypeError, ValueError) as exc:
                    findings.append(
                        _finding("invalid_account_initial_balance", "error", f"initial balance tidak valid: {exc}")
                    )
                    initial = None
                if initial is not None:
                    expected = initial + balance_ops_total + total_net_trade
                    diff = balance - expected
                    account_reconciliation.update(
                        {
                            "initial_balance": initial,
                            "expected_balance": expected,
                            "difference": diff,
                        }
                    )
                    tol = max(0.01, abs(balance) * 1e-9)
                    if abs(diff) > tol:
                        account_reconciliation["status"] = "FAIL"
                        findings.append(
                            _finding(
                                "account_balance_mismatch",
                                "error",
                                f"balance akun ({balance:.6f}) != initial + balance ops + net trade "
                                f"({expected:.6f}); selisih {diff:.6f}",
                                difference=diff,
                            )
                        )
                    else:
                        account_reconciliation["status"] = "PASS"
            elif balance_deals is not None and len(balance_deals) > 0:
                expected = balance_ops_total + total_net_trade
                diff = balance - expected
                account_reconciliation.update({"expected_balance_no_initial": expected, "difference": diff})
                tol = max(0.01, abs(balance) * 1e-9)
                if abs(diff) <= tol:
                    account_reconciliation["status"] = "PASS"
                else:
                    account_reconciliation["status"] = "FAIL"
                    findings.append(
                        _finding(
                            "account_balance_mismatch",
                            "error",
                            f"balance akun ({balance:.6f}) != jumlah balance ops + net trade ({expected:.6f}); "
                            f"selisih {diff:.6f} (riwayat deal mungkin terpotong)",
                            difference=diff,
                        )
                    )
            else:
                account_reconciliation["status"] = "UNVERIFIED"
                findings.append(
                    _finding(
                        "account_balance_unverified",
                        "warning",
                        "tidak ada balance operation pada riwayat; saldo awal akun tidak bisa dibuktikan",
                    )
                )

    summary = {
        "n_deals": n_deals,
        "n_trade_deals": len(trade_deals),
        "n_balance_ops": len(balance_deals),
        "n_positions_closed": n_closed,
        "positions_still_open": int(counts.get("positions_still_open", 0)),
        "positions_dropped_no_entry_in_window": dropped,
        "total_profit": total_profit,
        "total_commission": total_commission,
        "total_swap": total_swap,
        "total_fee": total_fee,
        "total_net_trade": total_net_trade,
        "total_realized_closed": ledger_net,
        "ledger_diff": ledger_diff,
        "balance_ops_total": balance_ops_total,
        "magic_distribution": magic_distribution,
        "symbols": sorted({str(s) for s in trade_deals["symbol"].unique() if str(s)}),
        "account": account_info,
        "account_reconciliation": account_reconciliation,
    }
    status = "FAIL" if any(f["severity"] == "error" for f in findings) else "PASS"
    return _empty_e15(status, findings, summary)


def audit_e22(deals: pd.DataFrame | list[dict] | None) -> dict[str, Any]:
    """Audit E-22 versi data deal saja: ringkasan per magic untuk bahan audit EA.

    Uji arah penuh E-22 (horizon, permutasi, FDR) membutuhkan bar dan dijalankan
    di gelombang W6; di sini hanya statistik deal yang benar-benar tersedia.
    """
    df, findings, structured_failure = _coerce_deals(deals)
    if structured_failure:
        return {"check": "E-22", "status": "FAIL", "findings": findings, "summary": {"rows": []}}
    if df is None or len(df) == 0:
        return {
            "check": "E-22",
            "status": "INSUFFICIENT_DATA",
            "findings": [_finding("no_deals", "info", "tidak ada deal untuk audit E-22")],
            "summary": {"rows": []},
        }
    if any(f["severity"] == "error" for f in findings):
        return {"check": "E-22", "status": "FAIL", "findings": findings, "summary": {"rows": []}}

    from mclab.data.ledger import assemble_positions

    try:
        positions, _ = assemble_positions(df)
    except Exception as exc:
        return {
            "check": "E-22",
            "status": "FAIL",
            "findings": [_finding("ledger_assembly_failed", "error", f"assemble_positions gagal: {exc}")],
            "summary": {"rows": []},
        }

    if len(positions) == 0:
        findings.append(_finding("no_closed_positions", "info", "tidak ada posisi tertutup untuk audit E-22"))
        return {"check": "E-22", "status": "INSUFFICIENT_DATA", "findings": findings, "summary": {"rows": []}}

    rows: list[dict[str, Any]] = []
    pos = positions.copy()
    pos["magic_key"] = pos["magic"].fillna(-1).astype(int)
    for magic, sub in pos.groupby("magic_key", sort=True):
        pnl = sub["net_pnl"].astype(float)
        volume = sub["volume"].astype(float)
        n = len(sub)
        wins = int((pnl > 0).sum())
        holding_minutes = None
        if "open_time" in sub and "close_time" in sub:
            delta = pd.to_datetime(sub["close_time"]) - pd.to_datetime(sub["open_time"])
            mins = delta.dt.total_seconds() / 60.0
            if mins.notna().any():
                holding_minutes = float(mins.median())
        rows.append(
            {
                "magic": int(magic),
                "n_positions": n,
                "n_eff": n,
                "hit_rate": float(wins / n) if n else None,
                "mean_pnl": float(pnl.mean()) if n else None,
                "median_pnl": float(pnl.median()) if n else None,
                "total_pnl": float(pnl.sum()),
                "volume_total": float(volume.sum()),
                "median_holding_minutes": holding_minutes,
                "symbols": sorted({str(s) for s in sub["symbol"].unique() if str(s)}),
            }
        )
    if len(positions) < 2:
        findings.append(_finding("small_sample", "warning", "kurang dari 2 posisi tertutup; ringkasan belum stabil"))
    findings.append(
        _finding(
            "e22_direction_audit_deferred",
            "info",
            "audit arah penuh E-22 membutuhkan bar/horizon; ringkasan ini hanya statistik deal per magic",
        )
    )
    status = "FAIL" if any(f["severity"] == "error" for f in findings) else "PASS"
    return {
        "check": "E-22",
        "status": status,
        "findings": findings,
        "summary": {"rows": rows, "n_positions": len(positions)},
    }


def add_parser(subparsers) -> Any:
    p = subparsers.add_parser(
        "audit-mt5",
        help="Audit riwayat deal MT5 (E-15, E-22) dan tulis JSON + evidence",
        description=(
            "Audit E-15: kolom magic, posisi tertutup, balance operation, rekonsiliasi P&L/akun. "
            "Audit E-22 versi deal bila data cukup. Sumber: MT5 read-only atau --deals CSV."
        ),
        epilog=(
            "Examples:\n"
            "  mclab audit-mt5 --deals data/deals.csv --account account.json --json\n"
            "  mclab audit-mt5 --symbol XAUUSD --magic 1001 --start 2026-09-01 --out runs/verify"
        ),
        formatter_class=__import__("argparse").RawDescriptionHelpFormatter,
    )
    p.add_argument("--deals", default=None, help="CSV deal (file_import); tanpa ini pakai MT5 read-only")
    p.add_argument("--account", default=None, help="JSON berisi account_info (opsional)")
    p.add_argument("--symbol", default=None, help="filter simbol (dan nama simbol MT5)")
    p.add_argument("--magic", type=int, default=None, help="filter magic number")
    p.add_argument("--start", default=None, help="filter awal waktu deal (ISO)")
    p.add_argument("--end", default=None, help="filter akhir waktu deal (ISO)")
    p.add_argument("--out", default="runs/verify", help="folder atau berkas JSON keluaran (default: runs/verify)")
    p.add_argument("--today", default=None, help="tanggal untuk nama berkas (YYYY-MM-DD)")
    p.add_argument("--json", action="store_true", help="keluarkan JSON ke stdout")
    p.set_defaults(func=run)
    return p


def _filter_deals(df: pd.DataFrame, args) -> tuple[pd.DataFrame, dict[str, Any]]:
    work = df.copy()
    filters: dict[str, Any] = {
        "symbol": getattr(args, "symbol", None),
        "magic": getattr(args, "magic", None),
        "start": getattr(args, "start", None),
        "end": getattr(args, "end", None),
    }
    if "type" in work.columns:
        is_balance = pd.to_numeric(work["type"], errors="coerce") == _BALANCE_TYPE
    else:
        is_balance = pd.Series(False, index=work.index)
    mask = pd.Series(True, index=work.index)
    symbol = getattr(args, "symbol", None)
    if symbol is not None and "symbol" in work.columns:
        mask &= (work["symbol"].astype(str) == str(symbol)) | is_balance
    magic = getattr(args, "magic", None)
    if magic is not None and "magic" in work.columns:
        magic_vals = pd.to_numeric(work["magic"], errors="coerce")
        mask &= (magic_vals == int(magic)) | is_balance
    if "time" in work.columns:
        times = pd.to_datetime(work["time"], errors="coerce")
        start = getattr(args, "start", None)
        end = getattr(args, "end", None)
        if start is not None:
            mask &= times >= pd.Timestamp(start)
        if end is not None:
            mask &= times <= pd.Timestamp(end)
    work = work.loc[mask].reset_index(drop=True)
    return work, filters


def run(args) -> int:
    today = _parse_today(getattr(args, "today", None))
    source = "csv" if getattr(args, "deals", None) else "mt5_api"
    account: dict[str, Any] | None = None
    load_warnings: list[dict[str, Any]] = []

    if getattr(args, "account", None):
        p = Path(args.account)
        if not p.is_file():
            raise FileNotFoundError(f"audit-mt5: berkas account tidak ditemukan: {p}")
        try:
            account = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"audit-mt5: JSON account tidak valid di {p}: {exc}") from exc
        if not isinstance(account, dict):
            raise ValueError("audit-mt5: isi JSON account harus objek")

    connector = None
    if getattr(args, "deals", None):
        path = Path(args.deals)
        if not path.is_file():
            raise FileNotFoundError(f"audit-mt5: berkas deals tidak ditemukan: {path}")
        df = pd.read_csv(path)
    else:
        from mclab.data.connectors.mt5_api import MT5Connector, MT5DataError, MT5UnavailableError

        connector = MT5Connector(getattr(args, "symbol", None))
        try:
            df = connector.deals(
                getattr(args, "symbol", None), start=getattr(args, "start", None), end=getattr(args, "end", None)
            )
        except (MT5UnavailableError, MT5DataError) as exc:
            print(f"error: audit-mt5 gagal membaca MT5: {exc}; sediakan --deals CSV", file=sys.stderr)
            return 1

    if getattr(args, "deals", None):
        df, filters = _filter_deals(df, args)
    else:
        filters = {
            "symbol": getattr(args, "symbol", None),
            "magic": getattr(args, "magic", None),
            "start": getattr(args, "start", None),
            "end": getattr(args, "end", None),
        }
        if getattr(args, "magic", None) is not None:
            df, _ = _filter_deals(df, args)

    if account is None and connector is not None:
        try:
            account = connector.account_info()
        except Exception as exc:  # akun opsional: catat sebagai temuan, bukan data karangan
            load_warnings.append(_finding("account_info_failed", "warning", f"account_info MT5 gagal dibaca: {exc}"))
            account = None

    e15 = audit_e15(df, account)
    e22 = audit_e22(df)
    if load_warnings:
        e15["findings"] = list(load_warnings) + list(e15.get("findings", []))
        if any(f.get("severity") == "error" for f in e15["findings"]):
            e15["status"] = "FAIL"

    combined_findings = [{"audit": "E-15", **f} for f in e15.get("findings", [])]
    combined_findings += [{"audit": "E-22", **f} for f in e22.get("findings", [])]

    if e15["status"] == "FAIL" or e22["status"] == "FAIL":
        status = "FAIL"
    elif e15["status"] == "INSUFFICIENT_DATA":
        status = "INSUFFICIENT_DATA"
    else:
        status = "PASS"

    stem = f"audit-mt5-{today.strftime('%Y%m%d')}"
    result_path = _resolve_output_path(getattr(args, "out", None), stem, today)
    evidence_path = _resolve_output_path(getattr(args, "out", None), stem, today, suffix=".evidence")

    result: dict[str, Any] = {
        "command": "audit-mt5",
        "date": today.strftime("%Y%m%d"),
        "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": source,
        "filters": filters,
        "status": status,
        "outcome": status,
        "e15": e15,
        "e22": e22,
        "findings": combined_findings,
        "artifacts": {"result": str(result_path), "evidence": str(evidence_path)},
    }
    _write_json(result_path, result)

    from mclab.evidence import build_evidence, write_evidence

    inputs = {
        "source": source,
        "filters": filters,
        "n_deals": len(df) if isinstance(df, pd.DataFrame) else 0,
        "deals_path": getattr(args, "deals", None),
    }
    ev = build_evidence(
        "verification",
        stem,
        inputs=_jsonable(inputs),
        outcome=status,
        findings=_jsonable(combined_findings),
        artifacts=[str(result_path), str(evidence_path)],
    )
    write_evidence(ev, evidence_path)

    if getattr(args, "json", False):
        print(json.dumps(_jsonable(result), ensure_ascii=False, indent=2))
    else:
        print(f"audit-mt5 {today.strftime('%Y%m%d')}: {status}")
        print(f"  E-15: {e15['status']}  E-22: {e22['status']}")
        for f in combined_findings:
            print(f"  [{f.get('severity', 'info')}] {f.get('audit', '')} {f.get('code', '')}: {f.get('message', '')}")
        print(f"  hasil: {result_path}")
        print(f"  evidence: {evidence_path}")
    return 1 if status == "FAIL" else 0
