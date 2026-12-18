"""Verifikasi M3 di PC Windows: SPK-01/02/04/06 + audit E-15 (W1-S1).

Hanya membaca lewat konektor `mt5_api` (D-36); tidak ada fungsi trading.
Cek jujur: PASS/FAIL/NOT_AVAILABLE per cek; ketiadaan Windows/MT5 menghasilkan
NOT_AVAILABLE dan outcome NOT_DEMONSTRATED, bukan PASS karangan.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

_SPAWN_CACHE: dict[int, list[float]] | None = None


def _finding(code: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"code": code, "severity": severity, "message": message}
    out.update(extra)
    return out


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (datetime,)):
        return value.isoformat()
    if type(value).__module__.startswith("pandas"):
        if type(value).__name__ == "Timestamp":
            return value.isoformat()
        if hasattr(value, "item"):
            value = value.item()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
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


def _resolve_output_path(out_arg: str | Path | None, stem: str, suffix: str = "") -> Path:
    if out_arg is None or str(out_arg) == "":
        return Path("runs") / "verify" / f"{stem}{suffix}.json"
    p = Path(out_arg)
    if p.suffix.lower() == ".json":
        return p.with_name(f"{p.stem}{suffix}.json")
    return p / f"{stem}{suffix}.json"


def _spawn_probe(seed: int) -> float:
    """Fungsi tingkat modul (aman untuk spawn) yang harus deterministik."""
    import hashlib

    digest = hashlib.sha256(f"mclab-spk02-{int(seed)}".encode()).digest()
    total = 0.0
    for idx, byte in enumerate(digest):
        total += (byte / 255.0 - 0.5) * math.sin(idx + 1)
    return round(total, 12)


def _spawn_determinism() -> dict[str, Any]:
    """Jalankan probe identik pada 1/2/3 worker dengan start method spawn."""
    global _SPAWN_CACHE
    if _SPAWN_CACHE is not None:
        results = {w: list(_SPAWN_CACHE[w]) for w in (1, 2, 3)}
        return {
            "status": "PASS",
            "detail": "spawn determinisme 1/2/3 worker identik (cache proses)",
            "results": results,
            "deterministic": True,
            "findings": [],
        }
    seeds = list(range(6))
    results: dict[int, list[float]] = {}
    try:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor

        ctx = mp.get_context("spawn")
        for workers in (1, 2, 3):
            with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
                results[workers] = list(ex.map(_spawn_probe, seeds))
    except Exception as exc:  # spawn gagal harus terlihat, bukan dianggap lulus
        return {
            "status": "FAIL",
            "detail": f"spawn worker gagal: {type(exc).__name__}: {exc}",
            "findings": [_finding("spawn_failed", "error", f"spawn worker gagal: {type(exc).__name__}: {exc}")],
        }

    baseline = results[1]
    deterministic = all(results[w] == baseline for w in (2, 3))
    if deterministic:
        _SPAWN_CACHE = {w: list(results[w]) for w in (1, 2, 3)}
        return {
            "status": "PASS",
            "detail": "hasil identik untuk 1, 2, 3 worker dengan start method spawn",
            "results": results,
            "deterministic": True,
            "findings": [],
        }
    return {
        "status": "FAIL",
        "detail": "hasil 1/2/3 worker tidak identik",
        "results": results,
        "deterministic": False,
        "findings": [_finding("spawn_nondeterministic", "error", "hasil 1/2/3 worker spawn tidak identik")],
    }


def _dst_rule_check() -> dict[str, Any]:
    """Periksa aturan server_time ny_close_plus7 pada musim dingin/panas."""
    try:
        import pandas as pd

        from mclab.data.servertime import server_to_utc

        naive = pd.Series(pd.to_datetime(["2026-01-15 12:00:00", "2026-07-15 12:00:00"]))
        utc = server_to_utc(naive, {"type": "ny_close_plus7"})
        expected = pd.Series(pd.to_datetime(["2026-01-15 10:00:00", "2026-07-15 09:00:00"]))
        ok = bool((utc == expected).all())
        if not ok:
            return {
                "status": "FAIL",
                "detail": "konversi DST ny_close_plus7 tidak sesuai (harus selisih 1 jam musim panas)",
                "findings": [
                    _finding(
                        "dst_rule_mismatch",
                        "error",
                        f"server_to_utc ny_close_plus7 menghasilkan {utc.tolist()!r}, diharapkan {expected.tolist()!r}",
                    )
                ],
            }
        return {"status": "PASS", "detail": "aturan DST dingin/panas konsisten", "findings": []}
    except Exception as exc:
        return {
            "status": "FAIL",
            "detail": f"cek aturan DST gagal: {type(exc).__name__}: {exc}",
            "findings": [_finding("dst_check_failed", "error", f"cek aturan DST gagal: {exc}")],
        }


def _check_spk01(deals: Any, account: dict | None) -> tuple[dict[str, Any], dict[str, Any]]:
    from mclab.tools.audit_mt5 import audit_e15

    if deals is None:
        finding = _finding("deals_unavailable", "warning", "riwayat deal tidak tersedia")
        return (
            {
                "id": "SPK-01",
                "name": "kolom_deal_dan_rekonsiliasi",
                "status": "NOT_AVAILABLE",
                "detail": "riwayat deal tidak tersedia",
                "findings": [finding],
            },
            {"check": "E-15", "status": "INSUFFICIENT_DATA", "findings": [finding], "summary": {}},
        )

    try:
        n = len(deals)
    except TypeError:
        n = 0
    if n == 0:
        finding = _finding("no_deals", "warning", "riwayat deal kosong")
        return (
            {
                "id": "SPK-01",
                "name": "kolom_deal_dan_rekonsiliasi",
                "status": "NOT_AVAILABLE",
                "detail": "riwayat deal kosong; kolom/posisi belum bisa diverifikasi",
                "findings": [finding],
                "n_deals": 0,
            },
            {"check": "E-15", "status": "INSUFFICIENT_DATA", "findings": [finding], "summary": {"n_deals": 0}},
        )

    e15 = audit_e15(deals, account)
    if e15["status"] == "PASS":
        status = "PASS"
        detail = f"{n} deal; kolom lengkap, posisi tertutup dan balance operation konsisten"
    elif e15["status"] == "FAIL":
        status = "FAIL"
        detail = "audit E-15 menemukan ketidakcocokan"
    else:
        status = "NOT_AVAILABLE"
        detail = "data deal belum cukup untuk rekonsiliasi E-15"
    check = {
        "id": "SPK-01",
        "name": "kolom_deal_dan_rekonsiliasi",
        "status": status,
        "detail": detail,
        "findings": list(e15.get("findings", [])),
        "n_deals": n,
        "audit_e15_status": e15["status"],
    }
    return check, e15


def _check_spk04(connector: Any, symbol: str | None, available: bool) -> dict[str, Any]:
    if not available:
        return {
            "id": "SPK-04",
            "name": "offset_server_dan_dst",
            "status": "NOT_AVAILABLE",
            "detail": "MT5/Windows tidak tersedia",
            "findings": [_finding("mt5_unavailable", "warning", "SPK-04 butuh koneksi MT5 read-only")],
        }
    if connector is None:
        return {
            "id": "SPK-04",
            "name": "offset_server_dan_dst",
            "status": "NOT_AVAILABLE",
            "detail": "konektor MT5 tidak diberikan",
            "findings": [_finding("connector_missing", "warning", "SPK-04 butuh konektor MT5 read-only")],
        }
    if not symbol:
        return {
            "id": "SPK-04",
            "name": "offset_server_dan_dst",
            "status": "NOT_AVAILABLE",
            "detail": "simbol tidak diberikan; offset server tidak bisa dideteksi",
            "findings": [_finding("symbol_missing", "warning", "SPK-04 butuh --symbol")],
        }
    from mclab.data.connectors.mt5_api import MT5DataError, MT5UnavailableError
    from mclab.data.servertime import detect_server_offset_hours

    try:
        clock = connector.server_clock(symbol)
    except (MT5DataError, MT5UnavailableError) as exc:
        return {
            "id": "SPK-04",
            "name": "offset_server_dan_dst",
            "status": "NOT_AVAILABLE",
            "detail": f"tick server tidak tersedia (pasar tutup atau MT5 tidak tersedia): {exc}",
            "findings": [_finding("server_clock_unavailable", "warning", str(exc))],
        }
    except Exception as exc:
        return {
            "id": "SPK-04",
            "name": "offset_server_dan_dst",
            "status": "FAIL",
            "detail": f"server_clock gagal: {type(exc).__name__}: {exc}",
            "findings": [_finding("server_clock_failed", "error", f"server_clock gagal: {type(exc).__name__}: {exc}")],
        }

    findings: list[dict[str, Any]] = []
    server_epoch = clock.get("server_tick_epoch") if isinstance(clock, dict) else None
    utc_epoch = clock.get("utc_epoch") if isinstance(clock, dict) else None
    try:
        server_epoch_f = float(server_epoch)
        utc_epoch_f = float(utc_epoch)
        valid_epochs = (
            math.isfinite(server_epoch_f) and math.isfinite(utc_epoch_f) and server_epoch_f > 0 and utc_epoch_f > 0
        )
    except (TypeError, ValueError):
        server_epoch_f = None
        utc_epoch_f = None
        valid_epochs = False

    if not valid_epochs or server_epoch_f is None or utc_epoch_f is None:
        findings.append(_finding("invalid_server_clock", "error", f"tick/UTC epoch tidak valid: {clock!r}"))
        offset = None
    else:
        offset = detect_server_offset_hours(server_epoch_f, utc_epoch_f)
        if not math.isfinite(offset) or offset < -12.0 or offset > 14.0:
            findings.append(
                _finding(
                    "server_offset_implausible",
                    "error",
                    f"offset server {offset} jam di luar rentang wajar [-12, 14]",
                    offset_hours=offset,
                )
            )

    dst = _dst_rule_check()
    findings.extend(dst.get("findings", []))
    status = "FAIL" if findings else "PASS"
    return {
        "id": "SPK-04",
        "name": "offset_server_dan_dst",
        "status": status,
        "detail": (
            f"offset server {offset} jam; aturan DST {dst.get('status')}"
            if status == "PASS"
            else "cek tick server/DST menemukan masalah"
        ),
        "findings": findings,
        "offset_hours": offset,
        "server_tick_epoch": server_epoch_f,
        "utc_epoch": utc_epoch_f,
        "dst": dst,
    }


def _check_spk06(
    connector: Any,
    injected: bool,
    platform_name: str,
    python_version: tuple[int, ...] | None = None,
) -> dict[str, Any]:
    version_info = python_version or sys.version_info[:3]
    version_info = tuple(int(x) for x in version_info)
    python_ok = version_info >= (3, 13)
    findings: list[dict[str, Any]] = []
    if not python_ok:
        findings.append(
            _finding(
                "python_version_unsupported",
                "error",
                f"Python {'.'.join(map(str, version_info))} < 3.13 (requires-python proyek)",
            )
        )

    mt5_mod = getattr(connector, "_mt5_module", None) if connector is not None else None
    injected_module = injected and mt5_mod is not None
    package_installed = False
    if injected_module:
        package_installed = True
        package_source = "injected_fake_module"
    else:
        try:
            import importlib.util

            package_installed = importlib.util.find_spec("MetaTrader5") is not None
        except Exception:
            package_installed = False
        package_source = "installed" if package_installed else "missing"

    if platform_name != "win32" and not injected:
        return {
            "id": "SPK-06",
            "name": "versi_python_dan_paket_mt5",
            "status": "NOT_AVAILABLE",
            "detail": f"bukan Windows ({platform_name}); verifikasi native tidak bisa diklaim",
            "findings": [_finding("non_windows", "warning", f"platform {platform_name} bukan win32")],
            "python_version": ".".join(map(str, version_info)),
            "package_installed": package_installed,
        }

    if not package_installed and not injected_module:
        findings.append(
            _finding(
                "mt5_package_unavailable",
                "warning",
                "paket MetaTrader5 tidak terpasang/tidak ditemukan",
            )
        )

    if any(f["severity"] == "error" for f in findings):
        status = "FAIL"
    elif not package_installed:
        status = "NOT_AVAILABLE"
    else:
        status = "PASS"

    return {
        "id": "SPK-06",
        "name": "versi_python_dan_paket_mt5",
        "status": status,
        "detail": (f"Python {'.'.join(map(str, version_info))}; paket MetaTrader5 {package_source}"),
        "findings": findings,
        "python_version": ".".join(map(str, version_info)),
        "python_ok": python_ok,
        "package_installed": package_installed,
        "package_source": package_source,
    }


def verify_windows(
    connector: Any = None,
    deals: Any = None,
    symbol: str | None = None,
    today: Any = None,
    *,
    platform_name: str | None = None,
    account: dict | None = None,
) -> dict[str, Any]:
    """Jalankan SPK-01/02/04/06 + audit E-15 tanpa menulis berkas (fungsi murni).

    `connector` yang diberikan eksplisit (mis. `MT5Connector(..., mt5_module=fake)`)
    dipakai untuk simulasi unit di Linux; tanpa itu, di non-Windows atau tanpa
    MT5 semua cek berstatus NOT_AVAILABLE dan outcome NOT_DEMONSTRATED.
    """
    day = _parse_today(today)
    plat = platform_name or sys.platform
    is_windows = plat == "win32"
    injected = connector is not None or deals is not None

    # Tentukan ketersediaan MT5 / jendela verifikasi.
    unavailable_reason: str | None = None
    if not is_windows and not injected:
        unavailable_reason = f"platform {plat} bukan Windows; verifikasi native tidak tersedia"
    else:
        from mclab.data.mt5_status import check_mt5_status

        status = check_mt5_status()
        mt5_available = bool(status.get("available")) or injected
        if not mt5_available:
            unavailable_reason = str(status.get("detail", "MT5 tidak tersedia"))
        elif connector is None and deals is None:
            from mclab.data.connectors.mt5_api import MT5Connector

            connector = MT5Connector(symbol)

    # Muat akun dari konektor bila tidak diberikan; kegagalan dicatat, bukan dikarang.
    account_errors: list[dict[str, Any]] = []
    if account is None and connector is not None:
        try:
            account = connector.account_info()
        except Exception as exc:
            account = None
            account_errors.append(
                _finding("account_info_failed", "warning", f"account_info gagal dibaca: {type(exc).__name__}: {exc}")
            )

    checks: dict[str, dict[str, Any]] = {}
    e15: dict[str, Any]

    if unavailable_reason is not None:
        not_av_finding = _finding("not_available", "warning", unavailable_reason)
        for check_id, name in (
            ("SPK-01", "kolom_deal_dan_rekonsiliasi"),
            ("SPK-02", "determinisme_spawn_1_2_3_worker"),
            ("SPK-04", "offset_server_dan_dst"),
            ("SPK-06", "versi_python_dan_paket_mt5"),
        ):
            checks[check_id] = {
                "id": check_id,
                "name": name,
                "status": "NOT_AVAILABLE",
                "detail": unavailable_reason,
                "findings": [dict(not_av_finding)],
            }
        e15 = {
            "check": "E-15",
            "status": "INSUFFICIENT_DATA",
            "findings": [dict(not_av_finding)],
            "summary": {},
        }
    else:
        effective_deals = deals
        load_error: str | None = None
        if effective_deals is None and connector is not None:
            sym = symbol if symbol is not None else getattr(connector, "symbol", None)
            from mclab.data.connectors.mt5_api import MT5DataError, MT5UnavailableError

            try:
                effective_deals = connector.deals(sym)
            except (MT5DataError, MT5UnavailableError) as exc:
                load_error = str(exc)
                effective_deals = None
            except Exception as exc:
                load_error = f"{type(exc).__name__}: {exc}"
                effective_deals = None

        if load_error is not None:
            finding = _finding("deals_read_failed", "error", f"gagal membaca deal dari konektor: {load_error}")
            checks["SPK-01"] = {
                "id": "SPK-01",
                "name": "kolom_deal_dan_rekonsiliasi",
                "status": "FAIL",
                "detail": f"gagal membaca deal: {load_error}",
                "findings": [finding],
            }
            e15 = {"check": "E-15", "status": "INSUFFICIENT_DATA", "findings": [finding], "summary": {}}
        elif effective_deals is None:
            checks["SPK-01"], e15 = _check_spk01(None, account)
        else:
            try:
                checks["SPK-01"], e15 = _check_spk01(effective_deals, account)
            except Exception as exc:
                finding = _finding("spk01_failed", "error", f"verifikasi SPK-01 gagal: {type(exc).__name__}: {exc}")
                checks["SPK-01"] = {
                    "id": "SPK-01",
                    "name": "kolom_deal_dan_rekonsiliasi",
                    "status": "FAIL",
                    "detail": str(finding["message"]),
                    "findings": [finding],
                }
                e15 = {"check": "E-15", "status": "INSUFFICIENT_DATA", "findings": [finding], "summary": {}}
            if account_errors:
                checks["SPK-01"]["findings"] = list(checks["SPK-01"].get("findings", [])) + account_errors
                e15["findings"] = list(e15.get("findings", [])) + account_errors

        # SPK-02: determinisme spawn 1/2/3 worker.
        spawn = _spawn_determinism()
        checks["SPK-02"] = {
            "id": "SPK-02",
            "name": "determinisme_spawn_1_2_3_worker",
            "status": spawn["status"],
            "detail": spawn["detail"],
            "findings": spawn.get("findings", []),
            "deterministic": spawn.get("deterministic"),
            "results": spawn.get("results", {}),
            "windows_native": is_windows,
        }

        # SPK-04: symbol fallback dari connector/deals.
        sym_for_clock = symbol if symbol is not None else getattr(connector, "symbol", None) if connector else None
        if (
            not sym_for_clock
            and effective_deals is not None
            and hasattr(effective_deals, "columns")
            and "symbol" in effective_deals.columns
        ):
            vals = [str(s) for s in effective_deals["symbol"].dropna().unique() if str(s)]
            if vals:
                sym_for_clock = vals[0]
        checks["SPK-04"] = _check_spk04(connector, sym_for_clock, available=True)

        # SPK-06: versi Python + paket MetaTrader5.
        checks["SPK-06"] = _check_spk06(connector, injected=injected, platform_name=plat)

    statuses = [c["status"] for c in checks.values()]
    if "FAIL" in statuses:
        outcome = "FAIL"
    elif statuses and all(s == "PASS" for s in statuses) and e15.get("status") == "PASS":
        outcome = "PASS"
    else:
        outcome = "NOT_DEMONSTRATED"

    findings: list[dict[str, Any]] = []
    for check_id, check in checks.items():
        for f in check.get("findings", []):
            findings.append({"check": check_id, **f})
    if e15.get("status") != "PASS":
        for f in e15.get("findings", []):
            if not any(g.get("code") == f.get("code") and g.get("message") == f.get("message") for g in findings):
                findings.append({"check": "E-15", **f})

    check_list = []
    for check_id in ("SPK-01", "SPK-02", "SPK-04", "SPK-06"):
        if check_id in checks:
            check_list.append(checks[check_id])

    return {
        "command": "verify-windows",
        "date": day.strftime("%Y%m%d"),
        "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": plat,
        "windows_native": is_windows,
        "simulation": bool(injected and not is_windows),
        "symbol": symbol or (getattr(connector, "symbol", None) if connector is not None else None),
        "outcome": outcome,
        "status": outcome,
        "checks": checks,
        "check_list": check_list,
        "audit_e15": e15,
        "findings": findings,
    }


def add_parser(subparsers) -> Any:
    import argparse

    p = subparsers.add_parser(
        "verify-windows",
        help="Verifikasi M3 di PC Windows: SPK-01/02/04/06 + audit E-15",
        description=(
            "Satu perintah untuk SPK-01 (kolom & rekonsiliasi deal), SPK-02 (determinisme spawn 1/2/3 worker), "
            "SPK-04 (offset/DST server), SPK-06 (Python + paket MetaTrader5), dan audit E-15. "
            "Di non-Windows atau tanpa MT5, cek berstatus NOT_AVAILABLE dan outcome NOT_DEMONSTRATED."
        ),
        epilog=(
            "Examples:\n"
            "  mclab verify-windows --symbol XAUUSD --json\n"
            "  mclab verify-windows --deals data/deals.csv --out runs/verify"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--deals", default=None, help="CSV deal untuk SPK-01 offline (opsional)")
    p.add_argument("--account", default=None, help="JSON account_info (opsional)")
    p.add_argument("--symbol", default=None, help="simbol MT5 (default: simbol konektor)")
    p.add_argument("--platform", default=None, help="paksa nama platform (default: sys.platform)")
    p.add_argument("--out", default="runs/verify", help="folder atau berkas JSON keluaran (default: runs/verify)")
    p.add_argument("--today", default=None, help="tanggal untuk nama berkas (YYYY-MM-DD)")
    p.add_argument("--json", action="store_true", help="keluarkan JSON ke stdout")
    p.set_defaults(func=run)
    return p


def run(args) -> int:
    import pandas as pd

    today = _parse_today(getattr(args, "today", None))
    deals = None
    if getattr(args, "deals", None):
        path = Path(args.deals)
        if not path.is_file():
            raise FileNotFoundError(f"verify-windows: berkas deals tidak ditemukan: {path}")
        deals = pd.read_csv(path)

    account = None
    if getattr(args, "account", None):
        p = Path(args.account)
        if not p.is_file():
            raise FileNotFoundError(f"verify-windows: berkas account tidak ditemukan: {p}")
        try:
            account = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"verify-windows: JSON account tidak valid di {p}: {exc}") from exc
        if not isinstance(account, dict):
            raise ValueError("verify-windows: isi JSON account harus objek")

    result = verify_windows(
        connector=None,
        deals=deals,
        symbol=getattr(args, "symbol", None),
        today=today,
        platform_name=getattr(args, "platform", None) or sys.platform,
        account=account,
    )

    stem = f"windows-{today.strftime('%Y%m%d')}"
    result_path = _resolve_output_path(getattr(args, "out", None), stem)
    evidence_path = _resolve_output_path(getattr(args, "out", None), stem, suffix=".evidence")
    result["artifacts"] = {"result": str(result_path), "evidence": str(evidence_path)}
    result["inputs"] = {
        "deals": getattr(args, "deals", None),
        "account": getattr(args, "account", None),
        "symbol": getattr(args, "symbol", None),
        "platform": sys.platform,
    }
    _write_json(result_path, result)

    from mclab.evidence import build_evidence, write_evidence

    ev = build_evidence(
        "verification",
        stem,
        inputs=_jsonable(result["inputs"]),
        outcome=result["outcome"],
        findings=_jsonable(result["findings"]),
        artifacts=[str(result_path), str(evidence_path)],
    )
    write_evidence(ev, evidence_path)

    if getattr(args, "json", False):
        print(json.dumps(_jsonable(result), ensure_ascii=False, indent=2))
    else:
        print(f"verify-windows {today.strftime('%Y%m%d')}: {result['outcome']}")
        for check in result["check_list"]:
            print(f"  {check['id']}: {check['status']} - {check.get('detail', '')}")
        print(f"  hasil: {result_path}")
        print(f"  evidence: {evidence_path}")
    return 0 if result["outcome"] == "PASS" else 1
