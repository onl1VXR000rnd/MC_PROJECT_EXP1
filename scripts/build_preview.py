"""Bangun preview statis WebUI untuk GitHub Pages di docs/preview/.

Preview memakai aset UI asli (index.html, style.css, app.js) dengan shim
preview.js yang melayani endpoint /api dari skema nyata dan fixture golden.
Tidak ada data karangan: view model berasal dari schemas/param_schema.json,
report berasal dari tests/golden/report_sample_v04.json.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
STATIC = REPO_ROOT / "src" / "mclab" / "webui" / "static"
OUT = REPO_ROOT / "docs" / "preview"
SCHEMA_PATH = REPO_ROOT / "schemas" / "param_schema.json"
SAMPLE_REPORT = REPO_ROOT / "tests" / "golden" / "report_sample_v04.json"
JOB_ID = "preview"
REPO_URL = "https://github.com/onl1VXR000rnd/MC_PROJECT_EXP1"

PREVIEW_CSS = """/* Preview statis GitHub Pages: banner di atas, sisanya token UI asli. */
body {
  display: flex;
  flex-direction: column;
  height: 100vh;
}
.preview-note {
  flex: 0 0 auto;
  padding: var(--space-2) var(--space-4);
  background: var(--surface-3);
  border-bottom: 1px solid var(--line);
  color: var(--text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-body);
  text-align: center;
}
.preview-note strong {
  color: var(--warn);
  letter-spacing: 0.04em;
}
.preview-note a {
  color: var(--focus);
}
.app {
  flex: 1 1 auto;
  height: auto;
  min-height: 0;
}
"""

PREVIEW_JS = """// Shim preview statis GitHub Pages: endpoint /api dilayani dari file preview-*.json.
// Data berasal dari skema nyata dan fixture golden; job tidak dijalankan di sini.
(function () {
  const base = new URL("./", document.baseURI);
  const realFetch = window.fetch.bind(window);
  const jsonResponse = (body, status) =>
    new Response(JSON.stringify(body), {
      status: status || 200,
      headers: { "Content-Type": "application/json" },
    });
  const textResponse = (text) =>
    new Response(text, {
      status: 200,
      headers: { "Content-Type": "application/x-ndjson" },
    });
  const cache = {};
  function loadText(name) {
    if (!cache[name]) {
      cache[name] = realFetch(new URL(name, base)).then((r) => {
        if (!r.ok) throw new Error("preview: gagal memuat " + name);
        return r.text();
      });
    }
    return cache[name];
  }
  window.fetch = async function (input, init) {
    const url = typeof input === "string" ? input : input.url;
    const path = new URL(url, location.href).pathname;
    const method = ((init && init.method) || "GET").toUpperCase();
    if (!path.includes("/api/")) return realFetch(input, init);
    if (method === "GET" && path.endsWith("/api/schema")) {
      return jsonResponse(JSON.parse(await loadText("preview-schema.json")));
    }
    if (method === "GET" && path.endsWith("/api/status")) {
      return jsonResponse(JSON.parse(await loadText("preview-status.json")));
    }
    if (method === "GET" && path.endsWith("/api/journal")) {
      return textResponse(await loadText("preview-journal.jsonl"));
    }
    if (method === "GET" && path.endsWith("/api/report")) {
      return jsonResponse(JSON.parse(await loadText("preview-report.json")));
    }
    if (method === "POST" && path.endsWith("/api/inactive")) {
      const status = JSON.parse(await loadText("preview-status.json"));
      return jsonResponse({ ignored_inactive: status.ignored_inactive || [] });
    }
    if (method === "POST" && path.endsWith("/api/validate")) {
      return jsonResponse({
        ok: false,
        errors: [
          {
            key: "preview",
            code: "preview_only",
            msg: "PREVIEW STATIS: validasi dan simulasi hanya berjalan di aplikasi lokal (jalankan start.py / tombol Start di README).",
          },
        ],
        warnings: [],
        effective: {},
        changed_from_default: [],
        ignored_inactive: [],
      });
    }
    if (method === "GET" && path.endsWith("/api/data")) {
      return jsonResponse({ deals: "", bars: "", deals_exists: false, bars_exists: false });
    }
    if (method === "POST" && path.endsWith("/api/data")) {
      return jsonResponse(
        { error: "preview_only: preview statis tidak menyimpan path; jalankan aplikasi lokal lewat start.py" },
        400
      );
    }
    if (method === "POST" && path.endsWith("/api/jobs")) {
      return jsonResponse(
        { error: "preview_only: preview statis tidak menjalankan job; jalankan aplikasi lokal lewat start.py" },
        409
      );
    }
    return jsonResponse({ error: "not_found" }, 404);
  };
  class PreviewEventSource {
    constructor(url) {
      this.url = url;
      this.readyState = 0;
      setTimeout(() => {
        this.readyState = 1;
        if (typeof this.onopen === "function") this.onopen();
      }, 0);
    }
    close() {
      this.readyState = 2;
    }
  }
  window.EventSource = PreviewEventSource;
})();
"""

PREVIEW_NOTE = (
    '<div class="preview-note"><strong>PREVIEW STATIS</strong> &mdash; data contoh dari fixture golden '
    "(bukan hasil data Anda). Validasi dan simulasi berjalan di aplikasi lokal: "
    f'<a href="{REPO_URL}">ikuti langkah Start di README</a>.</div>'
)


def build_index_html(source_html: str) -> str:
    html = source_html
    replacements = [
        (
            '<link rel="stylesheet" href="/static/style.css">',
            '<link rel="stylesheet" href="./style.css">\n<link rel="stylesheet" href="./preview.css">',
        ),
        (
            '<script type="module" src="/static/app.js"></script>',
            '<script src="./preview.js"></script>\n<script type="module" src="./app.js"></script>',
        ),
        (
            '</svg>\n\n<div class="app">',
            f'</svg>\n\n{PREVIEW_NOTE}\n\n<div class="app">',
        ),
    ]
    for old, new in replacements:
        if old not in html:
            raise RuntimeError(f"build_preview: pola tidak ditemukan di index.html: {old!r}")
        html = html.replace(old, new, 1)
    return html


def main():
    from mclab.config.validator import validate_config
    from mclab.report.writer import report_text_summary
    from mclab.webui.server import build_schema_view

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    view = build_schema_view(schema, validate_config)
    sample = json.loads(SAMPLE_REPORT.read_text(encoding="utf-8"))
    ignored = [p["key"] for p in view["params"] if p.get("active") is False]
    cfg_hash = (sample.get("config") or {}).get("config_hash")
    scope = sample.get("scope") if isinstance(sample.get("scope"), dict) else {}
    status = {
        "state": "DONE",
        "job_id": JOB_ID,
        "config_hash": cfg_hash,
        "error": None,
        "has_report": True,
        "ignored_inactive": ignored,
    }
    report_payload = {
        "job_id": JOB_ID,
        "summary": report_text_summary(sample),
        "report": sample,
        "forecast": sample.get("forecast"),
    }
    journal_entry = {
        "job_id": JOB_ID,
        "config_hash": cfg_hash,
        "symbol": scope.get("symbol"),
        "state": "DONE",
        "started_utc": sample.get("created_utc"),
        "ended_utc": sample.get("created_utc"),
        "duration_s": 0.0,
        "msg": "preview statis: sampel fixture golden (bukan hasil data pengguna)",
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (REPO_ROOT / "docs" / ".nojekyll").write_text("", encoding="utf-8")
    (REPO_ROOT / "docs" / "index.html").write_text(
        '<!doctype html>\n<html lang="id"><head><meta charset="utf-8">'
        '<meta http-equiv="refresh" content="0; url=./preview/">'
        "<title>MC LAB — Preview WebUI</title></head>"
        '<body><p><a href="./preview/">Buka Preview WebUI Control Panel</a></p></body></html>\n',
        encoding="utf-8",
    )
    (OUT / "index.html").write_text(
        build_index_html((STATIC / "index.html").read_text(encoding="utf-8")), encoding="utf-8"
    )
    shutil.copyfile(STATIC / "style.css", OUT / "style.css")
    shutil.copyfile(STATIC / "app.js", OUT / "app.js")
    (OUT / "preview.css").write_text(PREVIEW_CSS, encoding="utf-8")
    (OUT / "preview.js").write_text(PREVIEW_JS, encoding="utf-8")
    (OUT / "preview-schema.json").write_text(json.dumps(view, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "preview-status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "preview-report.json").write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "preview-journal.jsonl").write_text(json.dumps(journal_entry, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"preview ditulis ke {OUT.relative_to(REPO_ROOT)} ({len(view['params'])} field)")


if __name__ == "__main__":
    main()
