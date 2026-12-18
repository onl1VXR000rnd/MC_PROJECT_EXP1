"""F4-F5 shadow forward ledger (JSONL): catat ramalan, evaluasi setelah realisasi."""

from __future__ import annotations

import json
import math
from pathlib import Path

from mclab.forecast.metrics import bss_ci
from mclab.forecast.status import _thr

REQUIRED = ("id", "as_of", "symbol", "horizon_bars", "p_up", "p_ref")


def validate_record(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError("shadow: record harus objek JSON")
    missing = [k for k in REQUIRED if k not in record]
    if missing:
        raise ValueError(f"shadow: field wajib tidak ada: {', '.join(missing)}")
    for key in ("p_up", "p_ref"):
        v = record[key]
        if not isinstance(v, (int, float)) or not math.isfinite(v) or not 0.0 <= float(v) <= 1.0:
            raise ValueError(f"shadow: {key} harus probabilitas 0..1, dapat {v!r}")
    if record.get("y") is not None and record["y"] not in (0, 1, 0.0, 1.0):
        raise ValueError("shadow: y harus 0 atau 1 bila diisi")
    return record


def append_shadow(path: str | Path, record: dict) -> dict:
    record = validate_record(record)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    existing = read_shadow(p)
    if any(r.get("id") == record["id"] for r in existing):
        raise ValueError(f"shadow: id duplikat {record['id']!r}")
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        fh.flush()
    return record


def read_shadow(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.is_file():
        return []
    out = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"shadow: baris {i} bukan JSON valid: {exc}") from exc
    return out


def evaluate_shadow(records: list[dict], thr: dict | None = None, *, seed: int = 0) -> dict:
    thr = _thr(thr)
    realized = [r for r in records if r.get("y") is not None]
    n = len(realized)
    out = {
        "n": n,
        "n_pending": len(records) - n,
        "threshold_forward_n_min": thr["forward_n_min"],
    }
    if n == 0:
        out.update({"status": "INSUFFICIENT_DATA", "reasons": ["no_realized_records"]})
        return out
    p = [float(r["p_up"]) for r in realized]
    y = [float(r["y"]) for r in realized]
    ref = [float(r["p_ref"]) for r in realized]
    block = max(1, int(realized[-1].get("horizon_bars", 1)))
    boot = bss_ci(p, y, ref, block=block, rng=__import__("numpy").random.default_rng(seed))
    out.update({"bss": boot["bss"], "bss_ci": boot["ci"]})
    if n < thr["forward_n_min"]:
        out.update({"status": "INSUFFICIENT_DATA", "reasons": ["n_below_forward_min"]})
        return out
    if boot["ci"][1] < 0:
        out.update({"status": "REVOKED", "reasons": ["forward_degraded"]})
    elif boot["bss"] >= 0:
        out.update({"status": "DEMONSTRATED", "reasons": []})
    else:
        out.update({"status": "NOT_DEMONSTRATED", "reasons": ["forward_bss_negative"]})
    return out
