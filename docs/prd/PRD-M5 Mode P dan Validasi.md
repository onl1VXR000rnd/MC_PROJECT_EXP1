# PRD-M5 — Mode P (Harga Sintetis), Validasi V1–V6, dan Eksperimen Fase 1–4

| Item | Isi |
|---|---|
| **Versi** | 1.0.0 |
| **Tanggal** | 2026-12-18 |
| **Status** | Diimplementasikan (sintetis + bukti); kalibrasi data nyata tetap tugas pemilik |

## 1. Tujuan
Memberi estimasi risiko yang tidak bergantung hanya pada urutan deal historis: return bar disintesis (shuffle / iid / stationary bootstrap / FHS-GARCH-t), risiko ekor dilihat dengan EVT, dan mutu estimasi diuji suite V1–V6 serta katalog eksperimen E-01..E-21.

## 2. Non-tujuan
- Mode P bukan ramalan arah dan bukan klaim akurasi; semua output adalah estimasi dengan ketidakpastian.
- Tidak mengubah ambang yang sudah dibekukan tanpa `freeze-thresholds --new-version`.
- Eksperimen yang butuh data akun nyata atau waktu kalender berstatus `NOT_DEMONSTRATED` sampai pemilik menyediakan data.

## 3. Cerita pengguna
- Sebagai pemilik, saya memilih `engine.mode="price"` dan ingin laporan yang sama bentuknya dengan Mode L (validasi struktur lulus) ditambah blok `volatility_model` dan `model_risk`.
- Sebagai pemilik, saya ingin `mclab suite` menjalankan V1–V6 dan menulis bukti JSON.
- Sebagai pemilik, saya ingin `mclab experiment --list/--id/--phase` dan `mclab run-phase N` mencatat PASS/FAIL/NOT_DEMONSTRATED apa adanya.

## 4. Requirement
| ID | Requirement | Berkas | Tes |
|---|---|---|---|
| FR-M5-01 | Generator return deterministik + block length otomatis | `src/mclab/core/generators.py` | `tests/core/test_generators.py` |
| FR-M5-02 | Model volatilitas GARCH/GJR/EGARCH + FHS | `src/mclab/core/volmodels.py` | `tests/core/test_volmodels.py` |
| FR-M5-03 | Skenario risiko ekor GPD | `src/mclab/core/tails.py` | `tests/core/test_tails.py` |
| FR-M5-04 | Pipeline Mode P (`engine.mode="price"`) | `src/mclab/pipeline_price.py` | `tests/core/test_pipeline_price.py` |
| FR-M5-05 | Suite V1–V6 + bukti | `src/mclab/validation/` | `tests/validation/test_validation.py` |
| FR-M5-06 | Katalog E-01..E-21 + runner fase | `src/mclab/experiments/` | `tests/validation/test_validation.py` |

## 5. Kriteria penerimaan
- Dua run Mode P dengan seed sama menghasilkan `results` identik.
- Laporan Mode P lolos `validate_report_structure` untuk schema `mc-report/0.4.0`.
- Gate v0.4 membaca aturan dari `thresholds/frozen-v1.json`; hash salah/kedaluwarsa gagal keras.
- Suite dan eksperimen menulis JSON + `.evidence.json`; status sintetis dihitung, status data nyata jujur `NOT_DEMONSTRATED`.

## 6. Metrik keberhasilan
- Seluruh cek V1–V6 pada data sampel menghasilkan status yang dapat diaudit (PASS/FAIL/WARN/INSUFFICIENT_DATA) dan bukti ber-hash git.
- Setelah data nyata tersedia, pemilik menjalankan `mclab run-phase 1..4 --real-data` untuk kalibrasi ambang v2.
