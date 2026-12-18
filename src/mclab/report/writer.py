"""Penulis report mc-report/0.4.0, validator struktur, dan ringkasan teks.

FINAL 14.1-14.7, 17.19; A01 A5.1-A5.2; PRD-M1 FR-M1-18/19.
"""

from __future__ import annotations

import json
import platform
import uuid
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np

REPORT_KEYS_PATH = Path(__file__).resolve().parents[3] / "schemas" / "report_required_keys.json"
BLUEPRINT_SUMS_PATH = Path(__file__).resolve().parents[3] / "docs" / "blueprint" / "SHA256SUMS"

ENGINE_VERSION = "mclab 0.4.0-m1"
SCHEMA_VERSION = "mc-report/0.4.0"


def to_jsonable(o):
    """numpy -> tipe JSON; NaN/Inf dibiarkan (write_report memakai allow_nan=False, jadi
    pemanggil wajib membersihkan NaN/Inf lebih dulu — pipeline menggunakan None)."""
    if isinstance(o, dict):
        return {str(k): to_jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return to_jsonable(o.tolist())
    return o


def write_report(report, path):
    """JSON multi-baris (indent=2) agar mudah diaudit manusia; NaN/Inf ditolak keras."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(report), f, indent=2, ensure_ascii=False, allow_nan=False)


def report_text_summary(rep):
    """Ringkasan teks pendek untuk terminal."""
    ea = rep["results"]["exposure_analysis"]
    el = ea["exposure_limit"]
    pol = el["headline_policy"]
    ak = f"alpha_{rep['question']['alpha_levels'][1]}"
    k_star = el["by_policy"][pol][ak]["k_star"]
    lot_star = el["by_policy"][pol][ak]["lot_star"]
    p = ea["p_dd_gt_x"].get(str(k_star), {}).get("p", "n/a")
    other = " ".join(f"{p_} k*={v[ak]['k_star']:.3f}" for p_, v in sorted(el["by_policy"].items()) if p_ != pol)
    cov = rep["validation"].get("coverage_test", {}).get("status", "NOT_RUN")
    return (
        f"{rep['scope']['symbol']} | akun {rep['scope']['account_mode']} | risk_scope {rep['scope']['risk_scope']} | "
        f"ekor {rep['sizing']['tail_reliability']} | "
        f"headline {pol} ({el['headline_policy_reason']}) k*={k_star:.3f} (lot {lot_star:.2f}) | "
        f"p(DD>{ea['x_pct']}%) di k*={p} | {other} | coverage_test={cov}"
    )


def _load_required_keys(path=None):
    with open(path or REPORT_KEYS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def validate_report_structure(report, schema_path=None):
    """Periksa kunci wajib, enum, dan aturan usage_scope (A01 A5.1-A5.2, D-54).

    Mengembalikan {"ok": bool, "errors": [{"key", "code", "msg"}]}; pesan selalu
    menyebut kunci yang bermasalah (AC-19.3).
    """
    sk = _load_required_keys(schema_path)
    errors = []

    def err(key, code, msg):
        errors.append({"key": key, "code": code, "msg": msg})

    if report.get("schema_version") != sk["schema_version"]:
        err("schema_version", "schema_version_mismatch", f"schema_version harus {sk['schema_version']}")
    for key in sk["top_level"]:
        if key not in report:
            err(key, "missing_required_key", f"kunci wajib '{key}' tidak ada")
    for parent, keys in sk.get("nested", {}).items():
        node = report.get(parent)
        if not isinstance(node, dict):
            continue
        for key in keys:
            if key not in node:
                err(f"{parent}.{key}", "missing_required_key", f"kunci wajib '{parent}.{key}' tidak ada")
    for path_, allowed in sk.get("enums", {}).items():
        node = report
        for part in path_.split("."):
            node = node.get(part) if isinstance(node, dict) else None
            if node is None:
                break
        if node is not None and node not in allowed:
            err(path_, "invalid_enum", f"'{path_}' harus salah satu dari {allowed}")

    us = report.get("usage_scope", {})
    if "direction_forecast" in us.get("intended_use", []):
        fc = report.get("forecast") or {}
        status = (fc.get("directional_skill") or {}).get("status")
        if status != "DEMONSTRATED":
            err(
                "usage_scope.intended_use",
                "direction_forecast_without_skill",
                "usage_scope.intended_use memuat direction_forecast "
                "tanpa forecast.directional_skill.status == DEMONSTRATED",
            )
    return {"ok": not errors, "errors": errors}


def blueprint_hashes(sums_path=None):
    """Hash FINAL dan Addendum dari docs/blueprint/SHA256SUMS -> {nama_file: sha256}."""
    out = {}
    with open(sums_path or BLUEPRINT_SUMS_PATH, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                out[" ".join(parts[1:])] = parts[0]
    return out


def _library_versions():
    out = {}
    for pkg in ("numpy", "pandas", "scipy", "arch"):
        try:
            out[pkg] = version(pkg)
        except PackageNotFoundError:
            out[pkg] = None
    return out


def build_provenance(seed, deals, bars, workers=1, backend="serial"):
    """Blok provenance FINAL 14.3 + blueprint_hashes (aditif PRD, FR-M1-18).

    Seed policy mengikuti pipeline Mode L kit: master seed + offset tetap
    (0 = bootstrap, +1 = sizing, +2 = edge policy), bukan SpawnSequence.
    """
    dataset = {"deals_rows": len(deals), "bars_rows": len(bars) if bars is not None else 0}
    for label, df in (("deals", deals), ("bars", bars)):
        if df is not None and len(df) and "time" in df.columns:
            dataset[f"{label}_window_utc"] = [
                str(df["time"].min()),
                str(df["time"].max()),
            ]
    return {
        "engine_version": ENGINE_VERSION,
        "python": platform.python_version(),
        "libraries": _library_versions(),
        "ecosystems": {
            "e1_lab_core": {"entrypoint": "cli", "contract": ["config.json", "report.json"]},
        },
        "master_seed": seed,
        "seed_policy": "master_seed + offset tetap (0 bootstrap, +1 sizing, +2 edge); pipeline Mode L kit",
        "parallel": {"backend": backend, "workers": int(workers)},
        "dataset": dataset,
        "blueprint_hashes": blueprint_hashes(),
    }


def new_report_id(created=None):
    """report_id unik per run; dikecualikan dari perbandingan determinisme (AC-18.5)."""
    ts = (created or datetime.now(UTC)).strftime("%Y%m%d")
    return f"mc-{ts}-{uuid.uuid4().hex[:6]}"
