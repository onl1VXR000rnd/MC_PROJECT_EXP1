# Monte Carlo Lab — PRD-M2..M6: Outline per Milestone

| Item | Isi |
|---|---|
| **ID / versi** | PRD-M2-M6 Outlines v1.0.0 (draft untuk tinjauan pemilik) |
| **Tanggal** | 2026-12-09 |
| **Dasar** | FINAL v1.1.0, Addendum A01 v1.0.0, PRD-00 Master, PRD-M1 |
| **Status** | **Outline, bukan PRD lengkap.** Sesuai D-58, PRD penuh tiap milestone ditulis **setelah** milestone sebelumnya selesai dan hasil spike-nya diketahui |

> **Cara membaca.** Satu halaman per milestone: tujuan, prasyarat, ruang lingkup (daftar FR garis besar; ID final ditetapkan di PRD penuh), rujukan, spike/eksperimen, bukti selesai, hal yang belum diketahui, dan input pemilik. FR di sini berstatus **rencana**; jangan dibangun dari outline saja. Angka 🟦 tetap belum ditetapkan. Semua klaim "teruji" merujuk pada kode referensi yang dijalankan pada **data sintetis di Linux**, kecuali disebut lain.

---

## M2: WebUI terhubung ke Lab Core

| | |
|---|---|
| **Tujuan** | Panel kontrol lokal (E3) yang menjalankan job Lab Core lewat HTTP, tanpa menaruh logika simulasi di UI |
| **Prasyarat** | M1 selesai (`mclab` dengan skema 71 parameter, pipeline, journal/telemetry) |
| **Rujukan** | FINAL 8.0, 16 (16.1–16.10), 17.27 (kerangka server), A01 D-57, A13.3 |
| **Kode referensi** | `webui_server.py` (`make_server`) dan golden `test_webui.py` (dijalankan dengan Chromium headless) |

**Ruang lingkup (FR rencana)**
1. Server `http.server` stdlib, bind **`127.0.0.1:8008`** saja; endpoint `/`, `/api/schema`, `/api/status`, `/api/journal`, `/api/events` (SSE), `/api/validate`, `/api/jobs` (202/422/409) sesuai FINAL 16.7.
2. Form **dibangkitkan dari `param_schema.json`** (tiga level Basic/Advanced/Expert; field turun-level tidak hilang); validasi **di server** (422 walau form diakali).
3. **Satu job pada satu waktu**; permintaan kedua saat `RUNNING` ⇒ 409; state IDLE/RUNNING/DONE/FAILED.
4. Telemetry SSE `{stage, pct, msg}` dan journal di panel.
5. Hal yang FINAL 16.7 catat **belum dibangun di skeleton**: endpoint pembaca report (ringkasan teks dari `report_text_summary`), lencana deteksi lot, pengisian ulang kelas CSS "field tidak aktif" tanpa menekan Validasi.
6. Tema gelap lewat CSS custom properties (D-57); **tanpa chart dan tanpa library front-end** (D-37). Panel Forecast (teks saja) hanya menampilkan `NOT_AVAILABLE` sampai M6.

**Spike dan eksperimen:** **SPK-07** (peramban sungguhan: Chrome/Edge, bukan hanya Chromium headless); bagian WebUI dari E-21.

**Bukti selesai:** golden `test_webui` lolos; tes baru untuk 409/422/SSE; SPK-07 dicatat lulus/gagal; invarian "form vs validator dari skema yang sama" punya tes.

**Belum diketahui / risiko:** perilaku di peramban nyata; kebocoran logika simulasi ke JS (dilarang, FINAL 8.0 aturan 1); keamanan lokal (FINAL 16.8) belum diuji.

**Input pemilik:** akses ke Chrome/Edge untuk SPK-07.

---

## M3: Konektor `mt5_api` dan audit ekstraksi (E-15)

| | |
|---|---|
| **Tujuan** | Membaca riwayat deal/bar langsung dari terminal MT5 (read-only), lalu **membuktikan** ledger rakitan cocok dengan laporan terminal |
| **Prasyarat** | M1 (konektor `file_import`, ledger, waktu server); terminal MT5 + akun **demo** di Windows |
| **Rujukan** | FINAL 7.17, 17.12; E-15 (dikerjakan paling dulu pada Fase 1), E-18, E-21; D-32, D-36 |
| **Kode referensi** | FINAL 17.12 (**tidak pernah dijalankan**); tidak ada di kit sebagai kode teruji |

**Ruang lingkup (FR rencana)**
1. `Mt5ApiConnector` memenuhi Protocol `Connector` (PRD-00 §6): `deals`, `bars`, `account_info`, `symbol_spec`, `server_clock`. **Hanya membaca**: tidak ada `order_send`, tidak ada koneksi ke EA pihak ketiga (D-36, D-50). Inti tetap lintas-OS; hanya konektor ini yang Windows-only.
2. Filter lewat magic number (27 EA pemilik), simbol, rentang tanggal.
3. Auto-detect offset server (`detect_server_offset_hours`) dari tick terakhir **saat pasar buka**; fallback sesuai FINAL 7.14.
4. Skrip audit E-15: rekonsiliasi jumlah posisi, total P&L, komisi/swap vs laporan terminal; cek kelengkapan riwayat; deal bertipe balance; distribusi lot per magic (bahan E-18).
5. Verifikasi Windows: multiproses `spawn` identik antar 1/2/3 worker (SPK-02/E-21).

**Spike:** **SPK-01** (kolom dan rekonsiliasi), **SPK-02** (spawn Windows), **SPK-04** (offset/DST), **SPK-06** (versi Python vs paket `MetaTrader5`; bila perlu `requires-python` disesuaikan lewat CR).

**Bukti selesai:** hasil SPK-01/02/04/06 tercatat (lulus **atau** temuan); rekonsiliasi dalam toleransi yang ditetapkan di E-15; tidak ada fungsi trading di kode (tes statis).

**Belum diketahui / risiko:** nama dan tipe kolom di broker nyata; batas rentang riwayat broker; paket `MetaTrader5` mungkin belum mendukung Python 3.13; seluruh kode FINAL 17.12 belum pernah dijalankan.

**Input pemilik:** terminal + akun demo, nama broker/server, konfirmasi offset, **ekspor deal dan laporan terminal** (data pribadi: tidak di-commit). Kredensial tidak masuk repo.

---

## M4: Recorder EA (MQL5, pasif)

| | |
|---|---|
| **Tujuan** | EA pasif yang merekam snapshot equity/posisi ke file, plus pembaca rekaman di Lab, agar drawdown mengambang nyata tersedia **ke depan** dan estimasi dari bar dapat direkonsiliasi |
| **Prasyarat** | M3 (akses terminal, waktu server terverifikasi) |
| **Rujukan** | FINAL 7.15, 7.17, 17.28; E-17; D-33 |
| **Kode referensi** | Kerangka MQL5 FINAL 17.28 (**belum pernah dikompilasi**) |

**Ruang lingkup (FR rencana)**
1. Kompilasi dan perbaikan Recorder EA di MetaEditor; jaminan pasif: tidak ada `#include <Trade\...>`, tidak ada `OrderSend`/`CTrade`, hanya `AccountInfo*`, `Position*`, dan tulis file. Tes statis (grep) untuk jaminan ini.
2. Format berkas: `mclab_equity_<login>.csv` (`time_server;balance;equity;margin;free_margin;positions`) dan `mclab_positions_<login>.csv` (`time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap`), pemisah `;`, waktu server (FINAL 7.17).
3. Konektor `recorder_ea` + pembaca rekaman (`floating.mode = recorder`) di Lab.
4. Rekonsiliasi estimasi floating (bar M15) vs rekaman: ukur bias drawdown maksimum (E-17).
5. Perilaku I/O file MQL5 (`FILE_SHARE_*`, `FileSeek`, `Common` vs `MQL5\Files`) diuji, bukan diasumsikan.

**Spike:** **SPK-03** (kompilasi dan rekaman sesuai format), **SPK-05** (kedekatan estimasi vs equity nyata; mulai di sini, selesai di M5).

**Bukti selesai:** EA terkompilasi tanpa error; berkas terbaca pembaca; bagian Recorder dari E-21; hasil SPK-03/05 tercatat.

**Belum diketahui / risiko:** seluruh kode MQL5 belum pernah dikompilasi; perbedaan perilaku antar build MT5; EA memerlukan izin pemasangan di akun demo pemilik.

**Input pemilik:** izin memasang Recorder EA di terminal demo (pasif, tidak trading).

---

## M5: Mode P, suite validasi, eksperimen, pembekuan ambang

| | |
|---|---|
| **Tujuan** | Implementasi Mode P (harga sintetis), suite validasi V1–V6, eksekusi eksperimen Fase 1–4, dan **pembekuan ambang** (🟦 → angka beku dengan hash dan tanggal) |
| **Prasyarat** | M3 (data nyata), M4 (rekaman equity; disarankan); M1 |
| **Rujukan** | FINAL 9, 13 (13.1–13.4), 17.3–17.10, 17.15, 17.18, 19; D-15, P14 |
| **Kode referensi** | `snip_final.py` (`VOL_SPECS`, `fit_vol_model`, `fhs_paths_arch`; dijalankan sintetis), FINAL 17.3–17.10 (sebagian teruji, sebagian ilustrasi) |

**Ruang lingkup (FR rencana)**
1. Shuffle, iid, dan stationary bootstrap sebagai generator yang dapat dipilih (E-03); `core/volmodels.py` (GARCH/GJR/EGARCH, FHS via `arch`), penghalus ekor EVT (17.5).
2. Suite validasi: **V1** Known-Truth Lab, **V2** null tests, **V3** walk-forward coverage (Kupiec POF, Christoffersen), **V4** konvergensi, **V5** sensitivitas, **V6** ensemble disagreement; V7–V12 sudah ada di M1.
3. Eksekusi eksperimen: Fase 1 (E-01..E-05, E-07, E-15, E-18, E-21), Fase 2 (E-04, E-06, E-10, E-12, E-14, E-17, E-20), Fase 3 (E-08, E-09, E-11, E-13, E-16, E-19), Fase 4 (data nyata, walk-forward).
4. **Protokol pembekuan ambang** (FINAL 13.3): ambang kecukupan data (OI-19), toleransi floating (OI-25), kriteria go/no-go ablation (OI-18), rentang pagar (OI-27) dibekukan **sebelum** melihat hasil data nyata yang dipakai menguji; disimpan dengan hash dan tanggal.
5. Mengisi `volatility_model`, `model_risk`, `estimate_uncertainty` pada report (di M1 berstatus `used:false`/`NOT_RUN`).

**Spike dan eksperimen:** **SPK-05** (selesai), **SPK-08** (hasil dari `mclab bench` pemilik menentukan anggaran komputasi E-12); seluruh katalog E-01..E-21 di atas.

**Bukti selesai:** ambang beku (hash + tanggal); hasil eksperimen tercatat **termasuk yang negatif**; Fase 4 lolos/ gagal terhadap kriteria beku.

**Belum diketahui / risiko:** seluruh Mode P belum divalidasi pada data nyata; hasil eksperimen bisa membuat sebagian komponen H-1 dibuang (aturan "bayar tiket", FINAL 10.3); biaya komputasi Mode P di i3-10105 belum terukur; kode FINAL 17.4–17.10 sebagian ilustrasi.

**Input pemilik:** keputusan penetapan ambang (OI-08, OI-18, OI-19, OI-25, OI-27) setelah melihat hasil; data nyata yang cukup.

---

## M6: Mode F (lapisan Forecast)

| | |
|---|---|
| **Tujuan** | Menjawab dengan jujur "apakah ada bukti arah?": audit arah EA, baseline statistik, kipas jalur, EV per setup, shadow forward, dan gerbang v0.4 aktif di demo |
| **Prasyarat** | M3 untuk F1 (audit EA hanya membaca deal dan bar); M5 untuk F2 ke atas (backbone, ambang beku Mode L) |
| **Rujukan** | A01 A3–A10, A9.1–A9.8, A8; D-43..D-58, OI-28..OI-35, E-22..E-28 |
| **Kode referensi** | `snip_addendum.py` (skor probabilistik, kalibrasi, mesin status skill, walk-forward purge/embargo, audit arah EA, FDR, EV per setup/jalur kontrol; dijalankan sintetis) dan golden `test_addendum*.py` |

**Ruang lingkup (FR rencana), mengikuti fase F0..F5 (A10.1)**
1. **F0 sudah selesai di M1** (slot `forecast = NOT_AVAILABLE`, gerbang v0.4).
2. **F1** audit arah EA (E-22) pada 27 EA: tabel `n`, `n_eff`, hit-rate, `p`, `p_adj` (FDR), ketahanan horizon, paruh-1 vs paruh-2; menetapkan OI-28/OI-29.
3. **F2** baseline statistik walk-forward dengan purge/embargo (E-24), Known-Truth Mode F (E-23), kontrol negatif dan canary bocoran (E-28).
4. **F3** indikator (OI-30; belum dirancang).
5. **F4** shadow forward (E-25), model biaya (E-26), kalibrasi kipas (E-27).
6. **F5** gerbang v0.4 aktif di demo dengan ambang beku; panel Forecast teks di WebUI (D-57).
7. Mesin status skill (`INSUFFICIENT_DATA`, `NOT_DEMONSTRATED`, `HISTORICALLY_SUPPORTED`, `DEMONSTRATED`, `REVOKED`) dan pengamanan pencabutan (A8).

**Aturan emas (A01):** ramalan arah **tidak pernah** melonggarkan batas risiko `k*` (invarian I-1); lab **tidak mengirim order** dan tidak terhubung ke EA (D-36, D-50, D-52).

**Spike dan eksperimen:** E-22..E-28. Tidak ada spike baru; ketergantungan: SPK-01 (data deal valid) dan hasil M5.

**Bukti selesai:** tabel 27 EA; status skill terhitung dari bukti, **hasil `NOT_DEMONSTRATED` adalah hasil sah** (A10.3); invarian dan golden Mode F lolos pada kode di repo; ambang beku sebelum Fase 4.

**Belum diketahui / risiko:** **belum ada eksperimen pada data nyata**; kemungkinan besar tidak ditemukan edge arah (tetap berguna: kipas, `P(sentuh)`, EV per setup, break-even cost); fitur indikator belum dirancang; daya uji pada sampel kecil terbatas (A7.5, A3.5).

**Input pemilik:** keputusan ambang (OI-28 dst.) setelah melihat hasil; periode demo untuk shadow forward.

---

## Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0.0 | 2026-12-09 | Outline pertama M2–M6 |
