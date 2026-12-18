# PRD-M4 — Recorder EA dan Floating Real-Time

| Item | Isi |
|---|---|
| **Versi** | 1.0.0 |
| **Tanggal** | 2026-12-18 |
| **Status** | Diimplementasikan (kode + tes); verifikasi terminal Windows oleh pemilik |

## 1. Tujuan
Pemilik tidak perlu menyiapkan CSV floating secara manual. Recorder EA menulis snapshot posisi/equity dari terminal MT5 ke berkas lokal, dan lab mengubahnya menjadi seri floating tanpa mengisi celah secara diam-diam.

## 2. Non-tujuan
- Tidak ada eksekusi order atau fungsi trading apa pun (D-36, D-50).
- Tidak menjamin data realtime saat terminal mati (celah dilaporkan, bukan ditambal).
- Verifikasi SPK-01/02/04/06 di terminal MT5 nyata bukan bagian otomatis repo ini (perintah: `mclab verify-windows`).

## 3. Model pengguna & cerita
- Sebagai pemilik, saya ingin mengompilasi EA di MetaEditor dengan satu skrip (`scripts/compile_ea.ps1`, opsi `-Install`) agar tidak menyalin berkas manual.
- Sebagai analis, saya ingin pipeline memakai `floating.mode=recorder` sehingga estimasi floating berasal dari snapshot EA, dan saya melihat laporan celah data.
- Sebagai pemilik, saya ingin snapshot untuk akun/simbol lain ditolak jelas agar tidak tercampur.

## 4. Requirement
| ID | Requirement | Berkas | Tes |
|---|---|---|---|
| FR-M4-01 | EA MQL5 read-only menulis snapshot satu tick, flush tiap baris, rotasi harian, header sesuai pembaca | `mt5/MCLabRecorder.mq5` | `tests/static/test_mql5.py` |
| FR-M4-02 | Kompilasi tanpa registry; `-Install` menyalin `.ex5` ke `MQL5/Experts` | `scripts/compile_ea.ps1` | `tests/static/test_mql5.py` |
| FR-M4-03 | Seri floating dari snapshot, bucket MTM harian, laporan celah | `src/mclab/core/floating_recorder.py` | `tests/core/test_floating_recorder.py` |
| FR-M4-04 | Rekonsiliasi estimasi vs aktual dengan ambang beku | `src/mclab/tools/reconcile.py` | `tests/tools/test_reconcile.py` |

## 5. Kriteria penerimaan
- Tidak ada fungsi trading di `mt5/` maupun `src/`; tes statis lulus.
- Snapshot tidak konsisten atau celah melebihi `floating.max_gap_days` terdeteksi dan dilaporkan.
- `mclab verify-windows` menghasilkan JSON + bukti; di Linux statusnya `NOT_AVAILABLE`/`NOT_DEMONSTRATED`, bukan PASS palsu.

## 6. Metrik keberhasilan
- Pemilik cukup menjalankan `scripts/compile_ea.ps1 -Install`, menempel EA, dan `floating.mode=recorder` bekerja tanpa edit manual.
- Rekonsiliasi memberi angka bias DD dengan ambang `floating.reconcile_abs_tol_pct` (beku v1, provisional).
