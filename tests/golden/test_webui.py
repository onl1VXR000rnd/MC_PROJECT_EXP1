import json, os, threading, time, urllib.request, urllib.error
import pytest

pytest.importorskip(
    "playwright.sync_api",
    reason=(
        "Playwright tidak terpasang; tes UI dilewati. Pasang opsional: "
        "pip install -e '.[dev,webui]' + playwright install chromium (atau pakai Edge terpasang)."
    ),
)
from mclab.config.validator import validate_config
from mclab.core.hashing import config_hash
from mclab.webui.server import make_server

# GX-03: sumber skema memakai skema repo (71 field, mc-params/0.4.0), bukan salinan kit (47 field, 0.3.0)
schema = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "schemas", "param_schema.json"), encoding="utf-8"))
JOURNAL = "_journal_test.jsonl"
if os.path.exists(JOURNAL):
    os.remove(JOURNAL)

def stub_job(cfg, emit):
    for i, st in enumerate(["LOADING_DATA", "ASSEMBLING", "SIMULATING", "REPORTING"]):
        emit({"stage": st, "pct": (i + 1) * 20, "msg": f"stub {cfg['symbol']}"})
        time.sleep(0.4)

srv, port = make_server(schema, validate_config, config_hash, stub_job, JOURNAL)
assert srv.server_address[0] == "127.0.0.1"
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"
print("port:", port)

def call(path, body=None, headers=None, host=None):
    h = dict(headers or {})
    if host: h["Host"] = host
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, headers=h, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

H = {"Content-Type": "application/json", "X-MC-Lab": "1"}
# keamanan
assert call("/api/validate", {"symbol": "X"}, {"Content-Type": "application/json"})[0] == 403      # tanpa header khusus
assert call("/api/schema", host="evil.example.com")[0] == 403                                      # Host salah (DNS rebinding)
# skema + validasi
st, body = call("/api/schema"); assert st == 200 and len(json.loads(body)["params"]) == 71  # GX-03: 47 -> 71
st, body = call("/api/validate", {"symbol": "XAUUSD,EURUSD"}, H)
assert st == 200 and json.loads(body)["errors"][0]["code"] == "pattern"
st, body = call("/api/jobs", {"symbol": "XAUUSD,EURUSD"}, H); assert st == 422
assert call("/api/validate", None, H)[0] in (200, 404)  # GET tidak dipakai; tidak boleh crash
# job: 202, lalu 409 saat berjalan
st, body = call("/api/jobs", {"symbol": "XAUUSD", "sizing": {"fix_lot": {"value": 100}}}, H)
assert st == 202, body
job = json.loads(body); print("job:", job)
assert call("/api/jobs", {"symbol": "XAUUSD"}, H)[0] == 409
assert json.loads(call("/api/status")[1])["state"] == "RUNNING"
# SSE
req = urllib.request.Request(base + "/api/events")
stages = []
with urllib.request.urlopen(req, timeout=15) as r:
    for line in r:
        line = line.decode().strip()
        if line.startswith("data:"):
            stages.append(json.loads(line[5:])["stage"])
assert stages[-1] == "DONE" and "SIMULATING" in stages, stages
time.sleep(0.3)
assert json.loads(call("/api/status")[1])["state"] == "DONE"
rec = [json.loads(l) for l in open(JOURNAL, encoding="utf-8")]
assert len(rec) == 1 and rec[0]["config_hash"] == job["config_hash"] and rec[0]["state"] == "DONE"
print("API OK; SSE stages:", stages)

# job gagal dicatat sebagai FAILED
def bad_job(cfg, emit): raise RuntimeError("boom")
srv2, port2 = make_server(schema, validate_config, config_hash, bad_job, JOURNAL, ports=range(port + 1, port + 10))
threading.Thread(target=srv2.serve_forever, daemon=True).start()
req = urllib.request.Request(f"http://127.0.0.1:{port2}/api/jobs", data=json.dumps({"symbol": "XAUUSD"}).encode(), headers=H, method="POST")
assert urllib.request.urlopen(req).status == 202
time.sleep(0.5)
assert [json.loads(l)["state"] for l in open(JOURNAL)][-1] == "FAILED"
print("FAILED dicatat di journal OK")

# ---- browser headless: form dibangkitkan dari skema, validasi, run, telemetry ----
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    try:
        b = pw.chromium.launch()
    except Exception:
        b = pw.chromium.launch(channel="msedge")
    pg = b.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(base + "/")
    pg.wait_for_selector("#form label")
    total = pg.locator("#form label").count()
    vis = lambda: pg.locator("#form label:visible").count()
    n_basic = sum(p["level"] == "basic" for p in schema["params"])
    n_adv = sum(p["level"] in ("basic", "advanced") for p in schema["params"])
    assert total == 71 and vis() == n_basic, (total, vis(), n_basic)  # GX-03: 47 -> 71
    pg.click('[data-level="advanced"]'); assert vis() == n_adv  # GX-03: #level -> segmen [data-level]
    pg.click('[data-level="expert"]'); assert vis() == 71  # GX-03: 47 -> 71
    pg.click('[data-level="basic"]')
    def validate():                                   # kosongkan hasil lama dulu agar tidak ada race
        pg.evaluate("document.getElementById('issues').innerHTML = ''")
        pg.click("#btn-validate"); pg.wait_for_selector("#issues li")
    def choose(key, value):                           # GX-03: select native -> dropdown kustom
        pg.click(f'[data-dd="{key}"] .dd__btn')
        pg.click(f'[data-dd="{key}"] .dd__opt[data-value="{value}"]')
    pg.fill('[data-control="symbol"]', "XAUUSD,EURUSD")
    validate(); assert pg.locator("#issues .err").count() == 1
    assert "pattern" not in pg.inner_text("#issues") and "tepat satu simbol" in pg.inner_text("#issues")
    pg.fill('[data-control="symbol"]', "XAUUSD")
    pg.fill('input[data-control="sizing.fix_lot.value"]', "0.009")
    validate(); assert pg.locator("#issues .err").count() == 1
    assert "minimum 0.01" in pg.inner_text("#issues")
    pg.fill('input[data-control="sizing.fix_lot.value"]', "100")
    validate(); assert pg.locator("#ok").count() == 1
    assert "lot besar" in pg.inner_text("#issues") and "ERROR" not in pg.inner_text("#issues")
    choose("sizing.mode", "DYNAMIC_LOT")
    validate(); assert pg.locator("#ok").count() == 1
    assert pg.locator('label[data-key="sizing.fix_lot.value"].inactive').count() == 1      # field lot manual dinonaktifkan
    choose("sizing.mode", "FIX_LOT")
    pg.click("#btn-run")
    pg.wait_for_selector("#log .log__line--done", timeout=15000)
    log = pg.inner_text("#log"); assert "SIMULATING" in log
    pg.click("#btn-journal"); pg.wait_for_selector("#journal:has-text('job-')")
    pg.screenshot(path="_webui.png", full_page=True)
    b.close()
assert not errs, errs
print("WebUI headless OK (71 field dibangkitkan dari skema; level, validasi, lot tanpa maksimum, run, telemetry, journal)")
print("ALL OK webui")
srv.shutdown()
srv2.shutdown()
for scratch in ("_webui.png", JOURNAL):
    if os.path.exists(scratch):
        os.remove(scratch)

GOLDEN_OK = True


# Semua pemeriksaan golden berjalan saat modul diimpor; item ini menandai hasilnya untuk pytest.
def test_webui_golden_ran():
    if not GOLDEN_OK:
        raise RuntimeError("golden webui tidak selesai")
