"""Pembekuan ambang: proposal -> thresholds/frozen-vN.json (W5-S3, FINAL 13.3)."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from mclab.thresholds import (
    DEFAULT_DIR,
    DEFAULT_PROPOSAL,
    SCHEMA_VERSION,
    ThresholdError,
    compute_hash,
    load_thresholds,
)

_ID_RE = re.compile(r"^frozen-v(\d+)$")


def _version_of(threshold_id: str) -> int:
    m = _ID_RE.fullmatch(str(threshold_id))
    if not m:
        raise ThresholdError(f"freeze: id harus berbentuk frozen-vN, dapat {threshold_id!r}")
    return int(m.group(1))


def apply_versions(values: dict, versions: dict[str, str]) -> tuple[dict, dict[str, str]]:
    """Rekam provenance versi dari registry experiments (W0) apa adanya."""
    return dict(values), dict(versions)


def build_frozen(proposal: dict, *, date_utc: str | None = None, version: int | None = None) -> dict:
    for key in ("values", "cr"):
        if key not in proposal:
            raise ThresholdError(f"freeze: proposal wajib memuat '{key}'")
    n = version if version is not None else _version_of(proposal.get("id", "frozen-v1"))
    body = {
        "schema_version": SCHEMA_VERSION,
        "id": f"frozen-v{n}",
        "status": "frozen",
        "date_utc": date_utc or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cr": proposal["cr"],
        "provenance": proposal.get("provenance", {}),
        "values": proposal["values"],
    }
    if proposal.get("valid_until"):
        body["valid_until"] = proposal["valid_until"]
    body["hash"] = compute_hash(body)
    return body


def diff_values(old: dict, new: dict, prefix: str = "") -> list[dict]:
    out = []
    for key in sorted(set(old) | set(new)):
        path = f"{prefix}{key}"
        a, b = old.get(key, "<absent>"), new.get(key, "<absent>")
        if isinstance(a, dict) and isinstance(b, dict):
            out.extend(diff_values(a, b, path + "."))
        elif a != b:
            out.append({"key": path, "old": a, "new": b})
    return out


def _next_version(directory: Path) -> int:
    versions = [0]
    for p in directory.glob("frozen-v*.json"):
        m = _ID_RE.fullmatch(p.stem)
        if m:
            versions.append(int(m.group(1)))
    return max(versions) + 1


def freeze_thresholds(
    proposal_path: str | Path | None = None,
    out_dir: str | Path | None = None,
    *,
    dry_run: bool = False,
    new_version: bool = False,
    date_utc: str | None = None,
) -> dict:
    proposal_path = Path(proposal_path or DEFAULT_PROPOSAL)
    out_dir = Path(out_dir or DEFAULT_DIR)
    if not proposal_path.is_file():
        raise ThresholdError(f"freeze: proposal tidak ditemukan: {proposal_path}")
    proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    base_id = proposal.get("id", "frozen-v1")
    version = _version_of(base_id)
    target = out_dir / f"frozen-v{version}.json"

    if target.exists():
        if not new_version:
            raise ThresholdError(
                f"freeze: {target} sudah ada; naikkan versi dengan --new-version (versi beku tidak ditimpa diam-diam)"
            )
        version = _next_version(out_dir)
        target = out_dir / f"frozen-v{version}.json"

    fresh = build_frozen(proposal, date_utc=date_utc, version=version)
    old = {}
    existing = sorted(out_dir.glob("frozen-v*.json")) if out_dir.is_dir() else []
    if existing:
        old = load_thresholds(existing[-1])["values"]
    diff = diff_values(old, fresh["values"])
    summary = {
        "id": fresh["id"],
        "path": str(target),
        "written": False,
        "dry_run": bool(dry_run),
        "hash": fresh["hash"],
        "diff": diff,
    }
    if dry_run:
        return summary
    out_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(fresh, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary["written"] = True
    return summary
