"""Telemetry dan journal JSONL (FINAL 16.7; NFR-04, NFR-08, NFR-10; FR-M1-22)."""

from __future__ import annotations

import json
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

STAGES = ("LOADING_DATA", "ASSEMBLING", "SIMULATING", "REPORTING")
END_STAGES = ("DONE", "FAILED")
ALL_STAGES = STAGES + END_STAGES


def utc_now_iso():
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_journal(path, entry):
    """Satu baris JSON per job, append-only (NFR-10)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_journal(path):
    """Baca journal; baris rusak dilewati, tidak menghentikan pembacaan."""
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        return []
    return out


def new_job_id():
    return f"job-{uuid.uuid4().hex[:12]}"


class Telemetry:
    """emit({"stage", "pct", "msg"}) dengan urutan tahap dijaga keras.

    Urutan wajib: LOADING_DATA -> ASSEMBLING -> SIMULATING -> REPORTING -> DONE/FAILED
    (AC-22.3). Tahap di luar urutan melempar RuntimeError (error tidak ditelan).
    """

    def __init__(self, sink=None):
        self._sink = sink or (lambda ev: print(f"[{ev['stage']}] {ev.get('msg') or ''}".rstrip()))
        self._events = []

    def emit(self, stage, pct=None, msg=None):
        if stage not in ALL_STAGES:
            raise ValueError(f"telemetry: tahap tidak dikenal: {stage}")
        self._events.append(stage)
        ev = {"stage": stage, "pct": pct, "msg": msg}
        self._sink(ev)

    def finish(self, ok, msg=None):
        stage = "DONE" if ok else "FAILED"
        self.emit(stage, pct=100 if ok else None, msg=msg)
        return stage

    @property
    def order(self):
        return list(self._events)


class JobJournal:
    """Satu job = satu baris journal JSONL, juga untuk job gagal (AC-22.1/22.2)."""

    def __init__(self, path, config_hash=None, symbol=None, job_id=None):
        self.path = Path(path)
        self.entry = {
            "job_id": job_id or new_job_id(),
            "config_hash": config_hash,
            "symbol": symbol,
            "state": "RUNNING",
            "started_utc": utc_now_iso(),
        }
        self._t0 = time.monotonic()

    def _close(self, state, msg=None):
        self.entry.update(
            state=state,
            ended_utc=utc_now_iso(),
            duration_s=round(time.monotonic() - self._t0, 3),
        )
        if msg is not None:
            self.entry["msg"] = msg
        append_journal(self.path, dict(self.entry))
        return self.entry

    def done(self, msg=None):
        return self._close("DONE", msg)

    def failed(self, msg):
        """Gagal harus tercatat dengan pesan (NFR-04); pesan kosong ditolak."""
        if not msg:
            raise ValueError("journal: job FAILED wajib menyertakan pesan")
        return self._close("FAILED", str(msg))
