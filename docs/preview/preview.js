// Shim preview statis GitHub Pages: endpoint /api dilayani dari file preview-*.json.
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
