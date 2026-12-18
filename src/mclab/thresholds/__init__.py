"""Berkas ambang beku (FINAL 13.3; PRD-Final Scope Plan W0-S2).

Satu berkas `thresholds/frozen-vN.json` memuat nilai, tanggal, CR, provenance,
dan hash. Hash = sha256 atas JSON kanonik seluruh isi kecuali field `hash`.
Berkas yang hash-nya tidak cocok, field-nya kurang, atau kedaluwarsa ditolak
keras (ThresholdError). Mode `provisional` hanya diterima bila diminta eksplisit.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path

SCHEMA_VERSION = "mc-thresholds/1.0.0"
REQUIRED_FIELDS = ("schema_version", "id", "status", "date_utc", "cr", "provenance", "values", "hash")
STATUSES = ("frozen", "provisional")
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DIR = REPO_ROOT / "thresholds"
DEFAULT_FROZEN = DEFAULT_DIR / "frozen-v1.json"
DEFAULT_PROPOSAL = DEFAULT_DIR / "proposal-v1.json"


class ThresholdError(ValueError):
    """Berkas ambang tidak sah: format, hash, status, atau kedaluwarsa."""


def canonical_json(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(data: dict) -> str:
    body = {k: v for k, v in data.items() if k != "hash"}
    return "sha256:" + hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def _parse_date(value: str, field: str) -> date:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
    except ValueError as exc:
        raise ThresholdError(f"thresholds: {field} bukan tanggal ISO: {value!r}") from exc


def verify_thresholds(data: dict, *, today: date | None = None, allow_provisional: bool = False) -> dict:
    """Validasi berkas ambang; pelanggaran apa pun -> ThresholdError."""
    if not isinstance(data, dict):
        raise ThresholdError("thresholds: isi berkas harus objek JSON")
    missing = [k for k in REQUIRED_FIELDS if k not in data]
    if missing:
        raise ThresholdError(f"thresholds: field wajib tidak ada: {', '.join(missing)}")
    if data["schema_version"] != SCHEMA_VERSION:
        raise ThresholdError(f"thresholds: schema_version harus {SCHEMA_VERSION}, dapat {data['schema_version']!r}")
    for key in ("id", "date_utc", "cr"):
        if not str(data[key]).strip():
            raise ThresholdError(f"thresholds: field '{key}' tidak boleh kosong")
    if not isinstance(data["values"], dict) or not data["values"]:
        raise ThresholdError("thresholds: 'values' harus objek tidak kosong")
    if data["status"] not in STATUSES:
        raise ThresholdError(f"thresholds: status harus salah satu dari {STATUSES}")
    if data["status"] == "provisional" and not allow_provisional:
        raise ThresholdError("thresholds: berkas provisional ditolak tanpa mode provisional eksplisit")
    expected = compute_hash(data)
    if data["hash"] != expected:
        raise ThresholdError(f"thresholds: hash tidak cocok (diharapkan {expected}, dapat {data['hash']})")
    _parse_date(data["date_utc"], "date_utc")
    if data.get("valid_until"):
        today = today or date.today()
        if today > _parse_date(data["valid_until"], "valid_until"):
            raise ThresholdError(f"thresholds: berkas kedaluwarsa (valid_until {data['valid_until']})")
    return data


def load_thresholds(path: str | Path | None = None, *, today: date | None = None, allow_provisional=False) -> dict:
    p = Path(path) if path else DEFAULT_FROZEN
    if not p.is_file():
        raise ThresholdError(f"thresholds: berkas tidak ditemukan: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ThresholdError(f"thresholds: JSON tidak valid di {p}: {exc}") from exc
    return verify_thresholds(data, today=today, allow_provisional=allow_provisional)


def gate_rules_f(path: str | Path | None = None, *, today: date | None = None) -> dict:
    """Aturan gerbang v0.4 dari berkas beku; hash salah -> gagal keras."""
    return dict(load_thresholds(path, today=today)["values"]["gate_v04"])


def skill_thresholds(path: str | Path | None = None, *, today: date | None = None) -> dict:
    return dict(load_thresholds(path, today=today)["values"]["skill"])
