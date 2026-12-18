"""Tes JSON bukti seragam (W0-S3)."""

import json

import pytest

from mclab.evidence import (
    REQUIRED,
    build_evidence,
    strip_date,
    validate_evidence,
    write_evidence,
)


def test_build_is_deterministic_except_date():
    a = build_evidence("validation", "V-TEST", inputs={"b": 1, "a": 2}, seed=7, date_utc="2026-12-18T00:00:00Z")
    b = build_evidence("validation", "V-TEST", inputs={"b": 1, "a": 2}, seed=7, date_utc="2026-12-19T00:00:00Z")
    assert set(REQUIRED).issubset(a)
    assert strip_date(a) == strip_date(b)
    assert validate_evidence(a) == {"ok": True, "errors": []}
    for key in ("libraries", "machine", "python", "git_sha"):
        assert a[key]


def test_validation_flags_missing_and_bad_types():
    ev = build_evidence("suite", "V1", date_utc="2026-12-18T00:00:00Z")
    broken = dict(ev)
    broken.pop("findings")
    broken["inputs"] = []
    res = validate_evidence(broken)
    assert res["ok"] is False
    codes = {e["code"] for e in res["errors"]}
    assert "missing_required_key" in codes and "invalid_type" in codes


def test_write_evidence_roundtrip_and_rejects_invalid(tmp_path):
    ev = build_evidence("suite", "V2", outcome="NOT_DEMONSTRATED", findings=["x"], date_utc="2026-12-18T00:00:00Z")
    out = write_evidence(ev, tmp_path / "ev.json")
    assert json.loads(out.read_text(encoding="utf-8"))["id"] == "V2"
    bad = dict(ev)
    bad.pop("kind")
    with pytest.raises(ValueError):
        write_evidence(bad, tmp_path / "bad.json")
