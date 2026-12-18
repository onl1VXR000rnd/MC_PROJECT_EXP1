# PRD-M6 — Mode F (Ramalan Arah yang Harus Membuktikan Diri)

| Item | Isi |
|---|---|
| **Versi** | 1.0.0 |
| **Tanggal** | 2026-12-18 |
| **Status** | Diimplementasikan (F1–F5); status klaim ditentukan bukti, bukan fitur |

## 1. Tujuan
Menyediakan jalur Mode F yang lengkap secara kode: audit arah EA (F1), ramalan kipas probabilistik (F2), model biaya + EV setup (F3), shadow forward ledger (F4–F5), dan mesin status yang menolak klaim tanpa bukti.

## 2. Non-tujuan
- Tidak ada klaim akurasi/edge di kode, UI, laporan, atau dokumen.
- Bukan sinyal eksekusi: `usage_scope.not_for` tetap memuat `order_execution`.
- F1 hanya menganalisis EA/magic yang ada di riwayat yang diberikan pemilik.

## 3. Cerita pengguna
- Sebagai pemilik, saya menjalankan `mclab ea-audit --deals ... --bars ... --magic ...` dan mendapat audit arah + fan forecast + evidence, dengan status jujur `INSUFFICIENT_DATA`/`NOT_DEMONSTRATED` bila data kurang.
- Sebagai pemilik, saya mencatat prediksi ke shadow ledger (`mclab shadow --append`) lalu mengevaluasinya (`--evaluate`) setelah realisasi.
- Sebagai pemilik, saya melihat `mclab forecast-status` merangkum klaim dari bukti.

## 4. Requirement
| ID | Requirement | Berkas | Tes |
|---|---|---|---|
| FR-M6-01 | Skor probabilistik, kalibrasi, FDR, n_required (setara golden) | `src/mclab/forecast/metrics.py` | `tests/forecast/test_forecast.py` |
| FR-M6-02 | F1 audit arah EA dua null | `src/mclab/forecast/audit.py` | idem |
| FR-M6-03 | Walk-forward purge/embargo + EV setup dengan stres biaya | `src/mclab/forecast/walkforward.py` | idem |
| FR-M6-04 | F2 fan forecast deterministik | `src/mclab/forecast/fan.py` | idem |
| FR-M6-05 | F3 model biaya round-turn dengan stres 1.5x | `src/mclab/forecast/cost.py` | idem |
| FR-M6-06 | F4–F5 shadow ledger JSONL | `src/mclab/forecast/shadow.py` | idem |
| FR-M6-07 | Mesin status klaim memakai ambang beku | `src/mclab/forecast/status.py` | idem |

## 5. Kriteria penerimaan
- Nilai fungsi inti sama dengan kontrak golden `tests/golden/snip_addendum.py` (diuji langsung).
- `forecast.enabled=true` pada pipeline mengisi blok `forecast` dengan status `OK`/`DEGRADED`/`NOT_AVAILABLE` yang sesuai enum laporan.
- Tidak ada jalur kode yang menghasilkan `DEMONSTRATED` tanpa `n_eff` cukup, BSS CI di atas 0, kalibrasi dalam rentang, dan signifikansi FDR.

## 6. Metrik keberhasilan
- Setiap klaim yang dilaporkan dapat ditelusuri ke bukti JSON (input, seed, git sha, status).
- Shadow forward mencapai `forward_n_min=100` (beku v1) sebelum status `DEMONSTRATED`/`REVOKED` dapat keluar.
