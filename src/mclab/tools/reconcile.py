"""Rekonsiliasi estimasi floating vs rekaman Recorder EA/realisasi (W2-S4, E-17).

Estimasi (report JSON, seri, atau deals+bars) dibandingkan dengan aktual
(snapshot Recorder EA atau realisasi). Bias DD dihitung dan celah data
dilaporkan tanpa diisi; ambang berasal dari berkas beku `values.floating`.
"""

from __future__ import annotations

import json
import math
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

_TIME_COLUMNS = ("time", "time_server", "timestamp", "datetime", "date")
_SCALAR_KEYS = (
    "estimated_max_floating_drawdown_pct_historical",
    "max_floating_drawdown_pct",
    "max_drawdown_pct",
    "max_dd_pct",
    "drawdown_pct",
)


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


def _resolve_output_path(out_arg: str | Path | None, stem: str, suffix: str = "") -> Path:
    if out_arg is None or str(out_arg) == "":
        return Path("runs") / "verify" / f"{stem}{suffix}.json"
    p = Path(out_arg)
    if p.suffix.lower() == ".json":
        return p.with_name(f"{p.stem}{suffix}.json")
    return p / f"{stem}{suffix}.json"


def _validate_thresholds(thr: Any) -> dict[str, float]:
    if not isinstance(thr, dict):
        raise ValueError("reconcile: thresholds harus dict berisi reconcile_abs_tol_pct dan max_gap_days")
    if "values" in thr and isinstance(thr["values"], dict):
        values = thr["values"]
        if "floating" in values and isinstance(values["floating"], dict):
            thr = values["floating"]
    missing = [k for k in ("reconcile_abs_tol_pct", "max_gap_days") if k not in thr]
    if missing:
        raise ValueError(f"reconcile: threshold kurang: {', '.join(missing)}")
    out: dict[str, float] = {}
    for key in ("reconcile_abs_tol_pct", "max_gap_days"):
        try:
            val = float(thr[key])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"reconcile: threshold '{key}' harus angka, dapat {thr[key]!r}") from exc
        if not math.isfinite(val) or val < 0:
            raise ValueError(f"reconcile: threshold '{key}' harus finite >= 0, dapat {val}")
        out[key] = val
    return out


def _to_datetime_values(values: Any, name: str) -> pd.DatetimeIndex:
    s = pd.Series(values)
    if pd.api.types.is_numeric_dtype(s):
        numeric = pd.to_numeric(s, errors="coerce")
        if numeric.notna().any() and float(numeric.dropna().abs().max()) > 1e11:
            idx = pd.to_datetime(numeric, unit="ms", errors="coerce")
        else:
            idx = pd.to_datetime(numeric, unit="s", errors="coerce")
    else:
        idx = pd.to_datetime(s, errors="coerce")
    if idx.isna().any():
        raise ValueError(f"reconcile: kolom waktu pada {name} punya nilai yang tidak bisa diparse")
    return pd.DatetimeIndex(idx)


def _series_from_frame(df: pd.DataFrame, role: str) -> dict[str, Any]:
    if df.empty:
        return {"kind": "empty"}
    if role == "estimated":
        value_candidates = ("equity_close", "equity_worst", "equity", "estimated_equity")
        worst_col = "equity_worst" if "equity_worst" in df.columns else None
        primary_col = next(
            (c for c in ("equity_close", "equity_worst", "equity", "estimated_equity") if c in df.columns), None
        )
    else:
        value_candidates = ("equity", "equity_close", "actual_equity")
        primary_col = next((c for c in value_candidates if c in df.columns), None)
        worst_col = None
    if primary_col is None:
        raise ValueError(f"reconcile: kolom nilai pada {role} tidak ditemukan (dicari: {', '.join(value_candidates)})")
    time_col = next((c for c in _TIME_COLUMNS if c in df.columns), None)
    if time_col is not None:
        index: Any = _to_datetime_values(df[time_col], role)
        has_time = True
    elif isinstance(df.index, pd.DatetimeIndex):
        index = df.index
        has_time = True
    else:
        index = pd.RangeIndex(len(df))
        has_time = False

    try:
        values = pd.to_numeric(df[primary_col], errors="raise").astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"reconcile: kolom '{primary_col}' pada {role} bukan angka: {exc}") from exc
    series = pd.Series(values.to_numpy(), index=index)
    series = series.sort_index(kind="mergesort")
    if series.index.has_duplicates:
        series = series.groupby(level=0, sort=True).last()
    worst = None
    if role == "estimated" and worst_col is not None and worst_col != primary_col:
        try:
            wvals = pd.to_numeric(df[worst_col], errors="raise").astype(float)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"reconcile: kolom '{worst_col}' pada estimated bukan angka: {exc}") from exc
        worst = pd.Series(wvals.to_numpy(), index=index).sort_index(kind="mergesort")
        if worst.index.has_duplicates:
            worst = worst.groupby(level=0, sort=True).last()
    return {"kind": "series", "series": series, "worst": worst, "has_time": has_time}


def _extract_scalar(obj: Any) -> float | None:
    if isinstance(obj, bool) or obj is None:
        return None
    if isinstance(obj, (int, float, np.number)):
        val = float(obj)
        return val if math.isfinite(val) else None
    if isinstance(obj, dict):
        if "ledger" in obj and isinstance(obj["ledger"], dict):
            nested = obj["ledger"].get("floating_pnl")
            if isinstance(nested, dict):
                return _extract_scalar(nested)
        if "floating_pnl" in obj and isinstance(obj["floating_pnl"], dict):
            if obj["floating_pnl"].get("included") is False:
                return None
            return _extract_scalar(obj["floating_pnl"])
        if (
            "floating" in obj
            and isinstance(obj["floating"], dict)
            and not any(k in obj["floating"] for k in ("equity", "equity_close", "time", "time_server"))
        ):
            return _extract_scalar(obj["floating"])
        for key in _SCALAR_KEYS:
            if key in obj:
                val = obj[key]
                if val is None:
                    return None
                try:
                    out = float(val)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"reconcile: nilai '{key}' bukan angka: {val!r}") from exc
                if not math.isfinite(out):
                    return None
                return out
    return None


def _extract_curve(obj: Any, role: str) -> dict[str, Any] | None:
    """Normalisasi input menjadi {'kind': 'series'|'scalar'|'empty', ...} atau None."""
    if obj is None:
        return {"kind": "empty"}
    if isinstance(obj, pd.DataFrame):
        return _series_from_frame(obj, role)
    if isinstance(obj, pd.Series):
        if obj.empty:
            return {"kind": "empty"}
        values = pd.to_numeric(obj, errors="raise").astype(float)
        if isinstance(obj.index, pd.DatetimeIndex):
            series = pd.Series(values.to_numpy(), index=obj.index).sort_index(kind="mergesort")
            if series.index.has_duplicates:
                series = series.groupby(level=0, sort=True).last()
            return {"kind": "series", "series": series, "worst": None, "has_time": True}
        return {
            "kind": "series",
            "series": pd.Series(values.to_numpy()),
            "worst": None,
            "has_time": False,
        }
    if isinstance(obj, (list, tuple, np.ndarray)):
        if len(obj) == 0:
            return {"kind": "empty"}
        if isinstance(obj[0], dict):
            return _series_from_frame(pd.DataFrame(list(obj)), role)
        values = pd.to_numeric(pd.Series(list(obj)), errors="raise").astype(float)
        return {"kind": "series", "series": values, "worst": None, "has_time": False}
    if isinstance(obj, dict):
        # Snapshot recorder: {"equity": DataFrame, "positions": DataFrame}
        if "equity" in obj and isinstance(obj.get("equity"), pd.DataFrame):
            return _series_from_frame(obj["equity"], role)
        if "equity" in obj and isinstance(obj.get("equity"), dict) and "positions" in obj:
            return _extract_curve(obj["equity"], role)
        # Kurva dalam dict: time/time_server + equity/equity_close/equity_worst
        value_keys = (
            ("equity_close", "equity_worst", "equity", "estimated_equity")
            if role == "estimated"
            else ("equity", "equity_close", "actual_equity")
        )
        has_curve_values = any(k in obj for k in value_keys)
        time_key = next((k for k in _TIME_COLUMNS if k in obj), None)
        if has_curve_values:
            data: dict[str, Any] = {}
            if time_key:
                data[time_key] = obj[time_key]
            for key in value_keys:
                if key in obj:
                    data[key] = obj[key]
            return _series_from_frame(pd.DataFrame(data), role)
        if "positions" in obj and isinstance(obj.get("positions"), pd.DataFrame):
            raise ValueError(f"reconcile: input {role} tidak memuat 'equity'")
        scalar = _extract_scalar(obj)
        if scalar is not None:
            return {"kind": "scalar", "value": scalar}
        return {"kind": "empty"}
    if isinstance(obj, (int, float, np.number)) and not isinstance(obj, bool):
        val = float(obj)
        if not math.isfinite(val):
            return {"kind": "empty"}
        return {"kind": "scalar", "value": val}
    raise ValueError(f"reconcile: tipe input {role} tidak didukung: {type(obj).__name__}")


def _drawdown_curve(values: pd.Series) -> pd.Series:
    arr = values.to_numpy(dtype=float)
    if len(arr) == 0:
        return pd.Series(dtype=float)
    if not np.isfinite(arr).all():
        raise ValueError("reconcile: seri equity memuat NaN/Inf")
    peak = np.maximum.accumulate(arr)
    if np.any(peak <= 0):
        raise ValueError("reconcile: seri equity harus > 0 untuk menghitung drawdown persentase")
    return pd.Series((peak - arr) / peak, index=values.index)


def _max_dd(values: pd.Series) -> float:
    if len(values) == 0:
        raise ValueError("reconcile: seri kosong tidak punya drawdown")
    return float(_drawdown_curve(values).max())


def _gaps_in_index(index: pd.Index, max_gap_days: float) -> tuple[list[dict[str, Any]], float | None]:
    if not isinstance(index, pd.DatetimeIndex) or len(index) < 2:
        return [], None
    ordered = pd.DatetimeIndex(sorted(pd.unique(index)))
    if len(ordered) < 2:
        return [], None
    diffs = ordered[1:] - ordered[:-1]
    gap_days_list = diffs.total_seconds() / 86400.0
    max_observed = float(np.max(gap_days_list)) if len(gap_days_list) else None
    gaps: list[dict[str, Any]] = []
    for i, days in enumerate(gap_days_list):
        if days > max_gap_days:
            gaps.append(
                {
                    "start": ordered[i].isoformat(),
                    "end": ordered[i + 1].isoformat(),
                    "gap_days": round(float(days), 6),
                }
            )
    return gaps, max_observed


def _align_series(
    est: dict[str, Any], act: dict[str, Any]
) -> tuple[pd.Series | None, pd.Series | None, pd.Series | None, int, str, str | None]:
    """Selaraskan dua kurva. Kembalikan (est, act, worst, n, mode, alasan_gagal)."""
    s_est: pd.Series = est["series"]
    s_act: pd.Series = act["series"]
    worst: pd.Series | None = est.get("worst")
    if len(s_est) == 0 or len(s_act) == 0:
        return None, None, None, 0, "none", "seri estimated/actual kosong"

    if est.get("has_time") and act.get("has_time"):
        common = s_est.index.intersection(s_act.index)
        if len(common) >= 2:
            common = common.sort_values()
            w = worst.reindex(common) if isinstance(worst, pd.Series) else None
            return s_est.loc[common], s_act.loc[common], w, len(common), "timestamp", None
        e_day = s_est.resample("1D").last().dropna()
        a_day = s_act.resample("1D").last().dropna()
        common_day = e_day.index.intersection(a_day.index)
        if len(common_day) >= 2:
            common_day = common_day.sort_values()
            w = worst.resample("1D").last().reindex(common_day) if isinstance(worst, pd.Series) else None
            return e_day.loc[common_day], a_day.loc[common_day], w, len(common_day), "daily", None
        return (
            None,
            None,
            None,
            len(common) if len(common) else 0,
            "none",
            "tidak ada minimal 2 sampel overlap waktu antara estimasi dan aktual",
        )

    if est.get("has_time") != act.get("has_time"):
        if len(s_est) != len(s_act):
            return None, None, None, 0, "none", "satu seri punya waktu dan yang lain tidak; panjang berbeda"
        w = worst.reset_index(drop=True) if isinstance(worst, pd.Series) else None
        mode = "position_mixed"
        return (
            pd.Series(s_est.to_numpy()),
            pd.Series(s_act.to_numpy()),
            w,
            len(s_est),
            mode,
            None,
        )

    if len(s_est) != len(s_act):
        return None, None, None, 0, "none", f"panjang seri berbeda ({len(s_est)} vs {len(s_act)}) tanpa indeks waktu"
    w = worst.reset_index(drop=True) if isinstance(worst, pd.Series) else None
    return (
        pd.Series(s_est.to_numpy()),
        pd.Series(s_act.to_numpy()),
        w,
        1 if len(s_est) == 1 else len(s_est),
        "position",
        None,
    )


def reconcile(estimated: Any, actual: Any, thr: dict) -> dict[str, Any]:
    """Bandingkan estimasi floating dengan aktual; hasilkan status & temuan.

    `estimated`/`actual` boleh berupa DataFrame/Series/dict/laporan JSON/skalar.
    `thr` berisi `reconcile_abs_tol_pct` dan `max_gap_days` (dari ambang beku).
    """
    thresholds = _validate_thresholds(thr)
    tol = thresholds["reconcile_abs_tol_pct"]
    max_gap = thresholds["max_gap_days"]
    findings: list[dict[str, Any]] = []

    est = _extract_curve(estimated, "estimated")
    act = _extract_curve(actual, "actual")

    def _result(status: str, metrics: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {
            "check": "E-17",
            "status": status,
            "outcome": status,
            "findings": findings,
            "metrics": metrics,
            "thresholds": thresholds,
        }
        out.update(
            {
                "bias_dd_pct": metrics.get("bias_dd_pct"),
                "max_bias_dd_pct": metrics.get("max_abs_bias_dd_pct"),
                "overlap_samples": metrics.get("overlap_samples"),
                "gaps": metrics.get("gaps", []),
            }
        )
        if status == "INSUFFICIENT_DATA":
            out["marker"] = "MENUNGGU BUKTI"
            out["note"] = "MENUNGGU BUKTI"
        return out

    if act is None or act["kind"] == "empty":
        findings.append(
            _finding(
                "menunggu_bukti",
                "warning",
                "MENUNGGU BUKTI: snapshot Recorder EA / realisasi belum tersedia",
            )
        )
        return _result("INSUFFICIENT_DATA", {"overlap_samples": 0, "gaps": []})

    # Celah data aktual dilaporkan apa adanya, tidak diisi.
    gaps_actual: list[dict[str, Any]] = []
    max_gap_observed: float | None = None
    if act["kind"] == "series" and act.get("has_time"):
        gaps_actual, max_gap_observed = _gaps_in_index(act["series"].index, max_gap)
        if gaps_actual:
            findings.append(
                _finding(
                    "gap_exceeds_max_gap_days",
                    "error",
                    f"{len(gaps_actual)} celah data aktual melebihi max_gap_days={max_gap}",
                    gaps=gaps_actual,
                )
            )
    gaps_estimated: list[dict[str, Any]] = []
    if est is not None and est["kind"] == "series" and est.get("has_time"):
        gaps_estimated, _ = _gaps_in_index(est["series"].index, max_gap)

    if est is None or est["kind"] == "empty":
        findings.append(_finding("estimated_unavailable", "error", "estimasi floating tidak tersedia/kosong"))
        return _result(
            "INSUFFICIENT_DATA",
            {
                "overlap_samples": 0,
                "gaps": gaps_actual,
                "gaps_estimated": gaps_estimated,
                "max_gap_days_observed": max_gap_observed,
            },
        )

    metrics: dict[str, Any] = {
        "overlap_samples": 0,
        "gaps": gaps_actual,
        "gaps_estimated": gaps_estimated,
        "max_gap_days_observed": max_gap_observed,
        "tol_abs_pct": tol,
        "max_gap_days": max_gap,
    }

    est_scalar = est["kind"] == "scalar"
    act_scalar = act["kind"] == "scalar"

    if est_scalar and act_scalar:
        est_dd = float(est["value"])
        act_dd = float(act["value"])
        bias = est_dd - act_dd
        metrics.update(
            {
                "estimated_max_dd_pct": est_dd,
                "actual_max_dd_pct": act_dd,
                "bias_dd_pct": bias,
                "abs_bias_dd_pct": abs(bias),
                "max_abs_bias_dd_pct": abs(bias),
                "max_abs_pointwise_bias_pct": abs(bias),
                "overlap_samples": 1,
                "alignment": "scalar",
            }
        )
        if abs(bias) > tol:
            findings.append(
                _finding(
                    "bias_exceeds_tolerance",
                    "error",
                    f"|bias DD| {abs(bias):.6f} > toleransi {tol}",
                    bias_dd_pct=bias,
                    tolerance=tol,
                )
            )
        status = "FAIL" if any(f["severity"] == "error" for f in findings) else "PASS"
        return _result(status, metrics)

    if est_scalar and act["kind"] == "series":
        try:
            act_dd = _max_dd(act["series"])
        except ValueError as exc:
            findings.append(_finding("invalid_actual_series", "error", str(exc)))
            return _result("FAIL", metrics)
        est_dd = float(est["value"])
        bias = est_dd - act_dd
        metrics.update(
            {
                "estimated_max_dd_pct": est_dd,
                "actual_max_dd_pct": act_dd,
                "bias_dd_pct": bias,
                "abs_bias_dd_pct": abs(bias),
                "max_abs_bias_dd_pct": abs(bias),
                "max_abs_pointwise_bias_pct": abs(bias),
                "overlap_samples": len(act["series"]),
                "alignment": "scalar_vs_series",
            }
        )
        if abs(bias) > tol:
            findings.append(
                _finding(
                    "bias_exceeds_tolerance",
                    "error",
                    f"|bias DD| {abs(bias):.6f} > toleransi {tol}",
                    bias_dd_pct=bias,
                    tolerance=tol,
                )
            )
        status = "FAIL" if any(f["severity"] == "error" for f in findings) else "PASS"
        return _result(status, metrics)

    if act_scalar and act["kind"] == "scalar" and est["kind"] == "series":
        findings.append(_finding("actual_not_series", "error", "aktual hanya skalar padahal estimasi berupa seri"))
        return _result("INSUFFICIENT_DATA", metrics)

    s_est, s_act, s_worst, n_overlap, align_mode, align_error = _align_series(est, act)
    metrics["alignment"] = align_mode
    metrics["overlap_samples"] = int(n_overlap)
    if s_est is None or s_act is None:
        findings.append(_finding("no_overlap", "error", align_error or "tidak ada sampel overlap"))
        return _result("INSUFFICIENT_DATA", metrics)

    try:
        est_dd = _max_dd(s_est)
        act_dd = _max_dd(s_act)
        dd_est_curve = _drawdown_curve(s_est)
        dd_act_curve = _drawdown_curve(s_act)
    except ValueError as exc:
        findings.append(_finding("invalid_equity_series", "error", str(exc)))
        return _result("FAIL", metrics)
    if len(s_est) < 2 and align_mode != "scalar_vs_series":
        findings.append(_finding("insufficient_overlap", "error", "sampel overlap < 2"))
        return _result("INSUFFICIENT_DATA", metrics)

    bias = est_dd - act_dd
    pointwise = float((dd_est_curve.to_numpy() - dd_act_curve.to_numpy()).__abs__().max())
    metrics.update(
        {
            "estimated_max_dd_pct": est_dd,
            "actual_max_dd_pct": act_dd,
            "bias_dd_pct": bias,
            "abs_bias_dd_pct": abs(bias),
            "max_abs_pointwise_bias_pct": pointwise,
        }
    )
    if abs(bias) > tol:
        findings.append(
            _finding(
                "bias_exceeds_tolerance",
                "error",
                f"|bias DD| {abs(bias):.6f} > toleransi {tol}",
                bias_dd_pct=bias,
                tolerance=tol,
            )
        )
    if isinstance(s_worst, pd.Series) and len(s_worst) == len(s_est):
        try:
            worst_dd = _max_dd(s_worst)
        except ValueError as exc:
            findings.append(_finding("invalid_worst_series", "error", str(exc)))
        else:
            bias_worst = worst_dd - act_dd
            metrics.update(
                {
                    "estimated_worst_max_dd_pct": worst_dd,
                    "bias_worst_dd_pct": bias_worst,
                    "abs_bias_worst_dd_pct": abs(bias_worst),
                    "max_abs_bias_dd_pct": max(abs(bias), abs(bias_worst)),
                }
            )
            if abs(bias_worst) > tol:
                findings.append(
                    _finding(
                        "worst_bias_exceeds_tolerance",
                        "error",
                        f"|bias DD equity_worst| {abs(bias_worst):.6f} > toleransi {tol}",
                        bias_worst_dd_pct=bias_worst,
                        tolerance=tol,
                    )
                )
    metrics.setdefault("max_abs_bias_dd_pct", abs(bias))

    status = "FAIL" if any(f["severity"] == "error" for f in findings) else "PASS"
    return _result(status, metrics)


def add_parser(subparsers) -> Any:
    import argparse

    p = subparsers.add_parser(
        "reconcile",
        aliases=["reconcile-floating"],
        help="Rekonsiliasi estimasi floating vs Recorder EA/realisasi (E-17)",
        description=(
            "Hitung bias drawdown estimasi floating terhadap snapshot Recorder EA/realisasi, "
            "laporkan celah data tanpa mengisi, dan nilai terhadap ambang beku values.floating."
        ),
        epilog=(
            "Examples:\n"
            "  mclab reconcile --report runs/r.json --recorder runs/recorder --symbol XAUUSD --json\n"
            "  mclab reconcile --estimated est.json --actual actual.csv --symbol XAUUSD"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--estimated", default=None, help="JSON/CSV estimasi (seri equity/equity_close)")
    p.add_argument("--report", default=None, help="report JSON hasil pipeline sebagai estimasi")
    p.add_argument("--deals", default=None, help="CSV deal untuk estimasi M15 (dengan --bars dan --capital)")
    p.add_argument("--bars", default=None, help="CSV bar M15 untuk estimasi (dengan --deals)")
    p.add_argument("--capital", type=float, default=None, help="modal referensi untuk seri relatif deals+bars")
    p.add_argument("--contract-size", type=float, default=100.0, help="contract size untuk estimasi deals+bars")
    p.add_argument("--actual", default=None, help="JSON/CSV aktual (equity/time_server atau ringkasan/report)")
    p.add_argument("--recorder", default=None, help="folder snapshot Recorder EA")
    p.add_argument("--symbol", default=None, help="simbol untuk --recorder/--deals")
    p.add_argument("--thresholds", default=None, help="berkas ambang beku (default thresholds/frozen-v1.json)")
    p.add_argument("--provisional", action="store_true", help="izinkan berkas ambang provisional")
    p.add_argument("--out", default="runs/verify", help="folder atau berkas JSON keluaran (default: runs/verify)")
    p.add_argument("--today", default=None, help="tanggal untuk nama berkas (YYYY-MM-DD)")
    p.add_argument("--json", action="store_true", help="keluarkan JSON ke stdout")
    p.set_defaults(func=run)
    return p


def _read_table(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"reconcile: berkas tidak ditemukan: {path}")
    text = path.read_text(encoding="utf-8-sig")
    if text.lstrip()[:1] in ("{", "["):
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"reconcile: JSON tidak valid di {path}: {exc}") from exc
    first = text.splitlines()[0] if text.splitlines() else ""
    try:
        sep = ";" if ";" in first and "," not in first else ","
        return pd.read_csv(path, sep=sep)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise ValueError(f"reconcile: tipe berkas tidak didukung: {path}") from exc


def _estimate_from_deals_bars(args) -> pd.DataFrame:
    from mclab.core.floating import floating_series
    from mclab.data.connectors.file_import import load_bars_csv, load_deals_csv
    from mclab.data.ledger import assemble_positions

    if not args.symbol:
        raise ValueError("reconcile: --deals/--bars membutuhkan --symbol")
    if args.capital is None:
        raise ValueError("reconcile: --deals/--bars membutuhkan --capital (modal referensi)")
    deals = load_deals_csv(args.deals)
    deals = deals.loc[deals["symbol"].astype(str).isin(["", str(args.symbol)]) | (deals["type"] == 2)]
    bars = load_bars_csv(args.bars)
    positions, _ = assemble_positions(deals)
    if len(positions) == 0:
        raise ValueError("reconcile: tidak ada posisi tertutup pada deals untuk estimasi floating")
    fs = floating_series(positions, bars, float(args.contract_size))
    out = fs.copy()
    out["time"] = pd.DatetimeIndex(out.index)
    out["equity_close"] = float(args.capital) + out["equity_close"]
    out["equity_worst"] = float(args.capital) + out["equity_worst"]
    return out.reset_index(drop=True)


def _actual_from_recorder(args, max_gap_days: float) -> pd.DataFrame:
    from mclab.core.floating_recorder import floating_series_from_snapshots, load_recorder_dir

    snaps = load_recorder_dir(args.recorder)
    symbol = args.symbol
    if not symbol:
        pos = snaps.get("positions") if isinstance(snaps, dict) else None
        if isinstance(pos, pd.DataFrame) and "symbol" in pos.columns:
            vals = sorted({str(s) for s in pos["symbol"].dropna().unique() if str(s)})
            if len(vals) == 1:
                symbol = vals[0]
            elif len(vals) > 1:
                raise ValueError(f"reconcile: recorder memuat beberapa simbol {vals}; pakai --symbol")
    if not symbol:
        raise ValueError("reconcile: --recorder membutuhkan --symbol")
    series = floating_series_from_snapshots(snaps, symbol, max_gap_days=max_gap_days)
    return pd.DataFrame({"time": series.index, "equity": series["equity"].to_numpy()})


def run(args) -> int:
    from mclab.thresholds import load_thresholds

    today = _parse_today(getattr(args, "today", None))
    loaded = load_thresholds(getattr(args, "thresholds", None), allow_provisional=getattr(args, "provisional", False))
    thr = loaded["values"]["floating"]
    thresholds = _validate_thresholds(thr)

    if getattr(args, "report", None):
        estimated = _read_table(Path(args.report))
    elif getattr(args, "estimated", None):
        estimated = _read_table(Path(args.estimated))
    elif getattr(args, "deals", None) and getattr(args, "bars", None):
        estimated = _estimate_from_deals_bars(args)
    else:
        raise ValueError("reconcile: sediakan --report, --estimated, atau --deals + --bars")

    actual: Any = None
    if getattr(args, "recorder", None):
        actual = _actual_from_recorder(args, thresholds["max_gap_days"])
    elif getattr(args, "actual", None):
        actual = _read_table(Path(args.actual))

    result = reconcile(estimated, actual, thr)
    stem = f"floating-{today.strftime('%Y%m%d')}"
    result_path = _resolve_output_path(getattr(args, "out", None), stem)
    evidence_path = _resolve_output_path(getattr(args, "out", None), stem, suffix=".evidence")
    result["command"] = "reconcile"
    result["date"] = today.strftime("%Y%m%d")
    result["created_utc"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    result["thresholds_source"] = {
        "id": loaded.get("id"),
        "status": loaded.get("status"),
        "cr": loaded.get("cr"),
    }
    result["artifacts"] = {"result": str(result_path), "evidence": str(evidence_path)}
    result["inputs"] = {
        "report": getattr(args, "report", None),
        "estimated": getattr(args, "estimated", None),
        "deals": getattr(args, "deals", None),
        "bars": getattr(args, "bars", None),
        "actual": getattr(args, "actual", None),
        "recorder": getattr(args, "recorder", None),
        "symbol": getattr(args, "symbol", None),
    }
    _write_json(result_path, result)

    from mclab.evidence import build_evidence, write_evidence

    ev = build_evidence(
        "verification",
        stem,
        inputs=_jsonable(result["inputs"]),
        outcome=result["status"],
        findings=_jsonable(result["findings"]),
        artifacts=[str(result_path), str(evidence_path)],
    )
    write_evidence(ev, evidence_path)

    if getattr(args, "json", False):
        print(json.dumps(_jsonable(result), ensure_ascii=False, indent=2))
    else:
        print(f"reconcile {today.strftime('%Y%m%d')}: {result['status']}")
        if "marker" in result:
            print(f"  {result['marker']}")
        print(f"  bias DD: {result['metrics'].get('bias_dd_pct')} overlap={result['metrics'].get('overlap_samples')}")
        for f in result["findings"]:
            print(f"  [{f.get('severity', 'info')}] {f.get('code')}: {f.get('message')}")
        print(f"  hasil: {result_path}")
        print(f"  evidence: {evidence_path}")
    return 1 if result["status"] == "FAIL" else 0
