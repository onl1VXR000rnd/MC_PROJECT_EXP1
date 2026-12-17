import json
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INDEX_HTML = r"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><title>MC Lab - panel kontrol</title>
<style>
 body{font:14px/1.4 system-ui,sans-serif;margin:16px;max-width:980px}
 fieldset{margin:8px 0;padding:8px 12px} label{display:block;margin:6px 0}
 label span{display:inline-block;min-width:330px} .err{color:#b00020} .warn{color:#9a6700}
 .inactive{opacity:.45} pre{background:#f4f4f4;padding:8px;max-height:220px;overflow:auto}
 button{margin-right:8px;padding:4px 12px}
</style></head><body>
<h2>Monte Carlo Lab - panel kontrol</h2>
<p>Level: <select id="level"><option>basic</option><option>advanced</option><option>expert</option></select>
 <button id="btn-validate">Validasi</button><button id="btn-run">Jalankan</button><button id="btn-journal">Journal</button></p>
<form id="form" onsubmit="return false"></form>
<h3>Hasil validasi</h3><ul id="issues"></ul>
<h3>Telemetry</h3><pre id="log"></pre>
<h3>Journal</h3><pre id="journal"></pre>
<script>
const H = {"Content-Type": "application/json", "X-MC-Lab": "1"};
const RANK = {basic: 0, advanced: 1, expert: 2};
let SCHEMA = null;
const el = (t, p = {}) => Object.assign(document.createElement(t), p);

function control(p) {
  let c;
  if (p.type === "enum") { c = el("select"); c.append(el("option", {value: "", textContent: "(default)"}));
    p.choices.forEach(v => c.append(el("option", {value: v, textContent: v}))); }
  else if (p.type === "bool") { c = el("input", {type: "checkbox"}); }
  else if (p.type === "int" || p.type === "float") { c = el("input", {type: "number", step: "any"}); }
  else { c = el("input", {type: "text"}); }
  c.dataset.key = p.key; c.dataset.type = p.type; return c;
}
function build() {
  const form = document.getElementById("form"); form.innerHTML = "";
  SCHEMA.params.forEach(p => {
    const lab = el("label"); lab.dataset.level = p.level; lab.dataset.key = p.key;
    lab.append(el("span", {textContent: p.label + " [" + p.key + "]"}), control(p));
    form.append(lab);
  });
  applyLevel();
}
function applyLevel() {
  const lv = RANK[document.getElementById("level").value];
  document.querySelectorAll("#form label").forEach(l => { l.style.display = RANK[l.dataset.level] <= lv ? "" : "none"; });
}
function collect() {
  const cfg = {};
  document.querySelectorAll("#form [data-key]").forEach(c => {
    if (c.tagName === "LABEL") return;
    const t = c.dataset.type; let v;
    if (t === "bool") { if (!c.checked) return; v = true; }
    else { if (c.value.trim() === "") return;
      if (t === "int") v = parseInt(c.value, 10); else if (t === "float") v = parseFloat(c.value);
      else if (t === "float_list" || t === "int_list") v = c.value.split(",").map(s => Number(s.trim()));
      else v = c.value.trim(); }
    let cur = cfg; const parts = c.dataset.key.split(".");
    parts.slice(0, -1).forEach(k => { cur = cur[k] = cur[k] || {}; }); cur[parts[parts.length - 1]] = v;
  });
  return cfg;
}
async function post(url, body) {
  const r = await fetch(url, {method: "POST", headers: H, body: JSON.stringify(body)});
  return {status: r.status, data: await r.json()};
}
function show(res) {
  const ul = document.getElementById("issues"); ul.innerHTML = "";
  document.querySelectorAll("#form label").forEach(l => l.classList.remove("inactive"));
  (res.ignored_inactive || []).forEach(k => { const l = document.querySelector('label[data-key="' + k + '"]'); if (l) l.classList.add("inactive"); });
  (res.errors || []).forEach(e => ul.append(el("li", {className: "err", textContent: "ERROR " + e.key + ": " + e.msg})));
  (res.warnings || []).forEach(w => ul.append(el("li", {className: "warn", textContent: "PERINGATAN " + w.key + ": " + w.msg})));
  if (!(res.errors || []).length) ul.append(el("li", {id: "ok", textContent: "OK: konfigurasi valid"}));
}
document.getElementById("level").onchange = applyLevel;
document.getElementById("btn-validate").onclick = async () => show((await post("/api/validate", collect())).data);
document.getElementById("btn-run").onclick = async () => {
  const log = document.getElementById("log"); log.textContent = "";
  const r = await post("/api/jobs", collect());
  if (r.status !== 202) { show(r.data); log.textContent = "ditolak: HTTP " + r.status + " " + (r.data.error || ""); return; }
  const es = new EventSource("/api/events");
  es.onmessage = m => { const e = JSON.parse(m.data); log.textContent += e.stage + " " + (e.pct ?? "") + "% " + (e.msg || "") + "\n"; if (e.stage === "DONE" || e.stage === "FAILED") es.close(); };
};
document.getElementById("btn-journal").onclick = async () => {
  document.getElementById("journal").textContent = await (await fetch("/api/journal")).text();
};
fetch("/api/schema").then(r => r.json()).then(s => { SCHEMA = s; build(); });
</script></body></html>"""


def make_server(schema, validate_fn, hash_fn, job_fn, journal_path, host="127.0.0.1", ports=range(8008, 8019)):
    """Server stdlib murni. Bind HANYA ke 127.0.0.1; coba port 8008..8018. job_fn(cfg, emit) berjalan di thread."""
    state = {"state": "IDLE", "job_id": None, "events": [], "lock": threading.Lock()}

    def emit(ev):
        with state["lock"]:
            state["events"].append(ev)

    def run_job(job_id, cfg, cfg_hash):
        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        final = "DONE"
        try:
            job_fn(cfg, emit)
            emit({"stage": "DONE", "pct": 100})
        except Exception as e:                                   # kegagalan dicatat, bukan disembunyikan
            final = "FAILED"
            emit({"stage": "FAILED", "msg": repr(e)})
        with state["lock"]:
            state["state"] = final
        rec = {"job_id": job_id, "config_hash": cfg_hash, "symbol": cfg.get("symbol"), "state": final,
               "started_utc": started, "ended_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        with open(journal_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            raw = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _host_ok(self):                                      # tolak DNS rebinding
            return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, {"error": "bad_host"})
            if self.path == "/":
                return self._send(200, INDEX_HTML, "text/html")
            if self.path == "/api/schema":
                return self._send(200, schema)
            if self.path == "/api/status":
                with state["lock"]:
                    return self._send(200, {"state": state["state"], "job_id": state["job_id"]})
            if self.path == "/api/journal":
                try:
                    return self._send(200, open(journal_path, encoding="utf-8").read(), "text/plain")
                except FileNotFoundError:
                    return self._send(200, "", "text/plain")
            if self.path == "/api/events":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                i = 0
                while True:
                    with state["lock"]:
                        evs, running = state["events"][i:], state["state"] == "RUNNING"
                    for ev in evs:
                        self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    i += len(evs)
                    if not running and not evs:
                        return
                    time.sleep(0.05)
            return self._send(404, {"error": "not_found"})

        def do_POST(self):
            if not self._host_ok() or self.headers.get("X-MC-Lab") != "1":   # tolak lintas-origin / CSRF
                return self._send(403, {"error": "forbidden"})
            n = int(self.headers.get("Content-Length", 0))
            try:
                cfg = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "bad_json"})
            res = validate_fn(cfg, schema)
            if self.path == "/api/validate":
                return self._send(200, res)
            if self.path == "/api/jobs":
                if not res["ok"]:
                    return self._send(422, {**res, "error": "invalid_config"})
                with state["lock"]:
                    if state["state"] == "RUNNING":
                        return self._send(409, {"error": "job_already_running", "job_id": state["job_id"]})
                    state.update(state="RUNNING", job_id=f"job-{int(time.time() * 1000)}", events=[])
                    job_id = state["job_id"]
                h = hash_fn(res["effective"])
                threading.Thread(target=run_job, args=(job_id, res["effective"], h), daemon=True).start()
                return self._send(202, {"job_id": job_id, "config_hash": h})
            return self._send(404, {"error": "not_found"})

    for port in ports:
        try:
            return ThreadingHTTPServer((host, port), Handler), port
        except OSError:
            continue
    raise RuntimeError("tidak ada port bebas di rentang yang diminta")
