// ============ 1. API CONTRACT ============
// Endpoints (PRD-M2 §3 / FINAL 16.7):
//   GET  /api/schema            -> view model 71 field + sections + rules
//   GET  /api/status            -> {state, job_id, config_hash, error}
//   GET  /api/journal           -> JSONL, satu baris per job
//   GET  /api/events            -> SSE data: {stage, pct, msg, job_id}
//   POST /api/validate          -> 200 {ok, errors, warnings, effective, changed_from_default, ignored_inactive}
//   POST /api/inactive          -> 200 {ignored_inactive: [...]}
//   POST /api/jobs              -> 202 {job_id, config_hash} | 422 | 409
//   GET  /api/report?job_id=... -> 200 {job_id, summary, report, forecast} | 404
//   GET  /api/data              -> {deals, bars, deals_exists, bars_exists}
//   POST /api/data              -> 200 {deals, bars, deals_exists, bars_exists} | 400
// Error shape: {ok:false, kind:'network'|'http'|'parse', status?, message}
const API = {
  schema: "/api/schema",
  status: "/api/status",
  journal: "/api/journal",
  events: "/api/events",
  validate: "/api/validate",
  inactive: "/api/inactive",
  jobs: "/api/jobs",
  report: "/api/report",
  data: "/api/data",
};
const REQUEST_TIMEOUT_MS = 15000;

async function request(path, { method = "GET", body = null } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  const headers = {};
  if (method === "POST") {
    headers["Content-Type"] = "application/json";
    headers["X-MC-Lab"] = "1";
  }
  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: body === null ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (err) {
    clearTimeout(timer);
    const timeout = err && err.name === "AbortError";
    return {
      ok: false,
      kind: "network",
      status: 0,
      message: timeout ? "timeout" : "tidak ada koneksi",
    };
  }
  clearTimeout(timer);
  const contentType = response.headers.get("Content-Type") || "";
  let text;
  try {
    text = await response.text();
  } catch (err) {
    return { ok: false, kind: "network", status: response.status, message: "tidak ada koneksi" };
  }
  if (contentType.includes("application/json")) {
    try {
      const data = text ? JSON.parse(text) : {};
      if (!response.ok) {
        return {
          ok: false,
          kind: "http",
          status: response.status,
          message: data.error ? String(data.error) : "HTTP " + response.status,
          data,
        };
      }
      return { ok: true, status: response.status, data };
    } catch (err) {
      return { ok: false, kind: "parse", status: response.status, message: "respons bukan JSON" };
    }
  }
  if (!response.ok) {
    return {
      ok: false,
      kind: "http",
      status: response.status,
      message: "HTTP " + response.status,
      text,
    };
  }
  return { ok: true, status: response.status, text, data: null };
}

function openEvents({ onOpen, onEvent, onError }) {
  const es = new EventSource(API.events);
  es.onopen = () => onOpen();
  es.onmessage = (msg) => {
    let ev;
    try {
      ev = JSON.parse(msg.data);
    } catch (err) {
      return;
    }
    onEvent(ev);
  };
  es.onerror = () => onError();
  return es;
}

// ============ 2. STATE ============
const state = {
  schema: { loading: true, data: null, error: null },
  status: { state: "IDLE", job_id: null, config_hash: null, error: null },
  level: "basic",
  presetId: "",
  validation: {
    loading: false,
    checked: false,
    errors: [],
    warnings: [],
    ignored: [],
    error: null,
    blocked: false,
  },
  telemetry: { lines: [] },
  journal: { loading: true, lines: [], error: null },
  report: { loading: true, data: null, error: null },
  forecast: { loading: true, data: null, error: null },
  dataPaths: {
    deals: "",
    bars: "",
    mt5Available: false,
    mt5Detail: "",
    status: "MEMUAT …",
    kind: "",
    saving: false,
    loaded: false,
  },
  sse: "MENYAMBUNG",
  offline: false,
};
const subscribers = [];

function subscribe(fn) {
  subscribers.push(fn);
}

function set(patch) {
  Object.assign(state, patch);
  for (const fn of subscribers) fn();
}

// ============ 3. RENDER: FORM ============
const LEVELS = ["basic", "advanced", "expert"];

function fieldId(key) {
  return "f-" + key.replace(/\./g, "-");
}

function create(tag, attrs = {}, text = null) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "className") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k === "dataset") Object.assign(el.dataset, v);
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  if (text !== null) el.textContent = text;
  return el;
}

function setNested(target, key, value) {
  const parts = key.split(".");
  let cur = target;
  for (let i = 0; i < parts.length - 1; i += 1) {
    if (!cur[parts[i]] || typeof cur[parts[i]] !== "object") cur[parts[i]] = {};
    cur = cur[parts[i]];
  }
  cur[parts[parts.length - 1]] = value;
}

function controlFor(p) {
  const id = fieldId(p.key);
  if (p.control === "dropdown") {
    const wrap = create("div", { className: "dd", dataset: { dd: p.key } });
    const hidden = create("input", {
      type: "hidden",
      id,
      name: p.key,
      "data-control": p.key,
      "data-type": p.type,
      "data-enum-number": String((p.choices || []).some((c) => typeof c === "number")),
    });
    const choices = p.choices || [];
    const def = p.default === null || p.default === undefined ? "" : String(p.default);
    hidden.value = def;
    const btn = create("button", {
      type: "button",
      className: "dd__btn",
      id: id + "-btn",
      "aria-haspopup": "listbox",
      "aria-expanded": "false",
      "aria-label": p.label + " (" + p.key + ")",
    });
    const valSpan = create("span", { className: "dd__value" }, def === "" ? "—" : def);
    const chev = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    chev.setAttribute("class", "dd__chev");
    chev.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#i-chev");
    chev.appendChild(use);
    btn.appendChild(valSpan);
    btn.appendChild(chev);
    const list = create("ul", {
      className: "dd__list",
      role: "listbox",
      id: id + "-list",
      hidden: true,
    });
    btn.setAttribute("aria-controls", id + "-list");
    for (const choice of choices) {
      const val = String(choice);
      const li = create("li", {
        className: "dd__opt",
        role: "option",
        id: id + "-opt-" + choices.indexOf(choice),
        "data-value": val,
        "aria-selected": val === def ? "true" : "false",
      });
      li.appendChild(create("span", {}, val));
      const tail = create("span", { className: "dd__def" }, val === String(p.default) ? "(default)" : "");
      li.appendChild(tail);
      const check = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      check.setAttribute("class", "dd__check");
      check.setAttribute("aria-hidden", "true");
      const use2 = document.createElementNS("http://www.w3.org/2000/svg", "use");
      use2.setAttribute("href", "#i-check");
      check.appendChild(use2);
      li.appendChild(check);
      list.appendChild(li);
    }
    wrap.appendChild(hidden);
    wrap.appendChild(btn);
    wrap.appendChild(list);
    return wrap;
  }
  if (p.control === "toggle") {
    const btn = create("button", {
      type: "button",
      className: "toggle",
      id,
      name: p.key,
      role: "switch",
      "aria-checked": p.default ? "true" : "false",
      "data-control": p.key,
      "data-type": "bool",
      "data-on": p.default ? "true" : "false",
    });
    const track = create("span", { className: "toggle__track" });
    track.appendChild(create("span", { className: "toggle__knob" }));
    btn.appendChild(track);
    btn.appendChild(create("span", { className: "toggle__label" }, p.default ? "ON" : "OFF"));
    return btn;
  }
  const isList = p.control === "list";
  const isNumber = p.control === "number";
  let value = "";
  if (Array.isArray(p.default)) value = p.default.join(", ");
  else if (p.default !== null && p.default !== undefined) value = String(p.default);
  const input = create("input", {
    className: "input",
    id,
    name: p.key,
    type: isNumber ? "number" : "text",
    step: isNumber ? "any" : null,
    inputmode: isNumber ? "decimal" : null,
    placeholder: isList ? "pisahkan dengan koma" : "",
    "data-control": p.key,
    "data-type": p.type,
    autocomplete: "off",
  });
  input.value = value;
  return input;
}

function renderForm() {
  const host = document.getElementById("form-sections");
  const schema = state.schema.data;
  if (state.schema.loading) {
    host.replaceChildren(create("p", { className: "empty" }, "MEMUAT …"));
    return;
  }
  if (state.schema.error) {
    host.replaceChildren(create("p", { className: "empty empty--error" }, "GAGAL MEMUAT SKEMA: " + state.schema.error));
    return;
  }
  if (!schema) return;
  const bySection = new Map();
  for (const section of schema.sections || []) bySection.set(section.id, []);
  for (const p of schema.params || []) {
    if (!bySection.has(p.section)) bySection.set(p.section, []);
    bySection.get(p.section).push(p);
  }
  const sections = (schema.sections || []).slice().sort((a, b) => a.order - b.order);
  const nodes = [];
  for (const section of sections) {
    const params = bySection.get(section.id) || [];
    if (!params.length) continue;
    const sec = create("section", {
      className: "section",
      "data-section": section.id,
      "data-levels": LEVELS.join(" "),
    });
    const head = create("div", { className: "section__head" });
    head.appendChild(create("span", { className: "section__num" }, String(section.order).padStart(2, "0")));
    head.appendChild(create("h2", { className: "section__title" }, section.title));
    head.appendChild(create("span", { className: "section__rule" }));
    head.appendChild(create("span", { className: "section__count" }, params.length + " FIELD"));
    const fold = create("button", {
      type: "button",
      className: "section__fold",
      "aria-expanded": "true",
      "aria-label": "Lipat seksi " + section.title,
    }, "LIPAT");
    head.appendChild(fold);
    sec.appendChild(head);
    const body = create("div", { className: "section__body" });
    for (const p of params) {
      const field = create("div", {
        className: "field" + (p.wide ? " field--wide" : ""),
        "data-field": p.key,
        "data-level": p.level,
        "data-section": section.id,
      });
      const row = create("div", { className: "field__row" });
      const label = create("label", {
        className: "field__name",
        for: fieldId(p.key),
        "data-key": p.key,
      }, p.label);
      row.appendChild(label);
      row.appendChild(create("span", {
        className: "field__lvl field__lvl--" + p.level.charAt(0),
        title: p.level,
      }, p.level.charAt(0).toUpperCase()));
      row.appendChild(create("code", { className: "field__key" }, "[" + p.key + "]"));
      if (p.help) {
        const helpBtn = create("button", {
          type: "button",
          className: "field__helpbtn",
          "data-help": p.help,
          "aria-label": "Bantuan " + p.key,
        }, "?");
        row.appendChild(helpBtn);
      }
      field.appendChild(row);
      field.appendChild(controlFor(p));
      field.appendChild(create("span", { className: "field__inactive" }, "tidak aktif pada konfigurasi ini"));
      if (p.help) field.appendChild(create("p", { className: "field__help" }, p.help));
      for (const msg of p.warn_msgs || []) {
        field.appendChild(create("p", { className: "field__warn" }, "PERINGATAN LUNAK: " + msg));
      }
      body.appendChild(field);
    }
    sec.appendChild(body);
    nodes.push(sec);
  }
  host.replaceChildren(...nodes);
}

function collectConfig() {
  const cfg = {};
  const controls = document.querySelectorAll("#form [data-control]");
  for (const el of controls) {
    const key = el.getAttribute("data-control");
    const type = el.getAttribute("data-type");
    if (!key) continue;
    if (el.classList.contains("toggle")) {
      setNested(cfg, key, el.getAttribute("aria-checked") === "true");
      continue;
    }
    const raw = el.value;
    if (raw === "" || raw === null || raw === undefined) continue;
    if (type === "int" || type === "float" || (type === "enum" && el.getAttribute("data-enum-number") === "true")) {
      const num = Number(raw);
      setNested(cfg, key, Number.isNaN(num) ? raw : num);
    } else if (type === "int_list" || type === "float_list") {
      const parts = String(raw).split(",").map((s) => s.trim()).filter((s) => s !== "");
      if (!parts.length) continue;
      setNested(cfg, key, parts.map((s) => Number(s)));
    } else {
      setNested(cfg, key, String(raw));
    }
  }
  return cfg;
}

function renderFieldStates() {
  const inactive = new Set(state.validation.ignored || []);
  const errorKeys = new Set((state.validation.errors || []).map((e) => e.key));
  for (const field of document.querySelectorAll("#form [data-field]")) {
    const key = field.getAttribute("data-field");
    const off = inactive.has(key);
    field.classList.toggle("is-inactive", off);
    const label = field.querySelector("label[data-key]");
    if (label) label.classList.toggle("inactive", off);
    const err = errorKeys.has(key);
    field.classList.toggle("is-error", err);
    const control = field.querySelector("[data-control]");
    if (control) {
      if (err) control.setAttribute("aria-invalid", "true");
      else control.removeAttribute("aria-invalid");
    }
  }
}

function renderPresetOptions() {
  const sel = document.getElementById("preset-select");
  const note = document.getElementById("preset-note");
  if (!sel || !note) return;
  const presets = (state.schema.data && state.schema.data.presets) || [];
  const wanted = [""].concat(presets.map((preset) => preset.id)).join("|");
  if (sel.getAttribute("data-presets") !== wanted) {
    const options = [create("option", { value: "" }, "— customization —")];
    for (const preset of presets) options.push(create("option", { value: preset.id }, preset.label));
    sel.replaceChildren(...options);
    sel.setAttribute("data-presets", wanted);
  }
  const current = presets.find((preset) => preset.id === state.presetId);
  if (!current) state.presetId = "";
  sel.value = state.presetId;
  note.textContent = current ? current.description : "Pilih preset untuk mengisi semua parameter sekaligus (tetap bisa diubah manual).";
}

function applyPreset(id) {
  const schema = state.schema.data;
  if (!schema) return;
  const preset = (schema.presets || []).find((item) => item.id === id);
  state.presetId = preset ? preset.id : "";
  renderPresetOptions();
  if (!preset) return;
  for (const p of schema.params || []) {
    const el = document.getElementById(fieldId(p.key));
    if (!el) continue;
    const value = preset.values[p.key];
    if (p.control === "dropdown") {
      const dd = el.closest(".dd");
      const val = value === null || value === undefined ? "" : String(value);
      el.value = val;
      const span = dd.querySelector(".dd__value");
      if (span) span.textContent = val === "" ? "—" : val;
      for (const o of dd.querySelectorAll(".dd__opt")) {
        o.setAttribute("aria-selected", o.getAttribute("data-value") === val ? "true" : "false");
      }
    } else if (p.control === "toggle") {
      const on = Boolean(value);
      el.setAttribute("aria-checked", on ? "true" : "false");
      el.setAttribute("data-on", on ? "true" : "false");
      const lbl = el.querySelector(".toggle__label");
      if (lbl) lbl.textContent = on ? "ON" : "OFF";
    } else if (Array.isArray(value)) {
      el.value = value.join(", ");
    } else {
      el.value = value === null || value === undefined ? "" : String(value);
    }
  }
  refreshInactive();
  validateNow();
}

function renderLevel() {
  const activeIndex = LEVELS.indexOf(state.level);
  let visible = 0;
  for (const field of document.querySelectorAll("#form [data-field]")) {
    const idx = LEVELS.indexOf(field.getAttribute("data-level"));
    const show = idx <= activeIndex;
    field.hidden = !show;
    if (show) visible += 1;
  }
  for (const sec of document.querySelectorAll("#form .section[data-section]")) {
    const anyVisible = Array.from(sec.querySelectorAll("[data-field]")).some((f) => !f.hidden);
    sec.hidden = !anyVisible;
  }
  document.getElementById("field-count").textContent = visible + " FIELD";
  for (const btn of document.querySelectorAll("#level-seg [data-level]")) {
    btn.setAttribute("aria-pressed", btn.getAttribute("data-level") === state.level ? "true" : "false");
  }
}

// ============ 4. RENDER: PANEL ============
function reasonOf(res) {
  if (!res) return "tidak ada koneksi";
  if (res.status) return "HTTP " + res.status + (res.message ? " — " + res.message : "");
  return res.message || "tidak ada koneksi";
}

function renderStatus() {
  const badge = document.getElementById("status-badge");
  const s = String(state.status.state || "IDLE").toUpperCase();
  const kind = ["IDLE", "RUNNING", "DONE", "FAILED"].includes(s) ? s.toLowerCase() : "idle";
  badge.className = "badge badge--" + kind;
  badge.replaceChildren();
  const mark = create("span", { className: "badge__mark" });
  badge.appendChild(mark);
  badge.appendChild(create("span", {}, s));
  const job = document.getElementById("job-id");
  job.textContent = state.status.job_id ? "JOB " + state.status.job_id : "JOB —";
}

function renderSseAndOffline() {
  const ind = document.getElementById("sse-indicator");
  ind.textContent = "SSE " + state.sse;
  ind.setAttribute("data-sse", state.sse);
  const banner = document.getElementById("offline-banner");
  banner.hidden = !state.offline;
  const running = String(state.status.state).toUpperCase() === "RUNNING";
  const offline = state.offline;
  const btnValidate = document.getElementById("btn-validate");
  const btnRun = document.getElementById("btn-run");
  const btnJournal = document.getElementById("btn-journal");
  btnValidate.disabled = offline || running || state.validation.loading || !state.schema.data;
  btnValidate.textContent = state.validation.loading ? "MEMERIKSA…" : "VALIDASI";
  btnRun.disabled = offline || running || state.validation.loading || state.validation.blocked || !state.schema.data;
  btnJournal.disabled = offline;
  for (const el of document.querySelectorAll("#form .input, #form .dd__btn, #form .toggle")) {
    el.disabled = offline || running;
  }
  const presetSel = document.getElementById("preset-select");
  if (presetSel) presetSel.disabled = offline || running || !state.schema.data;
  const offlineNote = document.querySelectorAll(".panel__title");
  for (const title of offlineNote) {
    const base = title.getAttribute("data-base") || title.textContent.replace(/ \(tidak terbarui\)$/, "");
    title.setAttribute("data-base", base);
    title.textContent = offline ? base + " (tidak terbarui)" : base;
  }
  renderDataPanel();
}

function renderDataPanel() {
  const d = state.dataPaths;
  const status = document.getElementById("data-status");
  if (!status) return;
  let text = d.status;
  if (!text && d.loaded) {
    if (d.deals) text = "DEALS SIAP — BARS " + (d.bars ? "SIAP" : "KOSONG (OPSIONAL)");
    else if (d.mt5Available) text = "DATA DIAMBIL OTOMATIS DARI TERMINAL MT5 — CSV OPSIONAL";
    else text = "BELUM ADA BERKAS DEALS — ISI PATH LALU SIMPAN";
  }
  status.textContent = text || "MEMUAT …";
  status.classList.toggle("is-error", d.kind === "error");
  status.classList.toggle("is-ok", d.kind === "ok");
  const mt5 = document.getElementById("data-mt5");
  if (mt5) {
    if (!d.loaded) {
      mt5.textContent = "TERMINAL MT5: MEMERIKSA …";
    } else if (d.mt5Available) {
      mt5.textContent = "TERMINAL MT5: SIAP — DATA DIAMBIL OTOMATIS";
    } else {
      mt5.textContent = "TERMINAL MT5: TIDAK TERSEDIA — " + (d.mt5Detail || "pakai berkas CSV").toUpperCase();
    }
    mt5.classList.toggle("is-ok", !!d.mt5Available);
    mt5.classList.toggle("is-error", d.loaded && !d.mt5Available);
  }
  const running = String(state.status.state).toUpperCase() === "RUNNING";
  const locked = state.offline || running || d.saving;
  const deals = document.getElementById("data-deals");
  const bars = document.getElementById("data-bars");
  const btn = document.getElementById("btn-data");
  deals.disabled = locked;
  bars.disabled = locked;
  btn.disabled = locked;
  btn.textContent = d.saving ? "MENYIMPAN…" : "SIMPAN PATH";
}

function renderValidation() {
  const empty = document.getElementById("validation-empty");
  const issues = document.getElementById("issues");
  const v = state.validation;
  issues.replaceChildren();
  if (v.loading) {
    empty.hidden = false;
    empty.className = "empty";
    empty.textContent = "MEMUAT …";
    return;
  }
  if (v.error) {
    empty.hidden = false;
    empty.className = "empty empty--error";
    empty.textContent = "GAGAL MEMVALIDASI: " + v.error;
    return;
  }
  if (!v.checked) {
    empty.hidden = false;
    empty.className = "empty";
    empty.textContent = "Belum ada validasi.";
    return;
  }
  empty.hidden = true;
  for (const e of v.errors || []) {
    issues.appendChild(create("li", { className: "err" }, "ERROR " + (e.key || e.code || "validasi") + ": " + (e.msg || "")));
  }
  if (!(v.errors || []).length) {
    issues.appendChild(create("li", { id: "ok", className: "ok" }, "OK: konfigurasi valid"));
  }
  for (const w of v.warnings || []) {
    issues.appendChild(create("li", { className: "warn" }, "PERINGATAN " + (w.key || w.code || "validasi") + ": " + (w.msg || "")));
  }
}

function renderTelemetry() {
  const log = document.getElementById("log");
  const lines = state.telemetry.lines || [];
  if (!lines.length) {
    log.replaceChildren(create("p", { className: "empty" }, "Belum ada telemetry."));
    return;
  }
  const atBottom = log.parentElement.scrollTop + log.parentElement.clientHeight >= log.parentElement.scrollHeight - 24;
  const frag = document.createDocumentFragment();
  for (const line of lines.slice(-500)) {
    frag.appendChild(line);
  }
  log.replaceChildren(frag);
  if (atBottom) log.parentElement.scrollTop = log.parentElement.scrollHeight;
}

function journalNode(line) {
  const div = create("div", { className: "journal__line" });
  try {
    JSON.parse(line);
    div.textContent = line;
  } catch (err) {
    div.appendChild(create("span", { className: "journal__invalid" }, "baris tidak valid"));
    div.appendChild(document.createTextNode(line));
  }
  return div;
}

function renderJournal() {
  const host = document.getElementById("journal");
  const j = state.journal;
  if (j.loading) {
    host.replaceChildren(create("p", { className: "empty" }, "MEMUAT …"));
    return;
  }
  if (j.error) {
    host.replaceChildren(create("p", { className: "empty empty--error" }, "GAGAL MEMUAT JOURNAL: " + j.error));
    return;
  }
  if (!j.lines.length) {
    host.replaceChildren(create("p", { className: "empty" }, "Journal kosong."));
    return;
  }
  host.replaceChildren(...j.lines.map(journalNode));
}

function pick(obj, path) {
  let cur = obj;
  for (const part of path) {
    if (cur === null || cur === undefined || typeof cur !== "object") return undefined;
    cur = cur[part];
  }
  return cur;
}

function show(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function addReportRow(host, label, value) {
  const row = create("div", { className: "report__row" });
  row.appendChild(create("span", { className: "report__label" }, label));
  row.appendChild(create("span", { className: "report__value" }, show(value)));
  host.appendChild(row);
}

function renderReport() {
  const host = document.getElementById("report");
  const r = state.report;
  if (r.loading) {
    host.replaceChildren(create("p", { className: "empty" }, "MEMUAT …"));
    return;
  }
  if (r.error) {
    host.replaceChildren(create("p", { className: "empty empty--error" }, "GAGAL MEMUAT REPORT: " + r.error));
    return;
  }
  if (!r.data) {
    host.replaceChildren(create("p", { className: "empty" }, "Belum ada report. Hasil run muncul di sini sebagai teks (angka, flag, peringatan)."));
    return;
  }
  const payload = r.data;
  const report = payload.report || {};
  const nodes = [];
  const box = create("div", { className: "report" });
  if (payload.summary) {
    box.appendChild(create("div", { className: "report__summary" }, payload.summary));
  }
  addReportRow(box, "k*", pick(report, ["results", "metrics", "at_exposure_k"]));
  addReportRow(box, "lot*", pick(report, ["sizing", "evaluation_lot"]));
  addReportRow(
    box,
    "P(DD>X%)",
    pick(report, ["results", "metrics", "prob_dd_gt_x"]) ?? pick(report, ["results", "exposure_analysis", "headline"])
  );
  addReportRow(box, "validity", pick(report, ["validity", "status"]));
  addReportRow(box, "coverage_test", pick(report, ["validation", "coverage_test", "status"]) ?? pick(report, ["validation", "coverage_test"]));
  addReportRow(box, "report_id", report.report_id);
  addReportRow(box, "created_utc", report.created_utc);
  addReportRow(box, "schema_version", report.schema_version);
  addReportRow(box, "warnings", Array.isArray(report.warnings) ? report.warnings.length : undefined);
  nodes.push(box);
  host.replaceChildren(...nodes);
}

function renderForecast() {
  const host = document.getElementById("forecast");
  const f = state.forecast;
  if (f.loading) {
    host.replaceChildren(create("p", { className: "empty" }, "MEMUAT …"));
    return;
  }
  if (f.error) {
    host.replaceChildren(create("p", { className: "empty empty--error" }, "GAGAL MEMUAT FORECAST: " + f.error));
    return;
  }
  const fc = f.data || {};
  const skill = fc.directional_skill || {};
  const status = fc.status || skill.status || "NOT_AVAILABLE";
  if (status === "NOT_AVAILABLE" && !f.data) {
    host.replaceChildren(create("p", { className: "empty" }, "Forecast belum tersedia untuk job ini."));
    return;
  }
  const badgeClass = status === "OK" ? " report__badge--ok" : status === "DEGRADED" ? " report__badge--warn" : "";
  const box = create("div", { className: "report" });
  const row = create("div", { className: "report__row" });
  row.appendChild(create("span", { className: "report__label" }, "status forecast"));
  row.appendChild(create("span", { className: "report__badge" + badgeClass }, show(status)));
  box.appendChild(row);
  addReportRow(box, "label drift", fc.drift_source);
  addReportRow(box, "skill arah", skill.status ?? fc.skill_status);
  addReportRow(box, "alasan skill", Array.isArray(skill.reasons) ? skill.reasons.join(", ") : skill.reasons);
  const sig = fc.signal || {};
  addReportRow(box, "p_up", sig.p_up ?? skill.p_up ?? fc.p_up);
  addReportRow(box, "p_ref", sig.p_ref ?? skill.p_ref ?? fc.p_ref);
  const setups = fc.setups || {};
  const sides = Object.keys(setups);
  for (const side of sides) {
    const s = setups[side] || {};
    addReportRow(box, "setup " + side + " ev_net_r_stress", s.ev_net_r_stress);
    addReportRow(box, "setup " + side + " ev_net_r", s.ev_net_r);
    addReportRow(box, "setup " + side + " p_tp / p_sl", show(s.p_tp) + " / " + show(s.p_sl));
  }
  if (!sides.length) addReportRow(box, "EV/setup", "BELUM ADA (forecast nonaktif atau data belum cukup)");
  addReportRow(box, "alasan WAIT", pick(fc, ["gate", "wait_reason"]) ?? fc.wait_reason);
  addReportRow(box, "peringatan label", Array.isArray(fc.labels) ? fc.labels.join(", ") : fc.labels);
  const horizons = Array.isArray(pick(fc, ["fan", "horizons"])) ? fc.fan.horizons : [];
  for (const h of horizons) {
    const parts = [
      "h=" + show(h.horizon_bars) + " bar",
      "p_up " + show(h.p_up_last),
      "p_ref " + show(h.p_ref_last),
      "skill " + show(h.status),
    ];
    if (Array.isArray(h.reasons) && h.reasons.length) parts.push(h.reasons.join(", "));
    box.appendChild(create("p", { className: "report__summary" }, parts.join(" | ")));
  }
  if (fc.note) box.appendChild(create("p", { className: "report__summary" }, fc.note));
  if (!f.data) {
    box.appendChild(create("p", { className: "empty" }, "Forecast belum tersedia untuk job ini."));
  }
  host.replaceChildren(box);
}

function renderAll() {
  renderForm();
  renderPresetOptions();
  renderLevel();
  renderFieldStates();
  renderStatus();
  renderSseAndOffline();
  renderValidation();
  renderTelemetry();
  renderJournal();
  renderReport();
  renderForecast();
  renderDataPanel();
}

// ============ 5. KOMPONEN UI ============
function closeDropdowns(except) {
  for (const dd of document.querySelectorAll(".dd")) {
    if (dd === except) continue;
    const list = dd.querySelector(".dd__list");
    const btn = dd.querySelector(".dd__btn");
    if (list && !list.hidden) {
      list.hidden = true;
      btn.setAttribute("aria-expanded", "false");
    }
  }
}

function openDropdown(dd) {
  closeDropdowns(dd);
  const list = dd.querySelector(".dd__list");
  const btn = dd.querySelector(".dd__btn");
  list.hidden = false;
  btn.setAttribute("aria-expanded", "true");
  const selected = list.querySelector('[aria-selected="true"]') || list.querySelector(".dd__opt");
  if (selected) {
    for (const o of list.querySelectorAll(".dd__opt")) o.classList.remove("is-active");
    selected.classList.add("is-active");
    btn.setAttribute("aria-activedescendant", selected.id);
  }
}

function chooseDropdownOption(dd, option) {
  if (!dd || !option) return;
  const key = dd.getAttribute("data-dd");
  const val = option.getAttribute("data-value");
  const hidden = dd.querySelector('input[type="hidden"][data-control="' + key + '"]');
  hidden.value = val;
  dd.querySelector(".dd__value").textContent = val;
  for (const o of dd.querySelectorAll(".dd__opt")) {
    o.setAttribute("aria-selected", o === option ? "true" : "false");
  }
  const list = dd.querySelector(".dd__list");
  const btn = dd.querySelector(".dd__btn");
  list.hidden = true;
  btn.setAttribute("aria-expanded", "false");
  btn.focus();
  refreshInactive();
}

function moveDropdownActive(dd, delta) {
  const opts = Array.from(dd.querySelectorAll(".dd__opt"));
  if (!opts.length) return;
  let idx = opts.findIndex((o) => o.classList.contains("is-active"));
  if (idx < 0) idx = opts.findIndex((o) => o.getAttribute("aria-selected") === "true");
  idx = (idx + delta + opts.length) % opts.length;
  for (const o of opts) o.classList.remove("is-active");
  opts[idx].classList.add("is-active");
  dd.querySelector(".dd__btn").setAttribute("aria-activedescendant", opts[idx].id);
  opts[idx].scrollIntoView({ block: "nearest" });
}

function toggleSwitch(btn) {
  const on = btn.getAttribute("aria-checked") !== "true";
  btn.setAttribute("aria-checked", on ? "true" : "false");
  btn.setAttribute("data-on", on ? "true" : "false");
  const lbl = btn.querySelector(".toggle__label");
  if (lbl) lbl.textContent = on ? "ON" : "OFF";
  refreshInactive();
}

function toggleSection(foldBtn) {
  const section = foldBtn.closest(".section");
  const body = section.querySelector(".section__body");
  const expanded = foldBtn.getAttribute("aria-expanded") === "true";
  body.hidden = expanded;
  foldBtn.setAttribute("aria-expanded", expanded ? "false" : "true");
  foldBtn.textContent = expanded ? "BUKA" : "LIPAT";
}

function showTooltip(target) {
  const tip = document.getElementById("tooltip");
  const text = target.getAttribute("data-help");
  if (!text) return;
  tip.textContent = text;
  tip.hidden = false;
  const rect = target.getBoundingClientRect();
  const top = Math.min(window.innerHeight - 80, rect.bottom + 6);
  const left = Math.min(window.innerWidth - 330, Math.max(8, rect.left - 180));
  tip.style.top = Math.max(8, top) + "px";
  tip.style.left = Math.max(8, left) + "px";
}

function hideTooltip() {
  document.getElementById("tooltip").hidden = true;
}

async function copyPanel(btn) {
  const target = document.getElementById(btn.getAttribute("data-copy"));
  const text = target ? target.textContent : "";
  const original = btn.getAttribute("data-label") || btn.textContent;
  btn.setAttribute("data-label", original);
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "TERSALIN";
  } catch (err) {
    btn.textContent = "GAGAL SALIN";
  }
  setTimeout(() => {
    btn.textContent = original;
  }, 1200);
}

// ============ 6. BOOT ============
let es = null;
let expectedClose = false;
let reconnectTimer = null;
let reconnectDelay = 1000;
let inactiveTimer = null;
let booted = false;

async function loadSchema() {
  set({ schema: { loading: true, data: state.schema.data, error: null } });
  const res = await request(API.schema);
  if (!res.ok) {
    set({ schema: { loading: false, data: state.schema.data, error: reasonOf(res) } });
    if (res.kind === "network") set({ offline: true });
    return;
  }
  const ignored = (res.data.params || []).filter((p) => p.active === false).map((p) => p.key);
  state.validation.ignored = ignored;
  set({ schema: { loading: false, data: res.data, error: null } });
}

async function loadStatus() {
  const res = await request(API.status);
  if (!res.ok) {
    if (res.kind === "network") set({ offline: true });
    return;
  }
  set({
    offline: false,
    status: {
      state: res.data.state || "IDLE",
      job_id: res.data.job_id || null,
      config_hash: res.data.config_hash || null,
      error: res.data.error || null,
      has_report: Boolean(res.data.has_report),
    },
  });
}

async function loadJournal() {
  state.journal.loading = true;
  state.journal.error = null;
  renderJournal();
  const res = await request(API.journal);
  if (!res.ok) {
    state.journal.loading = false;
    state.journal.error = reasonOf(res);
    renderJournal();
    if (res.kind === "network") set({ offline: true });
    return;
  }
  const lines = (res.text || "").split("\n").map((s) => s.trim()).filter((s) => s !== "");
  state.journal = { loading: false, lines, error: null };
  renderJournal();
}

async function loadReport(jobId) {
  state.report = { loading: true, data: state.report.data, error: null };
  state.forecast = { loading: true, data: state.forecast.data, error: null };
  renderReport();
  renderForecast();
  const query = jobId ? "?job_id=" + encodeURIComponent(jobId) : "";
  const res = await request(API.report + query);
  if (!res.ok) {
    state.report = { loading: false, data: null, error: reasonOf(res) };
    state.forecast = { loading: false, data: null, error: reasonOf(res) };
    if (res.kind === "network") set({ offline: true });
    renderReport();
    renderForecast();
    return;
  }
  state.report = { loading: false, data: res.data, error: null };
  state.forecast = { loading: false, data: res.data.forecast || null, error: null };
  renderReport();
  renderForecast();
}

async function validateNow() {
  if (state.validation.loading) return null;
  state.validation.loading = true;
  state.validation.checked = false;
  state.validation.error = null;
  renderValidation();
  renderSseAndOffline();
  const res = await request(API.validate, { method: "POST", body: collectConfig() });
  state.validation.loading = false;
  if (!res.ok) {
    if (res.kind === "network") set({ offline: true });
    state.validation.error = reasonOf(res);
    state.validation.errors = [];
    state.validation.warnings = [];
    state.validation.blocked = true;
    state.validation.checked = false;
    renderValidation();
    renderSseAndOffline();
    return res;
  }
  const data = res.data;
  state.validation.checked = true;
  state.validation.errors = data.errors || [];
  state.validation.warnings = data.warnings || [];
  state.validation.ignored = data.ignored_inactive || state.validation.ignored;
  state.validation.blocked = (state.validation.errors || []).length > 0;
  renderValidation();
  renderFieldStates();
  renderSseAndOffline();
  return res;
}

async function runJob() {
  if (state.validation.loading || state.offline) return;
  const check = await validateNow();
  if (!check || !check.ok) return;
  if ((state.validation.errors || []).length) return;
  state.validation.loading = true;
  renderSseAndOffline();
  state.telemetry = { lines: [] };
  renderTelemetry();
  const res = await request(API.jobs, { method: "POST", body: collectConfig() });
  state.validation.loading = false;
  if (!res.ok) {
    if (res.kind === "network") set({ offline: true });
    const data = res.data || {};
    if (Array.isArray(data.errors)) {
      state.validation.errors = data.errors;
      state.validation.checked = true;
    } else {
      state.validation.errors = [{ key: "job", code: data.error || "job_failed", msg: reasonOf(res) }];
    }
    state.validation.blocked = true;
    renderValidation();
    renderSseAndOffline();
    return;
  }
  state.status = { state: "RUNNING", job_id: res.data.job_id, config_hash: res.data.config_hash, error: null };
  renderStatus();
  renderSseAndOffline();
}

async function refreshInactive() {
  if (inactiveTimer) clearTimeout(inactiveTimer);
  inactiveTimer = setTimeout(async () => {
    inactiveTimer = null;
    if (state.offline || !state.schema.data) return;
    const res = await request(API.inactive, { method: "POST", body: collectConfig() });
    if (!res.ok) {
      if (res.kind === "network") set({ offline: true });
      return;
    }
    state.validation.ignored = res.data.ignored_inactive || [];
    renderFieldStates();
  }, 100);
}

function appendTelemetryLine(text, kind) {
  const line = create("div", { className: "log__line" + (kind ? " log__line--" + kind : "") }, text);
  state.telemetry.lines.push(line);
  if (state.telemetry.lines.length > 500) state.telemetry.lines.shift();
  renderTelemetry();
}

function handleEvent(ev) {
  const stage = String(ev.stage || "").toUpperCase();
  const pct = ev.pct === null || ev.pct === undefined ? "" : " " + ev.pct + "%";
  const msg = ev.msg ? " " + ev.msg : "";
  let kind = "running";
  if (stage === "DONE") kind = "done";
  if (stage === "FAILED") kind = "failed";
  appendTelemetryLine("[" + stage + pct + "]" + msg, kind);
  if (stage === "DONE" || stage === "FAILED") {
    state.status.state = stage;
    state.status.job_id = ev.job_id || state.status.job_id;
    state.status.error = stage === "FAILED" ? ev.msg || "job gagal" : null;
    renderStatus();
    renderSseAndOffline();
    expectedClose = true;
    if (es) {
      es.close();
      es = null;
    }
    loadStatus().then(() => {
      loadJournal();
      if (stage === "DONE" && state.status.has_report) {
        loadReport(ev.job_id || state.status.job_id);
      } else if (stage === "DONE") {
        state.report = { loading: false, data: null, error: null };
        state.forecast = { loading: false, data: null, error: null };
        renderReport();
        renderForecast();
      }
    });
    scheduleReconnect(400);
  }
}

function scheduleReconnect(delay) {
  if (reconnectTimer) return;
  reconnectTimer = setTimeout(() => {
    reconnectTimer = null;
    connectSSE();
  }, delay);
}

function connectSSE() {
  if (es) return;
  expectedClose = false;
  es = openEvents({
    onOpen: () => {
      const wasBroken = state.sse !== "TERHUBUNG" || state.offline;
      reconnectDelay = 1000;
      set({ sse: "TERHUBUNG", offline: false });
      if (wasBroken) loadStatus();
    },
    onEvent: (ev) => handleEvent(ev),
    onError: () => {
      if (expectedClose) return;
      if (es) {
        es.close();
        es = null;
      }
      set({ sse: "TERPUTUS" });
      const lines = state.telemetry.lines;
      const last = lines.length ? lines[lines.length - 1].textContent : "";
      if (!last.startsWith("[SSE TERPUTUS]")) {
        appendTelemetryLine("[SSE TERPUTUS] mencoba menyambung ulang …", "failed");
      }
      const delay = reconnectDelay;
      reconnectDelay = Math.min(30000, reconnectDelay * 2);
      scheduleReconnect(delay);
    },
  });
}

async function loadDataPaths() {
  const res = await request(API.data);
  if (!res.ok) {
    state.dataPaths = {
      deals: state.dataPaths.deals,
      bars: state.dataPaths.bars,
      mt5Available: state.dataPaths.mt5Available,
      mt5Detail: state.dataPaths.mt5Detail,
      status: "GAGAL MEMUAT PATH: " + reasonOf(res),
      kind: "error",
      saving: false,
      loaded: true,
    };
    if (res.kind === "network") set({ offline: true });
    renderDataPanel();
    return;
  }
  state.dataPaths = {
    deals: res.data.deals || "",
    bars: res.data.bars || "",
    mt5Available: !!res.data.mt5_available,
    mt5Detail: res.data.mt5_detail || "",
    status: "",
    kind: "",
    saving: false,
    loaded: true,
  };
  document.getElementById("data-deals").value = state.dataPaths.deals;
  document.getElementById("data-bars").value = state.dataPaths.bars;
  renderDataPanel();
}

async function saveDataPaths() {
  if (state.dataPaths.saving || state.offline) return;
  state.dataPaths.saving = true;
  state.dataPaths.status = "MENYIMPAN PATH…";
  state.dataPaths.kind = "";
  renderDataPanel();
  const res = await request(API.data, {
    method: "POST",
    body: {
      deals: document.getElementById("data-deals").value,
      bars: document.getElementById("data-bars").value,
    },
  });
  state.dataPaths.saving = false;
  if (!res.ok) {
    const data = res.data || {};
    let message = reasonOf(res);
    if (data.error === "file_tidak_ditemukan") {
      message = "BERKAS " + String(data.key || "").toUpperCase() + " TIDAK DITEMUKAN: " + (data.path || "");
    } else if (data.error === "path_harus_string") {
      message = "PATH HARUS BERUPA TEKS";
    } else if (data.error) {
      message = String(data.error);
    }
    state.dataPaths.status = "GAGAL: " + message;
    state.dataPaths.kind = "error";
    if (res.kind === "network") set({ offline: true });
    renderDataPanel();
    return;
  }
  state.dataPaths.deals = res.data.deals || "";
  state.dataPaths.bars = res.data.bars || "";
  state.dataPaths.mt5Available = !!res.data.mt5_available;
  state.dataPaths.mt5Detail = res.data.mt5_detail || "";
  state.dataPaths.status =
    "TERSIMPAN — " +
    (res.data.deals_exists ? "DEALS SIAP" : "DEALS BELUM ADA") +
    ", " +
    (res.data.bars_exists ? "BARS SIAP" : "BARS KOSONG");
  state.dataPaths.kind = "ok";
  document.getElementById("data-deals").value = state.dataPaths.deals;
  document.getElementById("data-bars").value = state.dataPaths.bars;
  renderDataPanel();
}

async function retryAll() {
  set({ offline: false, sse: "MENYAMBUNG" });
  await Promise.all([loadSchema(), loadStatus(), loadJournal(), loadDataPaths()]);
  connectSSE();
}

function installListeners() {
  document.getElementById("btn-validate").addEventListener("click", () => validateNow());
  document.getElementById("btn-run").addEventListener("click", () => runJob());
  document.getElementById("btn-journal").addEventListener("click", () => loadJournal());
  document.getElementById("btn-retry").addEventListener("click", () => retryAll());
  document.getElementById("btn-data").addEventListener("click", () => saveDataPaths());
  for (const id of ["data-deals", "data-bars"]) {
    document.getElementById(id).addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        saveDataPaths();
      }
    });
  }
  document.getElementById("preset-select").addEventListener("change", (e) => applyPreset(e.target.value));
  document.getElementById("level-seg").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-level]");
    if (!btn) return;
    set({ level: btn.getAttribute("data-level") });
  });
  document.getElementById("form").addEventListener("submit", (e) => e.preventDefault());
  document.getElementById("form").addEventListener("input", (e) => {
    if (e.target.matches("[data-control]")) refreshInactive();
  });
  document.getElementById("form").addEventListener("click", (e) => {
    const help = e.target.closest(".field__helpbtn");
    if (help) {
      showTooltip(help);
      return;
    }
    const fold = e.target.closest(".section__fold");
    if (fold) {
      toggleSection(fold);
      return;
    }
    const toggle = e.target.closest(".toggle");
    if (toggle) {
      toggleSwitch(toggle);
      return;
    }
    const ddBtn = e.target.closest(".dd__btn");
    if (ddBtn) {
      const dd = ddBtn.closest(".dd");
      const list = dd.querySelector(".dd__list");
      if (list.hidden) openDropdown(dd);
      else closeDropdowns(null);
      return;
    }
    const opt = e.target.closest(".dd__opt");
    if (opt) {
      chooseDropdownOption(opt.closest(".dd"), opt);
    }
  });
  document.getElementById("form").addEventListener("keydown", (e) => {
    const dd = e.target.closest(".dd");
    if (!dd) return;
    const list = dd.querySelector(".dd__list");
    const btn = dd.querySelector(".dd__btn");
    const onBtn = e.target === btn;
    if (onBtn) {
      if (!list.hidden) {
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
          e.preventDefault();
          moveDropdownActive(dd, e.key === "ArrowDown" ? 1 : -1);
        } else if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          chooseDropdownOption(dd, dd.querySelector(".dd__opt.is-active"));
        } else if (e.key === "Escape" || e.key === "Tab") {
          closeDropdowns(null);
        }
        return;
      }
      if (e.key === "ArrowDown" || e.key === "ArrowUp" || e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openDropdown(dd);
      }
      return;
    }
    if (!list.hidden) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        moveDropdownActive(dd, 1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        moveDropdownActive(dd, -1);
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        chooseDropdownOption(dd, dd.querySelector(".dd__opt.is-active"));
      } else if (e.key === "Escape" || e.key === "Tab") {
        closeDropdowns(null);
        btn.focus();
      }
    }
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".dd")) closeDropdowns(null);
    if (!e.target.closest(".field__helpbtn")) hideTooltip();
    const copyBtn = e.target.closest("[data-copy]");
    if (copyBtn) copyPanel(copyBtn);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeDropdowns(null);
      hideTooltip();
    }
  });
  document.getElementById("form").addEventListener("focusin", (e) => {
    const help = e.target.closest(".field__helpbtn");
    if (help) showTooltip(help);
  });
  document.getElementById("form").addEventListener("focusout", (e) => {
    if (e.target.closest(".field__helpbtn")) hideTooltip();
  });
  document.getElementById("form").addEventListener("mouseover", (e) => {
    const help = e.target.closest(".field__helpbtn");
    if (help) showTooltip(help);
  });
  document.getElementById("form").addEventListener("mouseout", (e) => {
    if (e.target.closest(".field__helpbtn")) hideTooltip();
  });
}

async function boot() {
  if (booted) return;
  booted = true;
  const host = document.getElementById("host-addr");
  host.textContent = location.host;
  subscribe(renderStatus);
  subscribe(renderLevel);
  subscribe(renderSseAndOffline);
  installListeners();
  renderAll();
  await Promise.all([loadSchema(), loadStatus(), loadJournal(), loadDataPaths()]);
  renderAll();
  if (state.status.has_report) {
    await loadReport(state.status.job_id);
  } else {
    state.report = { loading: false, data: null, error: null };
    state.forecast = { loading: false, data: null, error: null };
    renderReport();
    renderForecast();
  }
  connectSSE();
}

boot();
