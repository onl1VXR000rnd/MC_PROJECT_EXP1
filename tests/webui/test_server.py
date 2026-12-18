"""Tes server WebUI M2 (PRD-M2 FR-M2-01..07)."""

import json
import os
import socket
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from mclab.config.validator import validate_config
from mclab.core.hashing import config_hash
from mclab.webui.server import build_schema_view, find_running_webui, make_pipeline_job, make_server

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((REPO_ROOT / "schemas" / "param_schema.json").read_text(encoding="utf-8"))
SAMPLE_REPORT = json.loads((REPO_ROOT / "tests" / "golden" / "report_sample_v04.json").read_text(encoding="utf-8"))
H = {"X-MC-Lab": "1", "Content-Type": "application/json"}


def _free_ports(n=8):
    ports = []
    for _ in range(n):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        ports.append(s.getsockname()[1])
        s.close()
    return tuple(ports)


class Running:
    def __init__(self, job_fn, runs_dir=None, validate_fn=validate_config, data_paths=None):
        self.journal = Path(tempfile.mkdtemp()) / "journal.jsonl"
        self.srv, self.port = make_server(
            SCHEMA,
            validate_fn,
            config_hash,
            job_fn,
            self.journal,
            ports=_free_ports(),
            runs_dir=runs_dir,
            data_paths=data_paths,
        )
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.port}"

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()

    def call(self, path, body=None, headers=None, method=None, raw=None):
        h = dict(headers or {})
        data = None
        if raw is not None:
            data = raw
        elif body is not None:
            data = json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read().decode(), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), dict(e.headers)


def _stub_job(cfg, emit):
    emit({"stage": "LOADING_DATA", "pct": 20, "msg": "load"})
    emit({"stage": "ASSEMBLING", "pct": 40, "msg": "assemble"})
    emit({"stage": "SIMULATING", "pct": 60, "msg": "simulate"})
    emit({"stage": "REPORTING", "pct": 80, "msg": "report"})
    time.sleep(0.15)


def _bad_job(cfg, emit):
    emit({"stage": "LOADING_DATA", "pct": 10, "msg": "load"})
    time.sleep(0.15)
    raise ValueError("boom")


def test_bind_assets_and_security():
    s = Running(_stub_job)
    try:
        assert s.srv.server_address[0] == "127.0.0.1"
        code, body, headers = s.call("/")
        assert code == 200 and "<!doctype html>" in body.lower()
        assert "text/html" in headers["Content-Type"]
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert "default-src 'self'" in headers["Content-Security-Policy"]
        assert headers["Referrer-Policy"] == "no-referrer"
        code, _, headers = s.call("/static/style.css")
        assert code == 200 and "text/css" in headers["Content-Type"]
        code, _, headers = s.call("/static/app.js")
        assert code == 200 and "text/javascript" in headers["Content-Type"]
        for missing in ("/static/unknown.js", "/static/../server.py", "/server.py", "/api/nope"):
            assert s.call(missing)[0] == 404, missing
        assert s.call("/api/status", headers={"Host": "evil.example.com"})[0] == 403
        assert s.call("/api/validate", body={"symbol": "XAUUSD"})[0] == 403
        assert s.call("/api/validate", body={"symbol": "XAUUSD"}, headers=H)[0] == 200
        assert s.call("/api/validate")[0] in (200, 404)
    finally:
        s.close()


def test_one_argument_validator_is_supported():
    def fake_validate(cfg):
        return {
            "ok": True,
            "errors": [],
            "warnings": [],
            "effective": cfg,
            "changed_from_default": [],
            "ignored_inactive": [],
        }

    view = build_schema_view(SCHEMA, fake_validate)
    assert len(view["params"]) == 71
    s = Running(_stub_job, validate_fn=fake_validate)
    try:
        code, body, _ = s.call("/api/schema")
        assert code == 200 and len(json.loads(body)["params"]) == 71
        code, body, _ = s.call("/api/validate", body={"symbol": "XAUUSD"}, headers=H)
        assert code == 200 and json.loads(body)["ok"] is True
        code, _, _ = s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)
        assert code == 202
    finally:
        s.close()


def test_schema_view_model():
    view = build_schema_view(SCHEMA, validate_config)
    assert len(view["params"]) == 71
    assert len(view["sections"]) == 11
    keys = {p["key"] for p in view["params"]}
    assert keys == {p["key"] for p in SCHEMA["params"]}
    levels = {}
    for p in view["params"]:
        assert p["control"] in {"dropdown", "toggle", "number", "list", "text"}
        assert p["section"] in {s["id"] for s in view["sections"]}
        assert isinstance(p["wide"], bool)
        assert isinstance(p["warn_msgs"], list)
        assert isinstance(p["active"], bool)
        levels[p["level"]] = levels.get(p["level"], 0) + 1
    assert levels == {"basic": 19, "advanced": 25, "expert": 27}
    by_key = {p["key"]: p for p in view["params"]}
    assert by_key["engine.mode"]["control"] == "dropdown"
    assert by_key["pooling.enabled"]["control"] == "toggle"
    assert by_key["sizing.fix_lot.value"]["control"] == "number"
    forecast_key = next(p["key"] for p in view["params"] if p["key"].startswith("forecast."))
    assert by_key[forecast_key]["section"] == "FORECAST"
    # active flags come from the server-side validator, not the client
    assert by_key["sizing.fix_lot.value"]["active"] is True
    assert any(not p["active"] for p in view["params"])


def test_validate_and_inactive():
    s = Running(_stub_job)
    try:
        code, body, _ = s.call("/api/validate", body={"symbol": "XAUUSD,EURUSD"}, headers=H)
        assert code == 200
        data = json.loads(body)
        assert data["ok"] is False
        assert data["errors"][0]["code"] == "pattern"
        code, body, _ = s.call(
            "/api/inactive",
            body={"sizing": {"mode": "DYNAMIC_LOT", "fix_lot": {"value": 0.5}}},
            headers=H,
        )
        assert code == 200
        assert "sizing.fix_lot.value" in json.loads(body)["ignored_inactive"]
        code, body, _ = s.call(
            "/api/inactive",
            body={"sizing": {"mode": "FIX_LOT", "fix_lot": {"value": 0.5}}},
            headers=H,
        )
        assert "sizing.fix_lot.value" not in json.loads(body)["ignored_inactive"]
        assert s.call("/api/validate", raw=b"not-json", headers=H)[0] == 400
    finally:
        s.close()


def test_jobs_lifecycle_sse_and_journal():
    s = Running(_stub_job)
    try:
        assert s.call("/api/jobs", body={"symbol": "XAUUSD,EURUSD"}, headers=H)[0] == 422
        code, body, _ = s.call("/api/jobs", body={"symbol": "XAUUSD", "sizing": {"fix_lot": {"value": 100}}}, headers=H)
        assert code == 202
        job = json.loads(body)
        assert job["job_id"].startswith("job-") and len(job["config_hash"]) == 64
        assert s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)[0] == 409
        assert json.loads(s.call("/api/status")[1])["state"] == "RUNNING"
        req = urllib.request.Request(s.base + "/api/events")
        stages = []
        with urllib.request.urlopen(req, timeout=10) as r:
            for raw in r:
                line = raw.decode().strip()
                if line.startswith("data: "):
                    stages.append(json.loads(line[6:])["stage"])
        assert stages[-1] == "DONE"
        assert "SIMULATING" in stages
        time.sleep(0.2)
        assert json.loads(s.call("/api/status")[1])["state"] == "DONE"
        lines = [ln for ln in s.journal.read_text(encoding="utf-8").splitlines() if ln.strip()]
        rec = json.loads(lines[-1])
        assert rec["config_hash"] == job["config_hash"]
        assert rec["state"] == "DONE"
        assert rec["job_id"] == job["job_id"]
        code, text, _ = s.call("/api/journal")
        assert code == 200 and job["job_id"] in text
    finally:
        s.close()


def test_failed_job_recorded_and_next_job_allowed():
    s = Running(_bad_job)
    try:
        code, _body, _ = s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)
        assert code == 202
        req = urllib.request.Request(s.base + "/api/events")
        stages = []
        with urllib.request.urlopen(req, timeout=10) as r:
            for raw in r:
                line = raw.decode().strip()
                if line.startswith("data: "):
                    stages.append(json.loads(line[6:])["stage"])
        assert stages[-1] == "FAILED"
        time.sleep(0.2)
        status = json.loads(s.call("/api/status")[1])
        assert status["state"] == "FAILED" and "boom" in status["error"]
        rec = json.loads(s.journal.read_text(encoding="utf-8").splitlines()[-1])
        assert rec["state"] == "FAILED" and "boom" in rec["msg"]
        assert s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)[0] == 202
    finally:
        s.close()


def test_bad_report_fails_loud_instead_of_stuck_running():
    s = Running(lambda cfg, emit: {"schema_version": "mc-report/0.4.0"}, runs_dir=Path(tempfile.mkdtemp()))
    try:
        assert s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)[0] == 202
        for _ in range(50):
            if json.loads(s.call("/api/status")[1])["state"] != "RUNNING":
                break
            time.sleep(0.1)
        status = json.loads(s.call("/api/status")[1])
        assert status["state"] == "FAILED"
        assert "KeyError" in status["error"]
        rec = json.loads(s.journal.read_text(encoding="utf-8").splitlines()[-1])
        assert rec["state"] == "FAILED"
    finally:
        s.close()


def test_report_endpoint_and_runs_dir():
    tmp = Path(tempfile.mkdtemp())
    s = Running(lambda cfg, emit: SAMPLE_REPORT, runs_dir=tmp)
    try:
        code, body, _ = s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)
        assert code == 202
        job_id = json.loads(body)["job_id"]
        time.sleep(0.4)
        code, body, _ = s.call(f"/api/report?job_id={job_id}")
        assert code == 200
        data = json.loads(body)
        assert data["job_id"] == job_id
        assert isinstance(data["summary"], str) and data["summary"]
        assert data["report"]["schema_version"] == "mc-report/0.4.0"
        assert (tmp / f"webui-{job_id}.json").is_file()
        assert s.call("/api/report?job_id=job-tidak-ada")[0] == 404
    finally:
        s.close()


def test_port_fallback_and_pipeline_job_requires_paths():
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    taken = busy.getsockname()[1]
    free = _free_ports(1)[0]
    journal = Path(tempfile.mkdtemp()) / "j.jsonl"
    srv, port = make_server(SCHEMA, validate_config, config_hash, _stub_job, journal, ports=(taken, free))
    try:
        assert port == free
    finally:
        srv.server_close()
        busy.close()
    job = make_pipeline_job(None, None, SCHEMA)
    try:
        job({}, lambda *a, **k: None)
    except ValueError as exc:
        assert "--deals" in str(exc)
    else:
        raise AssertionError("make_pipeline_job tanpa --deals harus gagal keras")
    assert os.path.exists(journal.parent)


def test_data_paths_endpoint_and_job_mapping(tmp_path):
    deals = tmp_path / "deals.csv"
    bars = tmp_path / "bars.csv"
    deals.write_text("ticket\n", encoding="utf-8")
    bars.write_text("time\n", encoding="utf-8")
    paths = {"deals": None, "bars": None}
    seen = []
    s = Running(lambda cfg, emit: seen.append(dict(paths)), data_paths=paths)
    try:
        code, body, _ = s.call("/api/data")
        assert code == 200 and json.loads(body)["deals"] == ""
        assert s.call("/api/data", body={"deals": str(deals), "bars": ""})[0] == 403
        code, body, _ = s.call("/api/data", body={"deals": str(tmp_path / "missing.csv"), "bars": ""}, headers=H)
        assert code == 400 and json.loads(body)["error"] == "file_tidak_ditemukan"
        code, body, _ = s.call("/api/data", body={"deals": str(deals), "bars": str(bars)}, headers=H)
        assert code == 200
        data = json.loads(body)
        assert data["deals"] == str(deals.resolve()) and data["deals_exists"] is True
        assert data["bars"] == str(bars.resolve()) and data["bars_exists"] is True
        assert paths["deals"] == str(deals.resolve()) and paths["bars"] == str(bars.resolve())
        assert s.call("/api/jobs", body={"symbol": "XAUUSD"}, headers=H)[0] == 202
        time.sleep(0.3)
        assert seen and seen[0]["deals"] == str(deals.resolve())
        assert json.loads(s.call("/api/data")[1])["bars_exists"] is True
    finally:
        s.close()


def test_find_running_webui_detects_same_server_and_ignores_free_port():
    s = Running(_stub_job)
    try:
        assert find_running_webui((s.port,)) == s.port
        free = _free_ports(1)[0]
        assert free != s.port
        assert find_running_webui((free,), timeout=0.2) is None
    finally:
        s.close()


def test_data_endpoint_reports_mt5_status():
    s = Running(_stub_job, data_paths={"deals": None, "bars": None})
    try:
        code, body, _ = s.call("/api/data")
        assert code == 200
        data = json.loads(body)
        assert isinstance(data["mt5_available"], bool)
        assert isinstance(data["mt5_detail"], str) and data["mt5_detail"]
        code, body, _ = s.call("/api/data", body={"deals": "", "bars": ""}, headers=H)
        assert code == 200 and "mt5_available" in json.loads(body)
    finally:
        s.close()


def test_pipeline_job_uses_load_inputs_and_forwards_balance(tmp_path, monkeypatch):
    deals = tmp_path / "deals.csv"
    deals.write_text("time\n", encoding="utf-8")
    import mclab.data.source as source_mod
    import mclab.pipeline as pipeline_mod

    captured = {}

    def fake_load(cfg, *, deals_path=None, bars_path=None, balance_now=None, emit=None, **kw):
        captured["call"] = {"deals_path": deals_path, "bars_path": bars_path, "cfg": cfg}
        if emit:
            emit("LOADING_DATA", 5, "notice uji")
        return {"deals": "D", "bars": "B", "balance_now": 999.0, "source": "mt5_api", "notice": "notice uji"}

    def fake_pipeline(deals, bars, cfg, schema, **kw):
        captured["pipeline"] = {"deals": deals, "bars": bars, **kw}
        return {"ok": True}

    monkeypatch.setattr(source_mod, "load_inputs", fake_load)
    monkeypatch.setattr(pipeline_mod, "run_ledger_pipeline", fake_pipeline)
    job = make_pipeline_job(str(deals), None, SCHEMA)
    events = []
    out = job({"connector": {"source": "mt5_api"}}, lambda *a, **k: events.append((a, k)))
    assert out == {"ok": True}
    assert captured["call"]["deals_path"] == str(deals)
    assert captured["pipeline"]["deals"] == "D" and captured["pipeline"]["bars"] == "B"
    assert captured["pipeline"]["balance_now"] == 999.0
    assert events


def _unflatten(values):
    cfg = {}
    for key, val in values.items():
        cur = cfg
        parts = key.split(".")
        for part in parts[:-1]:
            cur = cur.setdefault(part, {})
        cur[parts[-1]] = val
    return cfg


def test_strategy_presets_fill_all_params_and_validate():
    view = build_schema_view(SCHEMA, validate_config)
    presets = view["presets"]
    assert len(presets) == 5
    assert len({p["id"] for p in presets}) == 5
    keys = {p["key"] for p in view["params"]}
    for preset in presets:
        assert set(preset["values"]) == keys, preset["id"]
        res = validate_config(_unflatten(preset["values"]), SCHEMA)
        assert res["ok"], (preset["id"], res["errors"])
    by_id = {p["id"]: p["values"] for p in presets}
    assert by_id["ledger_recorder_float"]["floating.mode"] == "recorder"
    assert by_id["price_forecast_research"]["forecast.enabled"] is True
    assert by_id["price_fhs_garch"]["engine.mode"] == "price"
