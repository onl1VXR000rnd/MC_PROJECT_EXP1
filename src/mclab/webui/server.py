"""WebUI control panel server (FINAL 16.7-16.8; PRD-M2 FR-M2-01..07).

Stdlib only: ThreadingHTTPServer on 127.0.0.1, no chart/library, no trading
functions. All validation and simulation decisions stay on the server; the
browser only renders what the API returns.
"""

from __future__ import annotations

import inspect
import json
import os
import queue
import sys
import threading
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from mclab.data.mt5_status import check_mt5_status
from mclab.report.journal import END_STAGES, JobJournal, new_job_id, read_journal
from mclab.report.writer import report_text_summary, write_report

DEFAULT_PORTS = tuple(range(8008, 8019))
HOSTS = ("127.0.0.1", "localhost")
MAX_BODY = 1_000_000
STATIC_DIR = Path(__file__).resolve().parent / "static"

ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/index.html": ("index.html", "text/html; charset=utf-8"),
    "/static/style.css": ("style.css", "text/css; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    ),
}

SECTIONS = (
    ("DATA", "Data dan akun"),
    ("STRATEGI", "Identitas strategi"),
    ("LOT", "Sizing / lot"),
    ("PERTANYAAN", "Pertanyaan risiko"),
    ("SIMULASI", "Simulasi"),
    ("FLOATING_WAKTU", "Drawdown mengambang & waktu server"),
    ("MODEL_HARGA", "Model harga (Mode P)"),
    ("EDGE", "Kebijakan edge"),
    ("KOMPUTASI", "Komputasi & validitas"),
    ("DETEKSI", "Deteksi sizing (ambang sementara)"),
    ("FORECAST", "Forecast (Mode F)"),
)
SECTION_ORDER = {sid: i + 1 for i, (sid, _) in enumerate(SECTIONS)}
SECTION_TITLES = dict(SECTIONS)

_KEY_SECTIONS = {
    "DATA": {
        "symbol",
        "engine.mode",
        "timeframe",
        "history.lookback_days",
        "connector.source",
        "account.mode",
        "account.reference_capital",
    },
    "LOT": {"sizing.mode", "sizing.fix_lot.value", "sizing.dynamic_scope"},
}

_PREFIX_SECTIONS = (
    ("sizing.detect.", "DETEKSI"),
    ("strategy.", "STRATEGI"),
    ("pooling.", "STRATEGI"),
    ("tags.", "STRATEGI"),
    ("question.", "PERTANYAAN"),
    ("simulation.", "SIMULASI"),
    ("floating.", "FLOATING_WAKTU"),
    ("server_time.", "FLOATING_WAKTU"),
    ("vol_model.", "MODEL_HARGA"),
    ("evt.", "MODEL_HARGA"),
    ("mode_p.", "MODEL_HARGA"),
    ("edge.", "EDGE"),
    ("compute.", "KOMPUTASI"),
    ("validity.", "KOMPUTASI"),
    ("forecast.", "FORECAST"),
)


def _section_for(key: str) -> str:
    for sid, keys in _KEY_SECTIONS.items():
        if key in keys:
            return sid
    if key == "seed":
        return "SIMULASI"
    for prefix, sid in _PREFIX_SECTIONS:
        if key.startswith(prefix):
            return sid
    raise ValueError(f"schema key tidak terpetakan ke seksi: {key}")


def _control_for(ptype: str) -> str:
    if ptype == "enum":
        return "dropdown"
    if ptype == "bool":
        return "toggle"
    if ptype in ("int", "float"):
        return "number"
    if ptype in ("int_list", "float_list"):
        return "list"
    return "text"


def _set_path(cfg: dict, key: str, value) -> None:
    cur = cfg
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _default_config(schema: dict) -> dict:
    cfg: dict = {}
    for p in schema["params"]:
        _set_path(cfg, p["key"], p.get("default"))
    return cfg


def _adapt_validator(validate_fn):
    """Terima validator berbentuk f(cfg, schema) maupun f(cfg)."""
    try:
        sig = inspect.signature(validate_fn)
    except (TypeError, ValueError):
        return lambda cfg, schema: validate_fn(cfg, schema)
    params = list(sig.parameters.values())
    has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
    positional = [
        p for p in params if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    if not has_varargs and len(positional) <= 1:
        return lambda cfg, schema: validate_fn(cfg)
    return lambda cfg, schema: validate_fn(cfg, schema)


_LEDGER_BASE = {
    "symbol": "XAUUSD",
    "engine.mode": "ledger",
    "connector.source": "mt5_api",
    "account.reference_capital": 10000.0,
    "sizing.mode": "FIX_LOT",
    "sizing.fix_lot.value": 0.10,
    "sizing.dynamic_scope": "fixed_lot_counterfactual",
    "question.x_pct": 20.0,
    "question.horizon.value": 120,
    "question.horizon.unit": "days",
    "simulation.generator": "time_block",
    "simulation.bucket": "1D",
    "floating.mode": "off",
    "edge.policy": "shrink",
    "seed": 20261204,
    "forecast.enabled": False,
}

_PRICE_BASE = {
    "symbol": "XAUUSD",
    "engine.mode": "price",
    "connector.source": "mt5_api",
    "account.reference_capital": 10000.0,
    "question.x_pct": 20.0,
    "question.horizon.value": 120,
    "question.horizon.unit": "days",
    "simulation.bucket": "1D",
    "floating.mode": "off",
    "vol_model.model": "garch",
    "vol_model.distribution": "t",
    "mode_p.drift": 0.0,
    "edge.policy": "shrink",
    "seed": 20261204,
    "forecast.enabled": False,
}

STRATEGY_PRESETS = (
    {
        "id": "ledger_fixed_lot",
        "label": "Ledger — Lot Tetap (Konservatif)",
        "description": (
            "Mode L dari riwayat deal dengan lot tetap 0,10 dan floating dimatikan; modal referensi 10.000 (sesuaikan)."
        ),
        "overrides": dict(_LEDGER_BASE),
    },
    {
        "id": "ledger_dynamic_as_traded",
        "label": "Ledger — Lot Dinamis (As-Traded)",
        "description": "Mode L mengikuti lot historis apa adanya (DYNAMIC_LOT as_traded); floating dimatikan.",
        "overrides": {
            **_LEDGER_BASE,
            "sizing.mode": "DYNAMIC_LOT",
            "sizing.dynamic_scope": "as_traded",
        },
    },
    {
        "id": "ledger_recorder_float",
        "label": "Ledger — Floating Recorder EA",
        "description": (
            "Mode L + drawdown mengambang MTM dari snapshot Recorder EA di folder data "
            "(bucket 1D); lot dinamis as_traded."
        ),
        "overrides": {
            **_LEDGER_BASE,
            "connector.source": "recorder_ea",
            "sizing.mode": "DYNAMIC_LOT",
            "sizing.dynamic_scope": "as_traded",
            "floating.mode": "recorder",
        },
    },
    {
        "id": "price_fhs_garch",
        "label": "Harga Sintetis — FHS-GARCH-t",
        "description": "Mode P: return bar disintesis dengan FHS-GARCH-t (butuh bars CSV atau MT5); tanpa forecast.",
        "overrides": dict(_PRICE_BASE),
    },
    {
        "id": "price_forecast_research",
        "label": "Harga Sintetis + Forecast (Riset Mode F)",
        "description": (
            "Mode P + forecast arah aktif dengan biaya slippage 0,3; status klaim tetap mengikuti bukti walk-forward."
        ),
        "overrides": {
            **_PRICE_BASE,
            "forecast.enabled": True,
            "forecast.source": "model",
            "forecast.primary_horizon_days": 1,
            "forecast.horizons_days": [1, 3, 5],
            "forecast.costs.slippage_price": 0.3,
        },
    },
)


def _preset_values(schema: dict, overrides: dict) -> dict:
    keys = {p["key"] for p in schema["params"]}
    unknown = sorted(set(overrides) - keys)
    if unknown:
        raise ValueError(f"preset memuat key di luar skema: {unknown}")
    return {p["key"]: overrides.get(p["key"], p.get("default")) for p in schema["params"]}


def build_schema_view(schema: dict, validate_fn) -> dict:
    """View model turunan dari skema tunggal (CR-2026-12-18-04)."""
    defaults = _default_config(schema)
    v = _adapt_validator(validate_fn)(defaults, schema)
    ignored = set(v.get("ignored_inactive", []))
    params = []
    for p in schema["params"]:
        key = p["key"]
        section = _section_for(key)
        warn = p.get("warn") or []
        warn_msgs = [w.get("msg", "") if isinstance(w, dict) else str(w) for w in warn]
        label = p.get("label", key)
        wide = len(label) > 30 or any(len(m) > 44 for m in warn_msgs)
        item = dict(p)
        item.update(
            control=_control_for(p["type"]),
            section=section,
            section_order=SECTION_ORDER[section],
            wide=wide,
            warn_msgs=warn_msgs,
            help=p.get("help") or "",
            active=key not in ignored,
        )
        params.append(item)
    return {
        "schema_version": schema.get("schema_version"),
        "sections": [{"id": sid, "title": title, "order": SECTION_ORDER[sid]} for sid, title in SECTIONS],
        "params": params,
        "rules": schema.get("rules", []),
        "presets": [
            {
                "id": pr["id"],
                "label": pr["label"],
                "description": pr["description"],
                "values": _preset_values(schema, pr["overrides"]),
            }
            for pr in STRATEGY_PRESETS
        ],
    }


def _host_ok(host_header: str | None) -> bool:
    if not host_header:
        return False
    try:
        host = urlsplit("//" + host_header).hostname
    except ValueError:
        return False
    if host is not None:
        host = host.lower()
    return host in HOSTS


class _AppState:
    def __init__(self, journal_path, runs_dir, data_paths=None):
        self.lock = threading.Lock()
        self.state = "IDLE"
        self.job_id = None
        self.config_hash = None
        self.error = None
        self.events: list[dict] = []
        self.subscribers: list[queue.Queue] = []
        self.report: dict | None = None
        self.journal_path = Path(journal_path)
        self.runs_dir = Path(runs_dir) if runs_dir else None
        self.data_paths = data_paths if data_paths is not None else {"deals": None, "bars": None}


def _data_payload(data_paths):
    body = {}
    for key in ("deals", "bars"):
        value = data_paths.get(key)
        body[key] = value or ""
        body[key + "_exists"] = bool(value and Path(value).is_file())
    mt5 = check_mt5_status()
    body["mt5_available"] = mt5["available"]
    body["mt5_detail"] = mt5["detail"]
    return body


def _make_server(schema, validate_fn, config_hash_fn, job_fn, journal_path, ports=None, runs_dir=None, data_paths=None):
    st = _AppState(journal_path, runs_dir, data_paths)
    call_validate = _adapt_validator(validate_fn)
    view = build_schema_view(schema, call_validate)

    def sink(job_id):
        def _sink(ev):
            out = {
                "stage": ev.get("stage"),
                "pct": ev.get("pct"),
                "msg": ev.get("msg"),
                "job_id": job_id,
            }
            with st.lock:
                st.events.append(out)
                subs = list(st.subscribers)
            for q in subs:
                q.put(out)
            if out["stage"] in END_STAGES:
                for q in subs:
                    q.put(None)

        return _sink

    def run_job(job_id, eff_cfg, cfg_hash):
        from mclab.report.journal import Telemetry

        telemetry = Telemetry(sink=sink(job_id))
        jr = JobJournal(st.journal_path, config_hash=cfg_hash, symbol=eff_cfg.get("symbol"), job_id=job_id)

        def emit(stage_or_event, pct=None, msg=None):
            if isinstance(stage_or_event, dict):
                telemetry.emit(stage_or_event.get("stage"), stage_or_event.get("pct"), stage_or_event.get("msg"))
            else:
                telemetry.emit(stage_or_event, pct, msg)

        final = "FAILED"
        final_msg = None
        try:
            result = job_fn(eff_cfg, emit)
            if isinstance(result, dict) and result.get("schema_version"):
                summary = report_text_summary(result)
                if st.runs_dir is not None:
                    st.runs_dir.mkdir(parents=True, exist_ok=True)
                    write_report(result, st.runs_dir / f"webui-{job_id}.json")
                entry = {
                    "job_id": job_id,
                    "summary": summary,
                    "report": result,
                    "forecast": result.get("forecast"),
                }
                with st.lock:
                    st.report = entry
            final = "DONE"
        except BaseException as exc:  # fail loud and record it (NFR-04)
            final_msg = f"{type(exc).__name__}: {exc}"
        try:
            if final == "DONE":
                jr.done()
            else:
                jr.failed(final_msg or "job gagal tanpa pesan")
        except BaseException as exc:
            if final == "DONE":
                final = "FAILED"
                final_msg = f"journal: {type(exc).__name__}: {exc}"
            else:
                final_msg = f"{final_msg}; journal: {type(exc).__name__}: {exc}"
        with st.lock:
            st.state = final
            st.error = final_msg
        try:
            telemetry.finish(final == "DONE", msg="selesai" if final == "DONE" else final_msg)
        except BaseException as exc:
            # Telemetry must still close SSE subscribers even if ordering fails.
            with st.lock:
                st.error = f"{final_msg or ''}; telemetry: {type(exc).__name__}: {exc}"
                err = st.error
            fallback = {"stage": final, "pct": 100 if final == "DONE" else None, "msg": err, "job_id": job_id}
            with st.lock:
                st.events.append(fallback)
                subs = list(st.subscribers)
            for q in subs:
                q.put(fallback)
                q.put(None)

    def run_job_guard(job_id, eff_cfg, cfg_hash):
        try:
            run_job(job_id, eff_cfg, cfg_hash)
        except BaseException as exc:  # never leave a job stuck in RUNNING
            err = f"{type(exc).__name__}: {exc}"
            fallback = {"stage": "FAILED", "pct": None, "msg": err, "job_id": job_id}
            with st.lock:
                st.state = "FAILED"
                st.error = err
                st.events.append(fallback)
                subs = list(st.subscribers)
            for q in subs:
                q.put(fallback)
                q.put(None)

    class Handler(BaseHTTPRequestHandler):
        server_version = "mclab-webui"
        sys_version = ""

        def log_message(self, format, *args):
            return

        def _headers(self, content_type, extra=None):
            self.send_header("Content-Type", content_type)
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            for k, v in (extra or {}).items():
                self.send_header(k, v)

        def _send_json(self, code, obj, extra=None):
            body = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(code)
            self._headers("application/json; charset=utf-8", {"Cache-Control": "no-store", **(extra or {})})
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_text(self, code, text, content_type, extra=None):
            body = text.encode("utf-8")
            self.send_response(code)
            self._headers(content_type, extra)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_asset(self, path):
            name, mime = ASSETS[path]
            file_path = STATIC_DIR / name
            if not file_path.is_file():
                return self._send_json(404, {"error": "asset_missing"})
            data = file_path.read_bytes()
            self.send_response(200)
            self._headers(mime, {"Cache-Control": "no-cache"})
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _send_sse(self):
            q: queue.Queue = queue.Queue()
            with st.lock:
                replay = list(st.events) if st.state == "RUNNING" else []
                st.subscribers.append(q)
            self.close_connection = True
            self.send_response(200)
            self._headers("text/event-stream; charset=utf-8", {"Cache-Control": "no-cache", "Connection": "close"})
            self.end_headers()

            def write_event(ev):
                self.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode())
                self.wfile.flush()

            try:
                for ev in replay:
                    write_event(ev)
                    if ev.get("stage") in END_STAGES:
                        return
                while True:
                    try:
                        ev = q.get(timeout=10)
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                        continue
                    if ev is None:
                        return
                    write_event(ev)
                    if ev.get("stage") in END_STAGES:
                        return
            except (BrokenPipeError, ConnectionResetError, OSError):
                return
            finally:
                with st.lock:
                    if q in st.subscribers:
                        st.subscribers.remove(q)

        def do_GET(self):
            if not _host_ok(self.headers.get("Host")):
                return self._send_json(403, {"error": "bad_host"})
            parsed = urlsplit(self.path)
            path = parsed.path
            if path in ASSETS:
                return self._send_asset(path)
            query = parse_qs(parsed.query)

            def schema_route():
                return self._send_json(200, view)

            def status_route():
                with st.lock:
                    body = {
                        "state": st.state,
                        "job_id": st.job_id,
                        "config_hash": st.config_hash,
                        "error": st.error,
                        "has_report": bool(st.report and st.report["job_id"] == st.job_id),
                    }
                return self._send_json(200, body)

            def journal_route():
                entries = read_journal(st.journal_path)
                text = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries)
                return self._send_text(200, text, "application/x-ndjson; charset=utf-8", {"Cache-Control": "no-store"})

            def data_route():
                with st.lock:
                    body = _data_payload(st.data_paths)
                return self._send_json(200, body)

            def report_route():
                job_id = query.get("job_id", [None])[0]
                with st.lock:
                    entry = st.report if (st.report and (job_id is None or st.report["job_id"] == job_id)) else None
                if entry is None:
                    return self._send_json(404, {"error": "report_not_found", "job_id": job_id})
                return self._send_json(200, entry)

            def events_route():
                return self._send_sse()

            get_routes = {
                "/api/schema": schema_route,
                "/api/status": status_route,
                "/api/journal": journal_route,
                "/api/report": report_route,
                "/api/events": events_route,
                "/api/data": data_route,
            }
            handler = get_routes.get(path)
            if handler is None:
                return self._send_json(404, {"error": "not_found"})
            return handler()

        def do_POST(self):
            if not _host_ok(self.headers.get("Host")):
                return self._send_json(403, {"error": "bad_host"})
            if self.headers.get("X-MC-Lab") != "1":
                return self._send_json(403, {"error": "missing_header"})
            path = urlsplit(self.path).path
            try:
                length = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                return self._send_json(400, {"error": "bad_content_length"})
            if length > MAX_BODY:
                return self._send_json(413, {"error": "body_too_large"})
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                cfg = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return self._send_json(400, {"error": "bad_json"})
            if not isinstance(cfg, dict):
                return self._send_json(400, {"error": "bad_json"})

            def validated(route):
                def wrapper():
                    return route(call_validate(cfg, schema))

                return wrapper

            def data_update():
                updates = {}
                for key in ("deals", "bars"):
                    raw_value = cfg.get(key, "")
                    if raw_value is None:
                        raw_value = ""
                    if not isinstance(raw_value, str):
                        return self._send_json(400, {"error": "path_harus_string", "key": key})
                    raw_value = raw_value.strip()
                    if not raw_value:
                        updates[key] = None
                        continue
                    candidate = Path(raw_value).expanduser()
                    if not candidate.is_absolute():
                        candidate = Path.cwd() / candidate
                    if not candidate.is_file():
                        return self._send_json(400, {"error": "file_tidak_ditemukan", "key": key, "path": raw_value})
                    updates[key] = str(candidate.resolve())
                with st.lock:
                    st.data_paths.update(updates)
                    body = _data_payload(st.data_paths)
                return self._send_json(200, body)

            def jobs_route(res):
                if not res.get("ok"):
                    return self._send_json(422, {**res, "error": "invalid_config"})
                with st.lock:
                    if st.state == "RUNNING":
                        return self._send_json(409, {"error": "job_already_running", "job_id": st.job_id})
                    job_id = new_job_id()
                    eff = res["effective"]
                    cfg_hash = config_hash_fn(eff)
                    st.state = "RUNNING"
                    st.job_id = job_id
                    st.config_hash = cfg_hash
                    st.error = None
                    st.events = []
                threading.Thread(target=run_job_guard, args=(job_id, eff, cfg_hash), daemon=True).start()
                return self._send_json(202, {"job_id": job_id, "config_hash": cfg_hash})

            post_routes = {
                "/api/validate": validated(lambda res: self._send_json(200, res)),
                "/api/inactive": validated(
                    lambda res: self._send_json(200, {"ignored_inactive": res.get("ignored_inactive", [])})
                ),
                "/api/jobs": validated(jobs_route),
                "/api/data": data_update,
            }
            handler = post_routes.get(path)
            if handler is None:
                return self._send_json(404, {"error": "not_found"})
            return handler()

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    last_err = None
    port_list = tuple(ports or DEFAULT_PORTS)
    for index, port in enumerate(port_list):
        try:
            srv = Server(("127.0.0.1", port), Handler)
            return srv, srv.server_address[1]
        except OSError as exc:
            last_err = exc
            if index + 1 < len(port_list):
                print(f"mclab webui: port {port} sedang dipakai, mencoba port berikutnya", file=sys.stderr, flush=True)
    raise OSError(f"tidak ada port tersedia untuk WebUI: {last_err}")


def make_server(schema, validate_fn, config_hash_fn, job_fn, journal_path, ports=None, runs_dir=None, data_paths=None):
    """Buat server WebUI lokal; mengembalikan (server, port)."""
    return _make_server(schema, validate_fn, config_hash_fn, job_fn, journal_path, ports, runs_dir, data_paths)


def make_pipeline_job(deals_path, bars_path, schema):
    """Job nyata WebUI: pipeline Mode L atas berkas deals/bars yang diberikan pemilik.

    deals_path boleh berupa dict bersama {"deals": ..., "bars": ...} agar path dapat
    diubah dari UI (/api/data) sebelum job dijalankan.
    """

    def current_paths():
        if isinstance(deals_path, dict):
            return deals_path.get("deals"), deals_path.get("bars")
        return deals_path, bars_path

    def job(cfg, emit):
        from mclab.data.source import load_inputs
        from mclab.pipeline import run_ledger_pipeline

        cur_deals, cur_bars = current_paths()
        if cur_deals and not Path(cur_deals).is_file():
            raise ValueError(f"WebUI: berkas deals tidak ditemukan: {cur_deals}")
        if cur_bars and not Path(cur_bars).is_file():
            raise ValueError(f"WebUI: berkas bars tidak ditemukan: {cur_bars}")
        emit("LOADING_DATA", pct=4, msg="menyiapkan sumber data (mt5_api otomatis atau CSV)")
        loaded = load_inputs(cfg, deals_path=cur_deals, bars_path=cur_bars, emit=emit)
        if loaded["notice"]:
            emit("LOADING_DATA", pct=6, msg=loaded["notice"])
        return run_ledger_pipeline(
            loaded["deals"],
            loaded["bars"],
            cfg,
            schema,
            balance_now=loaded["balance_now"],
            emit=emit,
            recorder=loaded.get("recorder"),
        )

    return job


def should_open_browser(open_browser=True, env=None):
    """Browser default dibuka kecuali dimatikan (--no-open), CI, atau MCLAB_NO_BROWSER."""
    if not open_browser:
        return False
    env = os.environ if env is None else env
    return not (env.get("CI") or env.get("MCLAB_NO_BROWSER"))


def open_default_browser(url):
    """Buka URL di browser default pemilik; kegagalan dilaporkan ke stderr, tidak ditelan."""
    try:
        opened = webbrowser.open(url)
    except Exception as exc:
        print(
            f"mclab webui: browser tidak dapat dibuka otomatis ({type(exc).__name__}: {exc}); buka manual: {url}",
            file=sys.stderr,
        )
        return False
    if not opened:
        print(f"mclab webui: browser tidak dapat dibuka otomatis; buka manual: {url}", file=sys.stderr)
    return opened


def find_running_webui(ports=DEFAULT_PORTS, timeout=0.3):
    """Cari instance WebUI mclab yang sudah hidup di 127.0.0.1 pada rentang port."""
    for port in ports or DEFAULT_PORTS:
        url = f"http://127.0.0.1:{port}/api/status"
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                status = resp.status
                if not str(resp.headers.get("Server", "")).startswith("mclab-webui"):
                    continue
                body = json.loads(resp.read().decode("utf-8"))
        except (OSError, ValueError, urllib.error.URLError):
            continue
        if status == 200 and isinstance(body, dict) and "state" in body:
            return port
    return None


def run_webui(
    schema, deals_path=None, bars_path=None, port=None, runs_dir="runs", journal_path=None, open_browser=True
):
    """Jalankan server WebUI sampai dihentikan (Ctrl+C)."""
    from mclab.config.validator import validate_config
    from mclab.core.hashing import config_hash

    runs = Path(runs_dir)
    journal = journal_path or (runs / "journal.jsonl")
    ports = (port,) if port else DEFAULT_PORTS
    paths = {"deals": str(deals_path) if deals_path else None, "bars": str(bars_path) if bars_path else None}
    existing = find_running_webui(ports)
    if existing is not None:
        url = f"http://127.0.0.1:{existing}/"
        print(f"mclab webui: sudah berjalan di {url}; memakai instance yang sama", flush=True)
        if should_open_browser(open_browser):
            open_default_browser(url)
        return existing
    job = make_pipeline_job(paths, paths, schema)
    srv, bound = make_server(
        schema, validate_config, config_hash, job, journal, ports=ports, runs_dir=runs, data_paths=paths
    )
    url = f"http://127.0.0.1:{bound}/"
    print(f"mclab webui: {url}", flush=True)
    if should_open_browser(open_browser):
        threading.Thread(target=open_default_browser, args=(url,), daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return bound
