# PRD — Final Scope Plan: Finalisasi M3–M6 (VETO Pemilik)

| Item | Isi |
|---|---|
| **ID / versi** | PRD-Final Scope Plan v1.0.0 |
| **Tanggal** | 2026-12-18 |
| **Status** | **Disetujui pemilik lewat VETO 2026-12-18.** Eksekusi menunggu perintah mulai pemilik. |
| **Dasar** | FINAL v1.1.0, Addendum A01 v1.0.0, PRD-00 Master, PRD-M1, PRD-M2, PRD-M3, PRD-M2-M6 Outlines v1.0.0, `AGENTS.md` |
| **Baseline repo** | `origin/main` commit `425237e`, working tree bersih (2026-12-18) |
| **Sikap pemilik** | Formalities dan aturan konservatif **dipertahankan**; VETO hanya mencabut hambatan proses yang menunda implementasi. Finalisasi tidak bergantung pada hasil report pemilik. |

> Dokumen ini adalah rencana eksekusi, bukan klaim hasil. Tidak ada klaim akurasi, edge, atau
> "terbukti" di dalamnya. Angka dan ambang yang belum ditetapkan tetap ditandai apa adanya.

---

## 1. Klarifikasi pemilik (2026-12-18) — revisi asumsi sebelumnya

Pada percakapan 2026-12-18 pemilik menyatakan:

1. Semua batasan "tidak bisa dituntaskan dari Linux" (verifikasi Windows, data nyata,
   waktu kalender shadow forward, cakupan 27 EA) **adalah formalitas yang dipertahankan**,
   bukan hambatan yang dihapus. Saya tidak boleh menganggapnya selesai tanpa bukti.
2. **Formalities & aturan konservatif tetap berlaku**; tidak ada pelonggaran diam-diam.
3. Pekerjaan tetap **digas sampai 100% final**: seluruh kode, tes, dokumentasi, dan bukti
   sintetis yang bisa dibuat di repo harus selesai dan hijau. **Hasil report/simulasi
   pemilik tidak wajib ada** untuk menyatakan finalisasi selesai; penyesuaian data dan
   kalibrasi pada data nyata dilakukan **setelah** finalisasi, bertahap.
4. Laporan MT5 (`ReportHistory-*.xlsx`) boleh dipakai sebagai bahan kalibrasi, tetapi bukan
   syarat finalisasi.

Konsekuensinya: definisi "100% final" pada dokumen ini adalah **selesai di repo** (kode, tes,
PRD, progres, bukti sintetis) ditambah daftar **gerbang bukti milik pemilik** yang statusnya
jujur `MENUNGGU` sampai perintahnya dijalankan di PC Windows pemilik.

---

## 2. Keputusan VETO Pemilik

Keputusan berikut dicatat sebagai **V-01..V08** dan berlaku untuk seluruh gelombang. Setiap
penyimpangan dari FINAL/Addendum/PRD-00 yang muncul saat eksekusi dicatat sebagai CR
(`CR-YYYY-MM-DD-NN`) di PRD terkait dan `docs/progress-Mx.md`, mengikuti konvensi M1/M2.

| Kode | Keputusan (VETO) | Dampak |
|---|---|---|
| V-01 | **PRD per milestone ditulis berdampingan dengan kode**, bukan sebagai prasyarat (mencabut urutan D-58 yang menunggu milestone sebelumnya selesai). FR-ID final (`FR-M4-xx`, `FR-M5-xx`, `FR-M6-xx`) ditetapkan saat PRD milestone selesai, dalam gelombang yang sama. | Tidak ada gelombang yang menunggu PRD ditulis lebih dulu. |
| V-02 | **Ambang diproposalkan lab, lalu dibekukan.** Pemilik pre-otorisasi angka v1 dari hasil eksperimen sintetis Fase 1 (OI-08, OI-18, OI-19, OI-25, OI-27; kelak OI-28..OI-33), dicatat di CR dan berkas beku bertanggal + hash. | FINAL 13.3 tetap utuh: ambang beku **sebelum** Fase 4 data nyata; perubahan setelah melihat hasil = versi baru + evaluasi baru, bukan edit. |
| V-03 | **Config diisi otomatis dari data/akun** (`mclab init-config`), tidak wajib mengetik 71 field manual. Setiap nilai membawa label sumber dan peringatan bila tidak pasti. Override manual tetap sah. | Menghapus hambatan "semua manual" tanpa melanggar skema. |
| V-04 | **Eksekusi berjalan kontinu dalam gelombang W0–W7** tanpa menunggu persetujuan di antara gelombang; tiap gelombang di-commit dan di-push ke `origin/main`. Pemilik meninjau di batas gelombang. | Alur kerja tetap slice kecil, satu gelombang = satu rangkaian commit. |
| V-05 | **Formalitas dipertahankan penuh.** Verifikasi khusus Windows/MT5, data nyata, waktu kalender shadow forward, dan cakupan EA tetap tercatat sebagai **gerbang bukti** dengan status jujur (`SELESAI DI REPO` / `MENUNGGU PC PEMILIK` / `TIDAK BERLAKU`). | Tidak ada status "lulus" tanpa bukti yang dijalankan. |
| V-06 | **Finalisasi tidak menunggu report pemilik.** Kode, tes, dokumen, dan bukti sintetis menjadi syarat final; hasil report/data nyata adalah input kalibrasi setelahnya. | `Fase 4`, `E-15`, `E-17`, `E-22` tetap masuk katalog dan dijalankan saat data tersedia. |
| V-07 | **F1 "27 EA" diukur atas magic yang ada di riwayat yang diberikan.** EA yang tidak muncul dicatat `NOT_PRESENT`, yang datanya kurang dicatat `INSUFFICIENT_DATA`. | Tabel audit mencakup semua 27 EA yang dikenal; status diisi dari bukti, bukan diasumsikan. |
| V-08 | **Semua penyimpangan dicatat sebagai CR**; CR dianggap disetujui lewat VETO ini kecuali pemilik menolak saat tinjauan gelombang. | Jejak audit tetap lengkap; blueprint tetap read-only. |

### 2.1 Yang TIDAK dicabut VETO (aturan keras tetap berlaku)

- `docs/blueprint/*` read-only; hash `docs/blueprint/SHA256SUMS` diverifikasi di gerbang kualitas.
- Tidak ada fungsi trading/kirim order/koneksi EA pihak ketiga (D-36, D-50, D-52); tidak ada
  `order_send`, `position_close`, `OrderSend`, `CTrade`, dsb.
- Golden test tidak diubah agar lolos; porting golden hanya lewat CR dengan nilai assert tetap.
  Bila golden tidak cocok: berhenti dan laporkan.
- Tidak ada dependensi baru di luar PRD-00 §4 (`numpy`, `scipy`, `pandas`, `arch`, `pytest`,
  `ruff`, `playwright` opsional, `MetaTrader5` opsional). Mode P memakai `arch==9.0.0` yang sudah ada.
- Tidak ada klaim akurasi/edge/"terbukti"; output selalu estimasi dengan ketidakpastian.
- Gagal harus keras, tercatat, terlihat di journal; tidak ada error yang ditelan.
- Determinisme: seed tercatat; hasil identik untuk 1, 2, 3 worker; aman `spawn`.
- WebUI tetap **lima berkas**, stdlib saja, tanpa chart/library (D-37), bind `127.0.0.1:8008..8018`.
- Skema (`mc-params`, `mc-report`) dan ambang beku tidak diubah tanpa CR; perubahan versi
  skema dicatat sebagai CR dan divalidasi terhadap golden/validator.
- Python `>=3.13`; versi pustaka dikunci di `requirements.lock` dan dicatat di provenance.

---

## 3. Baseline dan celah (2026-12-18, commit `425237e`)

| Milestone | Status sekarang | Yang sudah ada | Celah yang ditutup rencana ini |
|---|---|---|---|
| **M1** Lab Core | Selesai | Ledger, sizing, edge, floating estimasi, exposure, bootstrap, parallel, gate v0.3/v0.4, report `mc-report/0.4.0`, journal, CLI `run`/`validate-config`/`gate`/`bench`, bench | `coverage_test` masih `NOT_RUN`; `volatility_model`, `model_risk`, `estimate_uncertainty` belum diisi; slot `forecast` masih `NOT_AVAILABLE` (diisi M5/M6) |
| **M2** WebUI | Selesai | 5 berkas, 71 field/11 seksi, `/api/schema|status|validate|inactive|jobs|events|report`, journal, `start.py`/`start.bat`/`start.sh`, preview Pages | Panel Forecast teks (M6); status Recorder EA di panel Sumber Data (M4) |
| **M3** MT5 Auto Data | Kode selesai, verifikasi Windows belum | `mt5_api` read-only, `source.py` otomatis, `recorder_ea` reader, `mt5_status`, data sampel, PRD-M3, extra `mt5` + lock + auto-install `.venv` | Audit E-15, SPK-01/02/04, perekaman bukti SPK-06 di repo; perintah `verify-windows` |
| **M4** Recorder EA | Sebagian | `data/connectors/recorder_ea.py` pembaca format 7.17 | `mt5/MCLabRecorder.mq5`, skrip kompilasi, `floating.mode=recorder` tersambung ke pipeline/report, rekonsiliasi E-17/SPK-05, uji statis MQL5, bukti kompilasi SPK-03 |
| **M5** Mode P & validasi | Belum mulai | Skema sudah punya `engine.mode`, `vol_model.*`, `mode_p.drift`, `floating.mode`; `arch` terpasang; golden `snip_final` memuat referensi `VOL_SPECS`, `fit_vol_model`, `fhs_paths_arch` | Generator, `volmodels`, EVT, Mode P end-to-end, report fields, suite V1–V6, eksperimen E-01..E-21, `freeze-thresholds` |
| **M6** Mode F | Belum mulai | Slot `forecast = NOT_AVAILABLE`, gate v0.4, parameter `forecast.*`, golden `test_addendum*` | F1 audit EA, F2 baseline walk-forward, F3 fitur, F4 kipas/biaya/shadow forward, F5 gerbang + status skill + panel WebUI teks |

### 3.1 Data pemilik yang tersedia untuk kalibrasi (bukan syarat finalisasi)

Berkas `ReportHistory-115154815.xlsx` yang dilampirkan pemilik (tidak di-commit) memuat
laporan riwayat trade akun **demo** (MetaQuotes-Demo, USD, Hedge), periode 2026-11-05 s.d.
2026-11-16: **354 posisi tertutup** (XAUUSD 318, AUDUSD 36; buy 199, sell 155), saldo
143.623,44. Laporan ini **tidak memuat kolom magic**, tidak memuat snapshot equity, dan tidak
memuat bar — sehingga:

- E-15 (rekonsiliasi ledger vs terminal) dan E-22 (audit arah EA per magic) memerlukan
  ekspor deal lewat `mt5_api` di terminal pemilik (kolom magic tersedia di deal history).
- E-17/SPK-05 dan pengisian `floating.mode=recorder` memerlukan snapshot Recorder EA mulai
  saat EA dipasang; data masa lalu tidak dapat direkonstruksi.
- Ukuran sampel (2 minggu, 2 simbol) kemungkinan menghasilkan `INSUFFICIENT_DATA` pada
  sebagian uji; itu **hasil yang sah** dan dicatat, bukan alasan menurunkan ambang.

---

## 4. Diagram ketergantungan gelombang

```
W0 fondasi & CLI ──► W1 verifikasi M3 ──► W2 M4 Recorder EA ──┐
   │                                                           ▼
   └──────────────► W3 Mode P ──► W4 suite V1–V6 ──► W5 E-01..E-21 + freeze ambang ──► W6 Mode F (F1–F5)
                                                                                              │
                                                                                              ▼
                                                                                        W7 penutupan
```

- W3–W5 tidak menunggu W2 untuk bagian sintetis; E-17 (rekonsiliasi floating) membawa tanda
  `MENUNGGU BUKTI` sampai snapshot Recorder tersedia.
- W6-F1 (audit EA) bisa jalan begitu W1 tersedia; F2 ke atas memakai ambang beku W5.
- W7 menutup dokumentasi dan merangkum semua gerbang bukti pemilik.

---

## 5. Rencana eksekusi per gelombang (±36 slice)

Setiap slice: tes bersama kode, `scripts/check` hijau, commit Conventional Commit dengan ID
FR/slice, push di akhir gelombang. Slice ID `Wx-Sy` adalah ID perencanaan; FR final mengikuti
PRD masing-masing.

### W0 — Fondasi, VETO, dan CLI (4 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W0-S1 | Dokumen ini + pembaruan peta milestone PRD-00 (status M3–M6, catatan V-01..V08) + PRD-M4/M5/M6 kerangka (target FR) + tautan README | `docs/prd/PRD-Final Scope Plan.md`, `PRD-00 Master.md`, `PRD-M4..M6` awal, `README.md` | Dokumen ada; tes repo tetap hijau |
| W0-S2 | Modul `thresholds/`: skema berkas beku (`frozen-vN.json`: nilai, tanggal, hash, provenance, CR), pemuat, verifikasi hash; gagal keras bila hash/versi tidak cocok; mode `provisional` eksplisit hanya untuk Fase 1 | `src/mclab/thresholds/`, `tests/thresholds/` | Tes: hash cocok/tidak cocok, field wajib, tolak berkas kedaluwarsa |
| W0-S3 | Modul `evidence/`: penulis JSON bukti seragam (`kind`, `id`, `date_utc`, `git_sha`, `seed`, `python`, paket, mesin, input, `outcome`, `findings`, artefak) ke `runs/...` | `src/mclab/evidence/`, `tests/evidence/` | Tes determinisme isi (kecuali timestamp), validasi skema |
| W0-S4 | CLI `mclab init-config`: mengisi config dari data/akun (sizing terdeteksi, `reference_capital` dari saldo, `server_time` dari offset, magic dari deal, `connector.source`); menulis `config.json`; `--dry-run`, `--json`, `--out`, tolak menimpa tanpa `--force`; pesan asal tiap nilai | `src/mclab/cli.py`, `src/mclab/config/autofill.py`, `tests/config/`, `tests/static/` | Tes: isi otomatis cocok skema, `--dry-run` tidak menulis, exit 0/1/2, `--help` contoh |

### W1 — Verifikasi M3 di Windows (3 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W1-S1 | `mclab verify-windows`: menjalankan SPK-01 (kolom & rekonsiliasi deal), SPK-02 (determinisme `spawn` 1/2/3 worker di Windows), SPK-04 (offset/DST server saat pasar buka/tutup), SPK-06 (versi Python + paket `MetaTrader5`); hasil JSON bukti + tabel manusia; exit 1 bila ada temuan; bisa diuji di Linux dengan modul MT5 palsu | `src/mclab/tools/verify_windows.py`, `src/mclab/cli.py`, `tests/tools/` | Tes dengan MT5 palsu: semua SPK jalan, temuan dilaporkan keras |
| W1-S2 | Audit E-15 `mclab audit-mt5`: rekonsiliasi jumlah posisi, total P&L, komisi/swap, deal balance, kelengkapan riwayat, distribusi lot per magic (bahan E-18); filter magic/simbol/tanggal; jalan pada CSV maupun MT5 | `src/mclab/tools/audit_mt5.py`, `src/mclab/cli.py`, `tests/tools/` | Tes sintetis: ledger cocok/tidak cocok terdeteksi; tanpa fungsi trading |
| W1-S3 | Bagian "Verifikasi Windows" di PRD-M3, `docs/progress-M3.md`, dan format intip bukti (`runs/verify/*.json` di-commit setelah pemilik menjalankan); status SPK-06 dicatat dari log pemilik 2026-12-18 (`metatrader5-5.0.6231-cp313-cp313-win_amd64.whl`) sebagai bukti paket, terminal tetap `MENUNGGU` | `docs/prd/PRD-M3 MT5 Auto Data.md`, `docs/progress-M3.md` | Tabel SPK-01/02/04/06 dengan status jujur |

### W2 — M4 Recorder EA + `floating.mode=recorder` (5 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W2-S1 | `mt5/MCLabRecorder.mq5`: EA pasif (hanya `AccountInfo*`, `Position*`, `FileWriteString`); tanpa `Trade\`, tanpa `OrderSend`/`CTrade`; header format 7.17 persis; flush+close tiap baris; rotasi berkas; satu cap waktu per snapshot; interval minimum 5 detik; celah terekam lewat jarak timestamp | `mt5/MCLabRecorder.mq5`, `tests/static/test_mql5.py` | Tes statis larangan kata kunci + kontrak header/format 7.17 |
| W2-S2 | `scripts/compile_ea.ps1`: mencari `metaeditor64.exe` di lokasi standar (tanpa registry), kompilasi `/compile:... /log:...`, cek 0 error; `-Install` opsional menyalin ke `MQL5\Experts`; panduan manual MetaEditor; unggah `.ex5` tidak di-commit | `scripts/compile_ea.ps1`, docs PRD-M4 | Skrip dibaca/diuji statis di Linux; kompilasi nyata = bukti pemilik (SPK-03) |
| W2-S3 | `core/floating_recorder.py`: seri floating dari snapshot equity/posisi, bucket MTM harian, laporan celah (tidak diisi diam-diam), validasi akun/simbol/rentang; integrasi pipeline saat `floating.mode=recorder`; error keras bila berkas hilang | `src/mclab/core/floating_recorder.py`, `src/mclab/pipeline.py`, `tests/core/` | Tes sintetis: trough, gap, kesesuaian format 7.17, determinisme |
| W2-S4 | Rekonsiliasi SPK-05/E-17 `mclab reconcile-floating`: estimasi M15 vs rekaman (bias DD maksimum, sampel overlap); memakai ambang toleransi dari berkas beku; tanda `MENUNGGU BUKTI` bila belum ada snapshot | `src/mclab/tools/reconcile.py`, `src/mclab/cli.py`, `tests/tools/` | Tes pada data sintetis; hasil negatif/gap tercatat |
| W2-S5 | Status Recorder di `/api/data` + panel Sumber Data (5 berkas tetap); PRD-M4 final (FR-M4-xx) + `progress-M4.md` | `src/mclab/webui/`, `tests/webui/`, `docs/prd/PRD-M4 Recorder EA.md`, `docs/progress-M4.md` | Tes WebUI + PRD-M4 lengkap |

### W3 — M5 Mode P (5 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W3-S1 | Generator Mode L/P: shuffle, iid bootstrap, stationary bootstrap (mode blok otomatis/geometrik sesuai FINAL 17.3 & OI-07), terhubung ke `simulation.generator` | `src/mclab/core/generators.py`, `src/mclab/core/bootstrap.py`, `tests/core/` | Cocok dengan golden `snip_final` untuk nilai yang diuji |
| W3-S2 | `core/volmodels.py`: GARCH/GJR/EGARCH + FHS via `arch`, dua tingkat parameter uncertainty (FINAL 17.17), kegagalan fit = peringatan keras + fallback tercatat, bukan diam | `src/mclab/core/volmodels.py`, `tests/core/` | Tes cocok `VOL_SPECS`/`fit_vol_model`/`fhs_paths_arch`; seed tetap |
| W3-S3 | `core/tails.py`: sampler EVT GPD (FINAL 17.5), pemilihan threshold, diagnostik CL/CR, fallback ekor empiris bila EVT gagal | `src/mclab/core/tails.py`, `tests/core/` | Tes bentuk ekor, parameter fringe, kegagalan keras |
| W3-S4 | `core/modep.py` + pipeline: jalur harga → floating → drawdown → k* (Mode P), `engine.mode`, `vol_model.*`, `mode_p.drift`, bucket, determinisme 1/2/3 worker | `src/mclab/core/modep.py`, `src/mclab/pipeline.py`, `tests/core/`, `tests/golden/` | Tes end-to-end Mode P; determinisme bit-identik |
| W3-S5 | Mengisi `volatility_model`, `model_risk` (ensemble disagreement), `estimate_uncertainty`, provenance Mode P di report; validator struktur; tidak mengubah versi skema tanpa CR | `src/mclab/report/writer.py`, `src/mclab/pipeline.py`, `tests/report/` | Tes report: field terisi, provenance benar, `forecast` tetap `NOT_AVAILABLE` |

### W4 — M5 suite validasi V1–V6 (4 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W4-S1 | `mclab suite --only V1,V2,... --out ...`: kerangka runner + JSON hasil + ringkasan manusia; kriteria lulus dari berkas ambang beku (fase 4) atau mode pengukuran (fase 1) | `src/mclab/validation/runner.py`, `src/mclab/cli.py`, `tests/validation/` | Tes CLI: exit code, `--only`, `--json` |
| W4-S2 | V1 Known-Truth Lab + V2 null tests (false-positive rate di bawah null, kalibrasi CI) | `src/mclab/validation/v1_known_truth.py`, `v2_null.py`, `tests/validation/` | Tes sintetis deterministik |
| W4-S3 | V3 walk-forward coverage (Kupiec POF, Christoffersen), V4 konvergensi | `src/mclab/validation/v3_coverage.py`, `v4_convergence.py`, `tests/validation/` | Tes: statistik cocok rumus, hasil batas terdeteksi |
| W4-S4 | V5 sensitivitas, V6 ensemble disagreement; integrasi dengan `mclab run` (coverage_test) | `src/mclab/validation/v5_sensitivity.py`, `v6_disagreement.py`, `tests/validation/` | Tes; `coverage_test` tidak lagi `NOT_RUN` bila suite dijalankan |

### W5 — Eksperimen E-01..E-21 dan pembekuan ambang (4 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W5-S1 | Katalog eksperimen `E-01..E-21` (fase, input, metrik, status) + `mclab experiment <id>` dan `--phase 1|2|3|4`, seed tetap, bukti JSON, hasil negatif tercatat; eksperimen yang butuh Windows/data ditandai `MENUNGGU BUKTI` | `src/mclab/experiments/catalog.py`, `runner.py`, `src/mclab/cli.py`, `tests/experiments/` | Tes katalog lengkap 21 ID, `--phase` memilih subset, exit code |
| W5-S2 | Fase 1 (E-01..E-05, E-07, E-15, E-18, E-21) bagian sintetis + Fase 2–3 sintetis (E-04, E-06, E-10, E-12, E-14, E-17, E-20; E-08, E-09, E-11, E-13, E-16, E-19); E-12 memakai `runs/bench-20261218.json` pemilik | `src/mclab/experiments/phases.py`, `runs/experiments/`, `tests/experiments/` | Semua hasil tersimpan dengan bukti; yang menunggu ditandai jujur |
| W5-S3 | `mclab freeze-thresholds`: membaca usulan, `--dry-run` menampilkan diff, menulis `thresholds/frozen-v1.json` (nilai OI-08/18/19/25/27, tanggal, hash, provenance, CR); menolak menimpa versi beku tanpa `--new-version`; pipeline/gate/suite menolak hash tidak cocok | `src/mclab/thresholds/freeze.py`, `src/mclab/cli.py`, `thresholds/frozen-v1.json`, `tests/thresholds/` | Tes: dry-run tidak menulis, hash stabil, mismatch gagal keras |
| W5-S4 | PRD-M5 final (FR-M5-xx), `docs/progress-M5.md`, katalog hasil eksperimen + status; Fase 4 disiapkan sebagai perintah pemilik (`mclab experiment --phase 4`) tanpa dijalankan di Linux | `docs/prd/PRD-M5 Mode P dan Validasi.md`, `docs/progress-M5.md` | PRD lengkap, tabel eksperimen dengan status jujur |

### W6 — M6 Mode F (F1–F5) (8 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W6-S1 | F1 E-22 `mclab ea-audit`: tabel per magic/EA (`n`, `n_eff`, hit-rate, rata-rata bertanda, `p`, `p_adj` FDR, ketahanan horizon ×0,5/×1/×2, paruh-1 vs paruh-2); definisi harga entry & horizon (`median_holding`) dibekukan sebelum melihat `p` (OI-29); EA tak ada = `NOT_PRESENT` | `src/mclab/forecast/audit.py`, `src/mclab/cli.py`, `tests/forecast/` | Tes sintetis + golden `test_addendum`; output JSON bukti |
| W6-S2 | F2 baseline walk-forward purge/embargo (E-24), Known-Truth Mode F (E-23), kontrol negatif + canary bocoran (E-28), skor BSS/kalibrasi/CI blok (A9.1) | `src/mclab/forecast/baseline.py`, `tests/forecast/` | Tes sintetis; invarian anti-bocoran |
| W6-S3 | F3 himpunan fitur: baseline A4.3 dibekukan lebih dulu; kandidat indikator hanya dengan hipotesis tertulis + standar bukti sama + ablasi "bayar tiket" + FDR; CR untuk OI-30 | `src/mclab/forecast/features.py`, `tests/forecast/` | Fitur beku tercatat; hasil negatif sah |
| W6-S4 | F4 kipas jalur + `P(sentuh)` + EV per setup dengan jalur kontrol (A4.5–A4.6), model biaya (E-26: spread bar vs deal, slippage per sesi, `break_even_cost`), kalibrasi kipas 1/3/5 hari OOS (E-27); mengisi `forecast.*` di report | `src/mclab/forecast/fan.py`, `cost.py`, `ev.py`, `src/mclab/pipeline.py`, `tests/forecast/` | Tes; report memuat blok forecast valid; `forecast` tidak lagi `NOT_AVAILABLE` bila `forecast.enabled=true` |
| W6-S5 | F4 shadow forward `mclab shadow-record`: mencatat ramalan harian (label drift, horizon, kuantil kipas, EV setup) ke `runs/forecast/shadow-*.jsonl`; evaluasi BSS/kalibrasi saat hasil tiba; `forward_n_min` dari ambang beku; kode selesai, bukti menumpuk dengan waktu kalender | `src/mclab/forecast/shadow.py`, `src/mclab/cli.py`, `tests/forecast/` | Tes siklus catat → evaluasi dengan data sintetis bertanggal |
| W6-S6 | F5 mesin status skill (A8: `INSUFFICIENT_DATA`, `NOT_DEMONSTRATED`, `HISTORICALLY_SUPPORTED`, `DEMONSTRATED`, `REVOKED` + pengamanan pencabutan) + aktivasi gate v0.4 dengan ambang beku; invarian I-1: ramalan tidak pernah melonggarkan `k*` | `src/mclab/forecast/status.py`, `src/mclab/gate/v04.py`, `tests/forecast/`, `tests/gate/` | Tes semua transisi status; tes invarian I-1 |
| W6-S7 | Panel Forecast teks di WebUI (label drift, status skill, alasan, EV/setup, `NOT_AVAILABLE` bila belum ada; tanpa chart; 5 berkas tetap); `scripts/build_preview.py` dijalankan | `src/mclab/webui/static/*`, `docs/preview/*`, `tests/webui/`, `tests/static/test_preview.py` | Tes UI + preview identik |
| W6-S8 | PRD-M6 final (FR-M6-xx), `docs/progress-M6.md`, daftar status E-22..E-28 dan F1–F5 dengan status jujur | `docs/prd/PRD-M6 Mode F.md`, `docs/progress-M6.md` | PRD lengkap; tidak ada klaim edge |

### W7 — Penutupan dan kalibrasi (3 slice)

| Slice | Isi | Berkas utama | Bukti selesai |
|---|---|---|---|
| W7-S1 | Audit akhir: `scripts/check` (ruff check, ruff format --check, pytest) hijau; tes statis larangan trading, hash blueprint, golden utuh, dependensi hanya PRD-00 §4, WebUI 5 berkas; cek browser 360/768/1280 px | seluruh repo, `tests/static/` | Output `scripts/check` hijau |
| W7-S2 | Dokumen final: PRD-00 peta milestone, PRD-M4/M5/M6 berstatus selesai (bagian repo), `progress-M3..M6`, README (perintah baru), `AGENTS.md` §6/§7 bila peta repo/ perintah berubah, preview Pages bila statis berubah | `docs/**`, `README.md`, `AGENTS.md` | Dokumen konsisten; tidak menyentuh blueprint |
| W7-S3 | Daftar gerbang bukti pemilik + format pengembalian: pemilik menjalankan `mclab verify-windows`, kompilasi EA (`scripts/compile_ea.ps1` / MetaEditor), pasang EA di chart demo, `mclab reconcile-floating`, `mclab experiment --phase 4`, `mclab shadow-record` harian; bukti JSON di-commit → status `SELESAI`; temuan → slice `fix(...)` baru | `docs/progress-M3..M6.md`, `runs/verify/`, `runs/forecast/` | Tabel status gerbang bukti jujur; push terakhir |

---

## 6. Rencana finalisasi dokumentasi dan PRD (yang di-VETO)

| Dokumen | Sebelum (aturan lama) | Sesudah (V-01) |
|---|---|---|
| `PRD-M4 Recorder EA.md`, `PRD-M5 ...`, `PRD-M6 ...` | Ditulis **setelah** milestone sebelumnya selesai (D-58) | Ditulis lengkap **di dalam gelombang masing-masing**: kerangka + daftar FR rencana di slice pertama, finalisasi as-built di slice terakhir. Struktur sama dengan PRD-M1: header (ID/versi/tanggal/dasar/status), tujuan, non-goals, user stories + AC, tabel FR (`FR-M4-01..`) dengan rujukan FINAL/Addendum, perilaku, modul, tes, traceability, risiko, open item |
| `PRD-M2-M6 Outlines.md` | Satu-satunya sumber FR rencana | Tidak diubah; tetap historis. PRD penuh merujuk outline dan FINAL/Addendum |
| `PRD-00 Master.md` | Peta milestone M1–M6, urutan baca, CR | Diperbarui statusnya (M3–M6), ditambah catatan V-01..V08, peta modul baru (`thresholds/`, `validation/`, `experiments/`, `forecast/`, `mt5/`), tanpa mengubah keputusan inti |
| `PRD-M3 MT5 Auto Data.md` | Status "selesai 2026-12-18" tanpa bagian verifikasi | Ditambah bagian verifikasi Windows (SPK-01/02/04/06, E-15) dengan status jujur |
| `docs/progress-M3.md` .. `progress-M6.md` | Belum ada | Tabel slice (status, commit, catatan), daftar CR, hasil verifikasi, bagian "terbuka" yang menyebut gerbang bukti pemilik |
| CR | Tercatat di PRD/progress (M1/M2) | Sama; setiap penyimpangan desain/ambang/field/endpoint/dependensi = `CR-YYYY-MM-DD-NN` di PRD terkait + progress; blueprint tetap read-only |
| `README.md` | Ringkasan perintah lama | Ditambah perintah baru dan pintu masuk dokumen ini |
| `AGENTS.md` | Peta repo dan perintah lama | Diperbarui hanya bagian peta repo/perintah yang memang berubah; aturan keras tidak dilonggarkan |
| `docs/preview/*` | Dibangun dari `webui/static/*` | Dibangun ulang setiap `webui/static/*` berubah (`scripts/build_preview.py`); tes `test_preview.py` hijau |

Aturan penulisan dokumen: bahasa Indonesia untuk prosa, identifier/field/kode alasan/perintah
Inggris; angka yang belum ditetapkan ditandai apa adanya; tidak ada klaim akurasi/edge.

---

## 7. Kontrak CLI dan tooling (keputusan engineer CLI)

Perintah baru (semua punya `--help` dengan contoh, `--json` untuk keluaran mesin, log ke stderr
+ journal, tidak pernah bertanya bila stdout bukan TTY, menghormati `NO_COLOR`, tanpa jaringan
saat start-up; exit code `0` sukses, `1` gagal/ada temuan, `2` usage salah):

| Perintah | Fungsi | Keluaran utama | Menulis berkas? | Dry-run |
|---|---|---|---|---|
| `mclab init-config` | Isi config dari data/akun, label asal nilai | `config.json` / stdout `--json` | Ya | `--dry-run`; tolak menimpa tanpa `--force` |
| `mclab verify-windows` | SPK-01/02/04/06 | `runs/verify/windows-<tanggal>.json` | Ya | `--dry-run` untuk uji Linux |
| `mclab audit-mt5` | E-15 rekonsiliasi ledger vs terminal | `runs/audit/audit-<tanggal>.json` | Ya | — |
| `mclab reconcile-floating` | SPK-05/E-17 estimasi vs rekaman | `runs/verify/floating-<tanggal>.json` | Ya | — |
| `mclab suite` | V1–V6 | `runs/suite/<tanggal>.json` | Ya | — |
| `mclab experiment` | E-01..E-21 per fase | `runs/experiments/E-xx.json` | Ya | `--dry-run` menampilkan daftar |
| `mclab freeze-thresholds` | Usul + bekukan ambang | `thresholds/frozen-vN.json` | Ya | `--dry-run` menampilkan diff |
| `mclab ea-audit` | F1 E-22 tabel audit arah | `runs/forecast/ea-audit-<tanggal>.json` | Ya | — |
| `mclab shadow-record` | Catat/evaluasi ramalan forward | `runs/forecast/shadow-*.jsonl` | Ya | `--dry-run` |

Perintah lama tetap: `run`, `validate-config`, `gate`, `bench`, `webui` (mendapat `--help`
contoh dan `--json` yang belum ada bila belum).

- **Urutan prioritas konfigurasi:** flag CLI > `config.json` > default `param_schema.json`.
- **Ambang:** hanya dari berkas beku yang hash-nya cocok (`thresholds/frozen-vN.json`);
  ketidakcocokan = gagal keras. Sebelum pembekuan, hanya mode `provisional` yang eksplisit
  dan tercatat di bukti; tidak pernah dipakai untuk keputusan Fase 4/gate.
- **Bukti:** setiap perintah yang menghasilkan bukti menulis JSON seragam (`W0-S3`) yang
  memuat git sha, seed, versi pustaka, mesin, input, hasil, temuan.
- **Distribusi:** tetap console script `mclab` dari `pyproject.toml` + `start.py`/`start.bat`;
  tidak ada kanal distribusi baru. Versi skema/ambang dikelola lewat CR, bukan semver paket.
- **Mesin/OS:** Linux (komputer ini) untuk seluruh pengembangan dan tes; Windows untuk perintah
  yang bergantung MT5/MetaEditor, dijalankan pemilik dengan perintah yang sama.

---

## 8. Strategi tes dan bukti

- **Tes bersama kode tiap slice**; fungsi murni dulu, I/O kemudian; seed tetap.
- **Golden tidak disentuh**; bila nilai tidak cocok, berhenti dan laporkan.
- **Tes statis:** larangan fungsi trading di `src/`; kata kunci terlarang di MQL5; hash
  blueprint; golden utuh; WebUI 5 berkas; dependensi hanya PRD-00 §4; preview identik.
- **Tes CLI:** `--help` (contoh ada), exit code 0/1/2, `--json` valid, `--dry-run` tidak
  menulis, perilaku non-TTY, `NO_COLOR`.
- **Determinisme:** 1/2/3 worker identik (Linux sekarang, Windows lewat SPK-02 pemilik).
- **Bukti eksperimen:** semua hasil (termasuk negatif dan `MENUNGGU BUKTI`) disimpan di
  `runs/experiments/`, `runs/verify/`, `runs/suite/`, `runs/forecast/` dan di-commit.
- **Gerbang kualitas per slice:** `scripts/check` (`ruff check`, `ruff format --check`,
  `pytest -q`) hijau. Di akhir gelombang: jalan ulang dan push ke `origin/main`.

---

## 9. Definisi selesai "100% final"

Finalisasi dinyatakan selesai (di repo) bila semua butir berikut terpenuhi:

1. Semua FR `PRD-M4`, `PRD-M5`, `PRD-M6` terimplementasi dan teruji; PRD-M3 bagian verifikasi
   lengkap dengan status jujur.
2. Seluruh perintah baru berfungsi dengan `--help` + contoh, exit code teruji, `--json` teruji,
   penulis berkas punya `--dry-run` atau konfirmasi.
3. `scripts/check` hijau pada kode final; golden utuh; tes statis lolos.
4. `thresholds/frozen-v1.json` ada, bertanggal, ber-hash, berversi, dengan CR; pipeline/gate/
   suite menolak ketidakcocokan.
5. Katalog eksperimen E-01..E-21 lengkap: yang bisa dijalankan di Linux sudah menghasilkan
   bukti tersimpan; yang butuh Windows/data nyata berstatus `MENUNGGU BUKTI`/`TIDAK BERLAKU`.
6. Laporan WebUI, panel Forecast teks, dan preview diperbarui tanpa pelanggaran lima berkas.
7. Dokumen (PRD-00, PRD-M3..M6, progress-M3..M6, README, AGENTS bila perlu) sinkron dengan kode.
8. Semua gelombang ter-commit dan ter-push ke `origin/main`; working tree bersih (kecuali
   berkas milik pemilik yang tidak disentuh).

**Gerbang bukti milik pemilik** (tidak memblokir butir 1–8; tidak boleh diklaim selesai tanpa
dijalankan): SPK-01, SPK-02, SPK-04 (terminal MT5 Windows), SPK-03 kompilasi EA di MetaEditor,
E-15 rekonsiliasi data nyata, E-17/SPK-05 dengan snapshot Recorder, Fase 4 data nyata, E-22
data nyata, shadow forward F4–F5 (butuh waktu kalender). Hasil sah untuk Mode F bisa
`NOT_DEMONSTRATED` atau `INSUFFICIENT_DATA`.

---

## 10. Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Mode P berat di i3-10105 | Vektorisasi, `--quick`, anggaran dari `runs/bench-20261218.json`, 3 worker; default `n_paths` mengikuti bukti E-12 |
| `arch` GARCH gagal konvergen pada seri pendek/sintetis | Kegagalan keras + fallback eksplisit (shuffle/iid) tercatat di report, bukan diam |
| Sampel nyata kecil (2 minggu, 2 simbol) → `INSUFFICIENT_DATA` | Diterima sebagai hasil sah; ambang tidak diturunkan untuk memaksa putusan |
| Ambang disetel setelah lihat data nyata | Pembekuan v1 dari Fase 1 sintetis sebelum Fase 4; perubahan = versi baru + data baru (FINAL 13.3) |
| OI-30 (fitur indikator) belum dirancang | Baseline A4.3 dibekukan lebih dulu; kandidat indikator hanya dengan hipotesis tertulis + CR |
| Golden Mode P/F tidak cocok | Berhenti dan laporkan; tidak mengubah golden |
| Verifikasi Windows tidak bisa diulang di Linux | Kode ganda (fake MT5 module) di tes Linux; bukti nyata dari `mclab verify-windows` pemilik |
| Batas lima berkas WebUI | Panel Forecast/Recorder masuk berkas yang ada; preview dibangun ulang |
| Lingkup membengkak di luar FINAL/Addendum | Setiap tambahan field/endpoint/parameter = CR; blueprint read-only |

---

## 11. Kebutuhan pemilik (setelah finalisasi repo)

1. Di PC Windows: `pip install -e ".[dev]"` (atau `start.bat`), lalu
   `mclab verify-windows --out runs/verify/windows-<tanggal>.json`.
2. Kompilasi Recorder EA: `scripts/compile_ea.ps1` (atau MetaEditor), pasang di satu chart
   akun demo; setelah merekam beberapa jam, `mclab reconcile-floating ...`.
3. Setelah ambang beku dan data tersedia: `mclab experiment --phase 4`, `mclab ea-audit ...`.
4. Harian selama periode demo: `mclab shadow-record ...` untuk bukti forward.
5. Kembalikan berkas bukti JSON (di-commit) agar status gerbang di `docs/progress-Mx.md`
   berubah dari `MENUNGGU BUKTI` menjadi `SELESAI`; temuan ditangani slice `fix(...)` baru.

---

## 12. Asumsi dan pertanyaan terbuka

- **Asumsi 1:** VETO pemilik mencakup persetujuan atas V-01..V08 di atas, termasuk pembekuan
  ambang v1 dari hasil Fase 1 sintetis sebagai usulan lab yang dicatat di CR.
- **Asumsi 2:** commit dan push ke `origin/main` dilakukan di akhir tiap gelombang; pemilik
  meninjau setelah gelombang selesai, bukan sebelum mulai.
- **Asumsi 3:** laporan xlsx yang dilampirkan hanya contoh kalibrasi; sumber utama data nyata
  adalah ekspor terminal MT5 lewat `mt5_api` (memuat magic) dan snapshot Recorder EA.
- **Asumsi 4:** bila VETO perlu penyesuaian saat eksekusi, pemilik dapat menghentikan atau
  mengubah arah di batas gelombang; pekerjaan yang sudah di-commit tetap tercatat.

## Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0.0 | 2026-12-18 | Dokumen pertama: klarifikasi pemilik (formalities dipertahankan), V-01..V08, baseline `425237e`, gelombang W0–W7 (±36 slice), rencana dokumentasi/PRD, kontrak CLI, strategi tes/bukti, definisi selesai, risiko, kebutuhan pemilik |
