# Progress Finalisasi M3–M6 (W0–W6)

Tanggal: 2026-12-18. Dasar: `docs/prd/PRD-Final Scope Plan.md` v1.0.0 (disetujui pemilik).

## Status per gelombang
| Gelombang | Isi | Status kode | Tes | Catatan |
|---|---|---|---|---|
| W0 | `thresholds/` (hash + kedaluwarsa + freeze berversi), `evidence/`, `mclab init-config` | selesai | `tests/thresholds`, `tests/evidence`, `tests/config/test_autofill.py` | `thresholds/frozen-v1.json` hash `sha256:a2c7df…acdee5` |
| W1 | `mclab verify-windows`, `mclab audit-mt5`, `mclab reconcile` | selesai | `tests/tools/` | Tanpa MT5 nyata -> `NOT_AVAILABLE`/`NOT_DEMONSTRATED` (jujur) |
| W2 | `mt5/MCLabRecorder.mq5`, `scripts/compile_ea.ps1`, `core/floating_recorder.py`, `floating.mode="recorder"` di pipeline Mode L | selesai | `tests/static/test_mql5.py`, `tests/core/test_floating_recorder.py`, `tests/core/test_pipeline_recorder.py` | Kompilasi & SPK di Windows: milik pemilik |
| W3 | `core/generators.py`, `core/volmodels.py`, `core/tails.py`, `pipeline_price.py` (`engine.mode="price"`) | selesai | `tests/core/test_generators.py`, `test_volmodels.py`, `test_tails.py`, `test_pipeline_price.py` | Laporan lolos validator `mc-report/0.4.0` |
| W4 | `validation/` V1–V6 + `mclab suite` | selesai | `tests/validation/test_validation.py` | Bukti `.evidence.json` |
| W5 | `experiments/` katalog E-01..E-21 + `mclab experiment`, `mclab run-phase` | selesai | `tests/validation/test_validation.py` | E sintetis otomatis; E data nyata `NOT_DEMONSTRATED` |
| W6 | `forecast/` F1–F5 + `mclab ea-audit`, `shadow`, `forecast-status`; `forecast.enabled` di pipeline; panel Forecast WebUI (drift label, skill, EV/setup, horizon) + 5 preset strategi di header WebUI | selesai | `tests/forecast/test_forecast.py`, `tests/webui/`, `tests/core/test_pipeline_price.py` | Nilai inti diuji sama dengan golden A01; WebUI tetap 5 berkas & 71 field |

## Yang menunggu pemilik (PC Windows + data nyata)
- Kompilasi `mt5/MCLabRecorder.mq5` di MetaEditor (`scripts/compile_ea.ps1 -Install`) dan pemasangan EA di chart XAUUSD.
- Verifikasi SPK-01/02/04/06 + audit E-15 di terminal MT5: `mclab verify-windows`, `mclab audit-mt5`.
- Eksperimen data nyata: `mclab run-phase 1..4 --real-data`; kalibrasi ambang ke `frozen-v2`.
- F4–F5 shadow forward butuh waktu kalender nyata; status sah bisa `INSUFFICIENT_DATA`/`NOT_DEMONSTRATED`.

## Selesai pada putaran ini (kode + tes)
- Panel Forecast M6 di WebUI (`#forecast`) menampilkan status, label drift, status/alasan skill, p_up/p_ref, EV per setup (LONG/SHORT), dan baris horizon; teks saja, tetap 5 berkas.
- `floating.mode="recorder"` tersambung ke pipeline Mode L: snapshot Recorder EA dimuat otomatis (`source.wants_recorder`), bucket MTM harian, celah dilaporkan (`floating_recorder_gap_days_exceeded`), dan blok `ledger.floating_pnl` berlabel `RECORDED`; tanpa snapshot gagal keras.
- 5 preset strategi di header WebUI (ledger lot tetap, ledger as-traded, ledger recorder, harga FHS-GARCH-t, harga + forecast) mengisi seluruh 71 parameter sekaligus; nilai preset berasal dari skema di server.
