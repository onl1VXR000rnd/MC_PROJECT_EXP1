"""Tes berkas ambang beku (W0-S2, W5-S3)."""

import copy
import json
from datetime import date

import pytest

from mclab.thresholds import (
    DEFAULT_FROZEN,
    SCHEMA_VERSION,
    ThresholdError,
    compute_hash,
    load_thresholds,
    verify_thresholds,
)
from mclab.thresholds.freeze import build_frozen, diff_values, freeze_thresholds


def _doc():
    body = {
        "schema_version": SCHEMA_VERSION,
        "id": "frozen-v1",
        "status": "frozen",
        "date_utc": "2026-12-18T00:00:00Z",
        "cr": "CR-test",
        "provenance": {"note": "test"},
        "values": {"a": 1, "b": {"c": 2}},
        "valid_until": "2027-12-31",
    }
    body["hash"] = compute_hash(body)
    return body


def test_frozen_v1_exists_and_verifies():
    data = load_thresholds()
    assert DEFAULT_FROZEN.is_file()
    assert data["id"] == "frozen-v1"
    assert data["status"] == "frozen"
    for key in ("gate_v04", "skill", "sizing", "data_sufficiency", "floating", "validation", "experiment"):
        assert key in data["values"]


def test_tampered_value_is_rejected():
    doc = _doc()
    doc["values"]["a"] = 99
    with pytest.raises(ThresholdError, match="hash"):
        verify_thresholds(doc)


def test_missing_field_and_bad_version_rejected():
    doc = _doc()
    doc.pop("provenance")
    with pytest.raises(ThresholdError, match="field wajib"):
        verify_thresholds(doc)
    doc = _doc()
    doc["schema_version"] = "mc-thresholds/0.0.1"
    with pytest.raises(ThresholdError, match="schema_version"):
        verify_thresholds(doc)


def test_provisional_requires_explicit_flag():
    doc = _doc()
    doc["status"] = "provisional"
    doc["hash"] = compute_hash(doc)
    with pytest.raises(ThresholdError, match="provisional"):
        verify_thresholds(doc)
    assert verify_thresholds(doc, allow_provisional=True)["status"] == "provisional"


def test_expired_file_is_rejected():
    doc = _doc()
    with pytest.raises(ThresholdError, match="kedaluwarsa"):
        verify_thresholds(doc, today=date(2028, 1, 1))
    assert verify_thresholds(doc, today=date(2026, 12, 18))["id"] == "frozen-v1"


def test_freeze_dry_run_refuses_overwrite_and_new_version(tmp_path):
    proposal = tmp_path / "proposal.json"
    proposal.write_text(
        json.dumps({"id": "frozen-v1", "cr": "CR-t", "provenance": {}, "values": {"x": 1}}),
        encoding="utf-8",
    )
    dry = freeze_thresholds(proposal, tmp_path / "out", dry_run=True, date_utc="2026-12-18T00:00:00Z")
    assert dry["written"] is False and not (tmp_path / "out").exists()

    first = freeze_thresholds(proposal, tmp_path / "out", date_utc="2026-12-18T00:00:00Z")
    assert first["written"] is True
    loaded = load_thresholds(tmp_path / "out" / "frozen-v1.json")
    assert loaded["values"] == {"x": 1}

    with pytest.raises(ThresholdError, match="sudah ada"):
        freeze_thresholds(proposal, tmp_path / "out")

    proposal.write_text(
        json.dumps({"id": "frozen-v1", "cr": "CR-t2", "provenance": {}, "values": {"x": 2, "y": 3}}),
        encoding="utf-8",
    )
    second = freeze_thresholds(proposal, tmp_path / "out", new_version=True, date_utc="2026-12-19T00:00:00Z")
    assert second["id"] == "frozen-v2" and second["written"] is True
    assert {d["key"] for d in second["diff"]} == {"x", "y"}
    assert load_thresholds(tmp_path / "out" / "frozen-v2.json")["values"]["x"] == 2


def test_build_frozen_and_diff():
    frozen = build_frozen(
        {"id": "frozen-v1", "cr": "CR-x", "provenance": {}, "values": {"a": 1}},
        date_utc="2026-12-18T00:00:00Z",
    )
    assert frozen["status"] == "frozen"
    assert frozen["hash"] == compute_hash(frozen)
    old = copy.deepcopy(frozen)
    old["values"] = {"a": 1, "b": 2}
    assert diff_values(old["values"], frozen["values"]) == [{"key": "b", "old": 2, "new": "<absent>"}]
