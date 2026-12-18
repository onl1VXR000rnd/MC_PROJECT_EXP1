# Progress M2 — WebUI Control Panel

| Slice | Status | Commit | Catatan |
|---|---|---|---|
| M2-S0 | selesai | (commit ini) | PRD-M2, `docs/ui/INSTRUCTION-WebUI_Control_Panel_UI-UX.md` (v3.0.0, sha256 `4bf7d8f1…`), `docs/progress-M2.md`, CR-02..05 |
| M2-S1 | selesai | (commit ini) | `src/mclab/webui/server.py` + `__init__.py`, `mclab webui`, bind 127.0.0.1 port 8008..8018, CSP/header keamanan, `/api/schema`, `/api/status`, `/api/journal`, aset daftar putih |
| M2-S2 | selesai | (commit ini) | `static/index.html`, `style.css`, `app.js`: token gelap, 11 seksi, 71 field (19/44/71), dropdown kustom, tanpa inline style/script, tanpa chart/library |
| M2-S3 | selesai | (commit ini) | `/api/validate`, `/api/inactive`, tanda `.inactive`, tombol disabled, `tests/webui/test_static_ui.py` (larangan visual, kontras token, skala font, 6 banner) |
| M2-S4 | selesai | (commit ini) | `POST /api/jobs` 202/422/409/400, SSE `/api/events`, journal FAILED, `/api/report`, penjaga thread job (kegagalan report → FAILED, tidak tertinggal RUNNING), panel konsol |
| M2-S5 | selesai | (commit ini) | porting golden `tests/golden/test_webui.py` (GX-03), buka di `conftest.py`, cek browser 360/768/1280 px, penutupan M2 |

## Change Request dicatat

- **CR-2026-12-18-02 — lokasi berkas.** Dokumen UI/UX menulis `webui/`; berkas ditempatkan di `src/mclab/webui/` (+ `static/`) sesuai AGENTS.md §6. Tetap lima berkas.
- **CR-2026-12-18-03 — endpoint tambahan M2.** `POST /api/inactive` dan `GET /api/report?job_id=` ditambahkan di luar daftar FINAL 16.7 atas dasar outline M2 dan catatan "belum dibangun di skeleton"; keduanya memakai validator dan `report_text_summary` yang sudah ada.
- **CR-2026-12-18-04 — view model skema.** `schemas/param_schema.json` tidak diubah; server membentuk view model turunan (`section`, `control`, `wide`, `warn_msgs`, `active`) di `/api/schema`.
- **CR-2026-12-18-05 — GX-03 golden `test_webui`.** Golden diporting dari skema 47 field dan DOM skeleton lama ke skema repo 71 field dan DOM UI baru; seluruh assert perilaku dipertahankan.
- **CR-2026-12-18-06 — `has_report` dan kegagalan job.** `/api/status` membawa `has_report`; kegagalan apa pun di thread job (job_fn, ringkasan report, tulis report, journal) berakhir `FAILED` dan tercatat di journal, tidak pernah tertinggal `RUNNING`.
- **CR-2026-12-18-07 — dependensi opsional WebUI.** `playwright==1.64.1` dipin di extra `webui` (`pyproject.toml`) dan `requirements.lock` sesuai PRD-00 §4; hanya untuk uji WebUI M2.

## Verifikasi M2 (2026-12-18)

- `scripts/check` → hijau: `ruff check` bersih, `ruff format --check` 57 file, `pytest -q` 152 tes lolos, exit 0.
- `PYTHONPATH=src .venv/bin/python -m pytest -q tests/webui -o addopts=""` → 17 passed.
- `PYTHONPATH=src .venv/bin/python -m pytest -q -s tests/golden/test_webui.py -o addopts=""` → mencetak `ALL OK webui`; golden tidak punya fungsi test (assert jalan saat impor) sehingga pytest melaporkan "no tests ran".
- `.venv/bin/python scripts/diff_asserts.py` → `OK`, GX-01/GX-02/GX-03.
- Browser headless (Playwright 1.64.1 + Chromium lingkungan) pada 360, 768, 1280 px: tanpa overflow horizontal, tanpa error konsol; header membungkus rapi di 360 px; validasi, run, telemetry, journal, report tampil.
- Pasang Playwright di mesin baru: `pip install -e ".[dev,webui]"` lalu `playwright install chromium`.

## Terbuka

- SPK-07: Chrome/Edge sungguhan di mesin pengguna belum diuji; baru Chromium headless.
- Job dengan data MT5 nyata belum diuji lewat WebUI (fixture/sampel golden); jalankan `mclab webui --deals ... --bars ...`.
- `scripts/check.ps1` di Windows tetap terbuka.
