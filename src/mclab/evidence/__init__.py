"""Penulis JSON bukti seragam (W0-S3; PRD-Final Scope Plan §7).

Isi deterministik kecuali `date_utc`: kind, id, git_sha, seed, python, libraries,
machine, inputs, outcome, findings, artifacts.
"""

from __future__ import annotations

import json
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

SCHEMA_VERSION = "mc-evidence/1.0.0"
REQUIRED = (
    "schema_version",
    "kind",
    "id",
    "date_utc",
    "git_sha",
    "seed",
    "python",
    "libraries",
    "machine",
    "inputs",
    "outcome",
    "findings",
    "artifacts",
)
REPO_ROOT = Path(__file__).resolve().parents[3]


def git_sha(cwd: str | Path | None = None) -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(cwd or REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return out.stdout.strip() or "unknown"


def library_versions() -> dict[str, str | None]:
    out = {}
    for pkg in ("numpy", "pandas", "scipy", "arch"):
        try:
            out[pkg] = version(pkg)
        except PackageNotFoundError:
            out[pkg] = None
    return out


def machine_info() -> dict:
    return {
        "node": platform.node(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python_implementation": platform.python_implementation(),
    }


def build_evidence(
    kind: str,
    id: str,
    *,
    inputs: dict | None = None,
    outcome: str = "OK",
    findings: list | None = None,
    artifacts: list | None = None,
    seed: int | None = None,
    date_utc: str | None = None,
    extra: dict | None = None,
) -> dict:
    ev = {
        "schema_version": SCHEMA_VERSION,
        "kind": str(kind),
        "id": str(id),
        "date_utc": date_utc or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_sha": git_sha(),
        "seed": seed,
        "python": platform.python_version(),
        "libraries": library_versions(),
        "machine": machine_info(),
        "inputs": inputs or {},
        "outcome": outcome,
        "findings": list(findings or []),
        "artifacts": list(artifacts or []),
    }
    if extra:
        ev["extra"] = extra
    return ev


def validate_evidence(ev: dict) -> dict:
    errors = []
    if not isinstance(ev, dict):
        return {"ok": False, "errors": [{"key": "", "code": "not_object", "msg": "bukti harus objek JSON"}]}
    for key in REQUIRED:
        if key not in ev:
            errors.append({"key": key, "code": "missing_required_key", "msg": f"kunci wajib '{key}' tidak ada"})
    if ev.get("schema_version") != SCHEMA_VERSION:
        errors.append({"key": "schema_version", "code": "schema_version_mismatch", "msg": f"harus {SCHEMA_VERSION}"})
    for key, typ in (
        ("kind", str),
        ("id", str),
        ("date_utc", str),
        ("outcome", str),
        ("inputs", dict),
        ("findings", list),
    ):
        if key in ev and not isinstance(ev[key], typ):
            errors.append({"key": key, "code": "invalid_type", "msg": f"harus {typ.__name__}"})
    return {"ok": not errors, "errors": errors}


def write_evidence(ev: dict, path: str | Path) -> Path:
    check = validate_evidence(ev)
    if not check["ok"]:
        raise ValueError(f"evidence tidak valid: {check['errors']}")
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(ev, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return p


def strip_date(ev: dict) -> dict:
    """Salinan tanpa date_utc untuk membandingkan determinisme isi."""
    return {k: v for k, v in ev.items() if k != "date_utc"}
