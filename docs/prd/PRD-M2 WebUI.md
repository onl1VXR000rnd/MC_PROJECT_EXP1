# Monte Carlo Lab — PRD-M2: WebUI Control Panel (M2)

| Item | Isi |
|---|---|
| **ID / versi** | PRD-M2 v1.0.0 (disusun 2026-12-18) |
| **Milestone** | M2 dari M1..M6 (PRD-00 §9) |
| **Dasar desain** | `MonteCarlo_Architecture_Blueprints (FINAL).md` §16 (terutama 16.7, 16.8), PRD-00 §4 (D-37, D-57), `PRD-M2-M6 Outlines.md` (M2), dan `docs/ui/INSTRUCTION-WebUI_Control_Panel_UI-UX.md` v3.0.0 (kontrak UI/UX) |
| **Prasyarat** | M1 selesai: `schemas/param_schema.json` (`mc-params/0.4.0`, 71 parameter), `config/validator.py`, `pipeline.py`, `report/writer.py`, `report/journal.py`, CLI `mclab` |
| **Wajib dibaca lebih dulu** | `AGENTS.md`, `PRD-00 Master`, `docs/ui/INSTRUCTION-WebUI_Control_Panel_UI-UX.md` |

> **Kedudukan dokumen.** Untuk kontrak UI (endpoint, skema, kode error, nama state, token visual, daftar periksa A/B), dokumen instruksi UI/UX yang disalin ke `docs/ui/` adalah rujukan langsung. PRD ini memetakan kontrak itu ke requirement bernomor, keputusan repo, dan slice. Bila keduanya bertentangan, PRD ini menang untuk lokasi berkas, proses, dan struktur repo; dokumen UI/UX menang untuk kontrak UI.

---

## 1. Tujuan dan Definition of Done

### 1.1 Tujuan
Menyediakan panel kontrol WebUI lokal (`mclab webui`) yang **sepenuhnya digerakkan skema tunggal** `schemas/param_schema.json`: form 71 field, validasi server, satu job pada satu waktu, telemetry SSE, journal JSONL, ringkasan report, dan slot forecast. Server hanya bind `127.0.0.1`, tanpa library front-end, tanpa chart, tanpa logika simulasi atau aturan validasi di JavaScript.

### 1.2 Definition of Done M2
- `scripts/check` hijau (`ruff check`, `ruff format --check`, `pytest -q`).
- Golden `tests/golden/test_webui.py` terbuka di `tests/golden/conftest.py` dan lolos setelah porting tercatat (GX-03).
- Seluruh butir kelompok A (visual/struktur) dan kelompok B (integrasi/perilaku) di dokumen UI/UX §9 lulus atau tercatat alasannya.
- Tidak ada fungsi trading, tidak ada chart/library front-end, tidak ada perubahan `docs/blueprint/*`, ambang beku, atau versi skema.
- Berkas WebUI tepat lima berkas: `src/mclab/webui/__init__.py`, `src/mclab/webui/server.py`, `src/mclab/webui/static/index.html`, `src/mclab/webui/static/style.css`, `src/mclab/webui/static/app.js`.

### 1.3 Di luar lingkup M2
Autentikasi pengguna, bind non-lokal, deploy/HTTPS, chart atau library front-end (D-37), konektor MT5 (M3), perhitungan Mode F (M6), perubahan skema parameter, perubahan ambang/versi skema, dan penyimpanan data rahasia.

---

## 2. Arsitektur Berkas dan Keputusan Repo

| Path | Isi |
|---|---|
| `src/mclab/webui/__init__.py` | Ekspor `make_server`, `build_schema_view`, `run_webui` |
| `src/mclab/webui/server.py` | Server `http.server` stdlib, rute API, state job, SSE, journal, CSP, daftar putih aset, job pipeline Mode L |
| `src/mclab/webui/static/index.html` | Kerangka panel (id wajib, satu `<svg>` sprite ikon inline) |
| `src/mclab/webui/static/style.css` | Token tema gelap (satu `:root`), tata letak, keadaan |
| `src/mclab/webui/static/app.js` | API CONTRACT, STATE, RENDER FORM, validasi, job, SSE, konsol |
| `src/mclab/cli.py` | Subperintah `mclab webui` |
| `tests/webui/` | Tes unit/integrasi/statis WebUI |
| `tests/golden/test_webui.py` | Golden kit yang diporting (GX-03) |

**Keputusan lokasi (CR-2026-12-18-02).** Dokumen UI/UX menulis `webui/`; repo dan AGENTS.md §6 menetapkan paket di `src/mclab/webui/` dengan aset `static/` di dalamnya. Lima berkas tetap lima berkas.

---

## 3. Kontrak API (FINAL 16.7 + CR-2026-12-18-03)

Keamanan (FINAL 16.8): server bind **hanya** `127.0.0.1`, mencoba port `8008..8018`; header `Host` wajib `127.0.0.1` atau `localhost` (selain itu 403); semua `POST` wajib `X-MC-Lab: 1` (selain itu 403); semua respons membawa `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, dan CSP `default-src 'self'`; aset hanya dari daftar putih eksplisit (`/`, `/static/style.css`, `/static/app.js`, `/static/index.html`), path lain 404.

| Endpoint | Metode | Masukan | Keluaran |
|---|---|---|---|
| `/` | GET | — | `index.html` + CSP |
| `/static/style.css`, `/static/app.js` | GET | — | Aset dengan MIME benar |
| `/api/schema` | GET | — | View model skema (71 field + seksi + kontrol + `active` awal) |
| `/api/status` | GET | — | `{state, job_id, config_hash, error, has_report}`; state ∈ `IDLE, RUNNING, DONE, FAILED` |
| `/api/validate` | POST | config JSON | 200 `{ok, errors, warnings, effective, changed_from_default, ignored_inactive}` |
| `/api/inactive` | POST | config JSON | 200 `{ignored_inactive: [key...]}` — server mengevaluasi `requires` |
| `/api/jobs` | POST | config JSON | 202 `{job_id, config_hash}`; 422 `{error: "invalid_config", ...}`; 409 `{error: "job_already_running", job_id}`; 400 JSON rusak |
| `/api/events` | GET | — | SSE `data: {stage, pct, msg}`; stream ditutup setelah event `DONE`/`FAILED` |
| `/api/journal` | GET | — | Isi journal JSONL (satu baris per job) |
| `/api/report` | GET | `?job_id=<id>` | 200 `{job_id, summary, report, forecast}`; 404 bila belum ada |

**CR-2026-12-18-03 (endpoint tambahan M2).** FINAL 16.7 belum memuat `/api/inactive` dan `/api/report`; outline M2 meminta pembaca report dan FINAL 16.7 menyebut deteksi field tidak aktif "belum dibangun di skeleton". Keduanya ditambahkan sebagai endpoint baca/validasi tanpa logika simulasi, memakai validator dan `report_text_summary` yang sudah ada.

**CR-2026-12-18-04 (view model skema).** `schemas/param_schema.json` tidak diubah (hash ikut provenance report). Server membentuk view model turunan di `/api/schema`: setiap field membawa `key, level, type, label, default, required, min, max, exclusive_min, nullable, pattern, pattern_msg, choices, requires, control, section, section_order, wide, warn, warn_msgs, help, active`. Pemetaan 71 field ke 11 seksi dan pemetaan tipe ke kontrol (`enum→dropdown`, `bool→toggle`, `int/float→number`, `int_list/float_list→list`, `str→text`) berada di server.

**Bentuk error validasi.** Validator mengembalikan `{key, code, msg}`; server meneruskannya apa adanya. UI menampilkan `code` sebagai label dan `msg` sebagai teks; untuk aturan lintas-field `key` dan `code` sama dengan id aturan. Tidak ada rename field.

**CR-2026-12-18-06 (`has_report` dan kegagalan job).** `/api/status` membawa boolean `has_report` agar UI hanya memanggil `/api/report` bila report untuk job aktif ada (menghindari 404 di konsol browser). Kegagalan di mana pun dalam thread job — `job_fn`, `report_text_summary`, `write_report`, maupun penulisan journal — berakhir `FAILED`, dicatat `FAILED` di journal bila memungkinkan, dan tidak pernah meninggalkan state `RUNNING`.

---

## 4. Persyaratan Fungsional

### Kelompok A: Server dan API

- **FR-M2-01 (K) — Bind & keamanan.** `make_server(schema, validate_fn, hash_fn, job_fn, journal_path, ports=...)` mengembalikan `(server, port)`, bind `127.0.0.1`, mencoba port berurutan, menolak `Host` asing (403) dan `POST` tanpa `X-MC-Lab: 1` (403), memasang header CSP/nosniff/referrer, dan hanya menyajikan aset daftar putih.
- **FR-M2-02 (K) — View model skema.** `/api/schema` mengembalikan seluruh parameter skema dengan `section`, `control`, `wide`, `warn_msgs`, dan `active` awal dihitung validator dari nilai default server-side. Tidak ada daftar field hard-coded di JS.
- **FR-M2-03 (S) — Validasi & field tidak aktif.** `POST /api/validate` meneruskan hasil validator; `POST /api/inactive` mengembalikan `ignored_inactive` server-side untuk penandaan field tanpa klik Validasi. Klien dilarang mengevaluasi `requires` sendiri.
- **FR-M2-04 (K) — Siklus job.** Satu job aktif: `POST /api/jobs` memvalidasi lebih dulu (422 bila tidak valid), 409 bila sudah `RUNNING`, 202 `{job_id, config_hash}` bila diterima; status `IDLE → RUNNING → DONE|FAILED`; job baru boleh setelah `DONE`/`FAILED`. Kegagalan apa pun di thread job berakhir `FAILED` dan tidak pernah tertinggal `RUNNING` (CR-2026-12-18-06).
- **FR-M2-05 (K) — SSE & journal.** `/api/events` mengirim `data: {stage, pct, msg}` dan menutup stream setelah `DONE`/`FAILED`; kegagalan job dicatat sebagai `FAILED` di journal JSONL beserta `config_hash`, `symbol`, `job_id`, `started_utc`, `ended_utc`.
- **FR-M2-06 (S) — Report & forecast.** `GET /api/report?job_id=` mengembalikan `{job_id, summary, report, forecast}` dari hasil job; report asli ditulis ke `runs/` bila server diberi `runs_dir`. Slot forecast menampilkan `NOT_AVAILABLE` selama belum ada forecast sah (M6).
- **FR-M2-07 (K) — CLI `mclab webui`.** Menjalankan server dengan skema repo, `--port`, `--deals`, `--bars`, `--runs`; job nyata memanggil pipeline Mode L dan menulis report ke `runs/`. Bila `--deals`/`--bars` belum diberikan, job gagal keras dan tercatat `FAILED`.

### Kelompok B: Frontend (tiga berkas statis)

- **FR-M2-08 (S) — Form dari skema.** `index.html` + `app.js` membangun form dari `/api/schema` saja: 71 field, 11 seksi, tiga level (basic 19 / advanced 44 / expert 71), kontrol `dropdown` kustom (bukan `<select>` field) dengan dukungan keyboard, toggle untuk `bool`, input angka/teks, daftar koma untuk list. Nilai dikumpulkan per `data-control`; field kosong tidak dikirim.
- **FR-M2-09 (S) — Keadaan penuh.** Loading skeleton form, keadaan kosong (panel konsol/report), error dengan tombol ulang, validasi inline yang mempertahankan input, tanda `.inactive` dari server, tombol Validasi/Jalankan disabled saat `RUNNING`/offline/ada error validasi, indikator `SSE TERPUTUS` + baris telemetry `[SSE TERPUTUS] mencoba menyambung ulang…`.
- **FR-M2-10 (S) — Konsol.** Panel telemetry (maks 500 baris, auto-scroll), journal, report (ringkasan teks + metadata), forecast (`NOT_AVAILABLE`), dan validasi (baris OK/PERINGATAN/ERROR dari server).
- **FR-M2-11 (S) — Disiplin visual & aksesibilitas.** Tema gelap dengan token CSS di satu `:root` (storage `mc-lab-theme`), kontras teks ≥ 4,5:1, tanpa hex di luar `:root`, tanpa `style`/`on*` inline, tanpa gradasi/shadow/blur, tanpa emoji, tanpa `border-radius`, satu `@media (prefers-reduced-motion: reduce)`, tanpa `innerHTML` untuk data, tanpa `console.log`, target sentuh ≥ 44 px, `aria-label` pada kontrol ikon, `aria-live` pada panel validasi/telemetry.
- **FR-M2-12 (K) — Invarian skema tunggal.** Jumlah dan key field yang dirender berasal dari `/api/schema`; tes memastikan 71 key skema muncul di view model dan JS tidak memuat daftar key parameter.

---

## 5. Rencana Slice

| Slice | Isi | FR |
|---|---|---|
| M2-S0 | PRD-M2, salin dokumen UI/UX ke `docs/ui/`, buka `docs/progress-M2.md`, catat CR | — |
| M2-S1 | `webui/server.py` kerangka: rute, keamanan, daftar putih aset, schema view model, `/api/status`, `/api/journal`, CLI `mclab webui`; tes | FR-M2-01, 02, 07 |
| M2-S2 | `index.html`, `style.css`, `app.js`: token, kerangka panel, form 71 field + level + seksi + dropdown kustom | FR-M2-08, 11 |
| M2-S3 | `/api/validate`, `/api/inactive`, render error/peringatan, state inactive, tombol disabled, tes statis larangan visual | FR-M2-03, 09, 11, 12 |
| M2-S4 | Job lifecycle 202/422/409, thread pipeline, SSE, journal FAILED, `/api/report`, panel konsol | FR-M2-04, 05, 06, 10 |
| M2-S5 | Porting golden `test_webui.py` (GX-03), buka di `conftest.py`, cek browser 360/768/1280, penutupan progress-M2 | FR-M2-12 |

---

## 6. Rencana Tes

| Lapisan | Lokasi | Isi |
|---|---|---|
| Unit server | `tests/webui/test_server.py` | bind 127.0.0.1, port fallback, Host salah 403, tanpa `X-MC-Lab` 403, CSP/nosniff, MIME aset, path traversal 404, schema view 71 field/11 seksi, `/api/validate` pattern, `/api/inactive`, 422/409/202, SSE sampai DONE, journal DONE/FAILED, `/api/report` |
| Statis UI | `tests/webui/test_static_ui.py` | id wajib, lima berkas, tidak ada hex di luar `:root`, `style=`/`on*=` inline, gradasi/shadow/blur, emoji, `border-radius`, `@media` tunggal, `console.log`, `innerHTML`, daftar key hard-coded di JS; kontras token dihitung dari CSS |
| End-to-end | `tests/golden/test_webui.py` | Golden kit diporting (GX-03) termasuk Playwright headless |

**GX-03 (CR-2026-12-18-05).** Golden `test_webui.py` kit ditulis untuk skema 47 field (`mc-params/0.3.0`) dan DOM skeleton lama (`<select>` native, label pembungkus). Porting M2: sumber skema memakai `schemas/param_schema.json` (71 field, `mc-params/0.4.0`) sehingga `47 → 71`; selector DOM mengikuti UI baru (`#level` → tombol segmen `[data-level]`, `select[data-key]` → dropdown kustom, `[data-key]` pada input → `[data-control]`). Semua assert perilaku dipertahankan: 403 tanpa header/Host salah, `pattern`, 422, 409, state RUNNING/DONE, SSE berakhir DONE dengan SIMULATING, journal DONE/FAILED + `config_hash`, validasi 0,009/100, `lot besar` sebagai peringatan, field `sizing.fix_lot.value` inactive saat `DYNAMIC_LOT`, telemetry memuat DONE, journal memuat `job-`, dan konsol browser bersih.

---

## 7. Risiko dan Pertanyaan Terbuka

| # | Risiko | Mitigasi |
|---|---|---|
| R-1 | Playwright/Chromium tidak tersedia di lingkungan uji Linux | `playwright==1.64.1` dipin di extra opsional `webui` (`pyproject.toml`, PRD-00 §4); bila unduhan Chromium terblokir, pakai Chromium yang tersedia di lingkungan dan laporkan |
| R-2 | Job nyata WebUI butuh path deals/bars | `mclab webui --deals --bars`; tanpa keduanya job gagal keras dan tercatat FAILED (tidak menebak data) |
| R-3 | SSE ditutup setelah DONE agar golden lolos | Klien menutup EventSource secara sengaja saat DONE/FAILED lalu menyambung ulang tanpa pesan error; percobaan ulang nyata ditandai `SSE TERPUTUS` |
| R-4 | Aturan warna/kontras hanya diuji statis | Kontras token dihitung otomatis dari CSS; verifikasi visual dilakukan di browser pada 360/768/1280 px |

---

## 8. Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0.0 | 2026-12-18 | PRD-M2 pertama: 12 FR, 6 slice, kontrak API + CR-02/03/04/05, rencana tes |
| 1.0.1 | 2026-12-18 | CR-06: `has_report` di `/api/status` + kegagalan thread job selalu `FAILED`; extra `webui` (Playwright 1.64.1) |
