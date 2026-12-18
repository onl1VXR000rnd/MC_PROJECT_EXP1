"""Tes telemetry dan journal (FR-M1-22, AC-22.1-22.3, NFR-04/10)."""

import json

import pytest

from mclab.report.journal import JobJournal, Telemetry, append_journal, read_journal


def test_telemetry_order_enforced():
    t = Telemetry(sink=lambda ev: None)
    for stage in ("LOADING_DATA", "ASSEMBLING", "SIMULATING", "REPORTING"):
        t.emit(stage)
    assert t.finish(True) == "DONE"
    assert t.order[-1] == "DONE"
    assert t.order[:4] == ["LOADING_DATA", "ASSEMBLING", "SIMULATING", "REPORTING"]


def test_telemetry_rejects_unknown_stage():
    t = Telemetry(sink=lambda ev: None)
    with pytest.raises(ValueError):
        t.emit("NOT_A_STAGE")


def test_journal_done_and_failed_lines(tmp_path):
    path = tmp_path / "journal.jsonl"
    j1 = JobJournal(path, config_hash="abc", symbol="XAUUSD", job_id="job-ok")
    j1.done(msg="fine")
    j2 = JobJournal(path, config_hash="abc", symbol="XAUUSD", job_id="job-bad")
    j2.failed("boom: exploded")
    lines = read_journal(path)
    assert [e["state"] for e in lines] == ["DONE", "FAILED"]
    assert lines[0]["job_id"] == "job-ok" and "duration_s" in lines[0]
    assert "boom" in lines[1]["msg"]
    assert append_journal and json.loads(path.read_text().splitlines()[0])["state"] == "DONE"


def test_journal_failed_requires_message(tmp_path):
    j = JobJournal(tmp_path / "j.jsonl")
    with pytest.raises(ValueError):
        j.failed("")


def test_read_journal_skips_corrupt_lines(tmp_path):
    path = tmp_path / "j.jsonl"
    path.write_text('{"state": "DONE"}\nnot json at all\n\n', encoding="utf-8")
    assert [e["state"] for e in read_journal(path)] == ["DONE"]


def test_read_journal_missing_file_is_empty(tmp_path):
    assert read_journal(tmp_path / "none.jsonl") == []
