# PORTING.md — catatan perubahan golden terhadap Reference Kit

Sumber kebenaran: `reference/` (read-only). Aturan: PRD-00 §7.3.
Agen **boleh**: (a) mengganti baris `import` agar menunjuk ke `mclab.*`;
(b) membungkus isi skrip ke fungsi `test_*()`; (c) mengganti jalur fixture.
Agen **tidak boleh**: mengubah nilai `assert`, seed, toleransi, atau data fixture.
Satu-satunya pengecualian `assert`/pemanggilan: **GX-01**, **GX-02**, dan **GX-03** (lihat bawah).
Verifikasi otomatis: `tests/static/test_golden_diff.py` menjalankan
`scripts/diff_asserts.py` — hasilnya hanya boleh berisi GX-01, GX-02, dan GX-03.

## Status per berkas (S0)

| Berkas golden | Status S0 | Slice pembuka | Perubahan dari kit |
|---|---|---|---|
| `test_final.py` | disalin verbatim, di-ignore | S1-S2 | — |
| `test_schema.py` | disalin verbatim, di-ignore | S6 | — |
| `test_pipeline.py` | disalin verbatim, di-ignore | S7 | GX-01, GX-02 (saat dibuka) |
| `test_gate_v03.py` | disalin verbatim, di-ignore | S8 | — |
| `test_gate_v04.py` | disalin verbatim, di-ignore | S8 | — |
| `test_webui.py` | diporting, dibuka M2 | M2 | GX-03: skema repo 71 field; selector DOM UI baru |
| `test_addendum.py` | disalin verbatim, di-ignore | M6 | — |
| `test_addendum_params.py` | disalin verbatim, di-ignore | M6 | — |
| `test_addendum_power.py` | disalin verbatim, di-ignore | M6 | — |
| `pipeline.py`, `gate_consumer.py`, `snip_final.py`, `snip_addendum.py`, `webui_server.py` | disalin verbatim (dependensi impor golden) | per slice | — |
| `param_schema.json`, `param_schema_addendum.json`, `param_schema_merged_v04.json`, `config_sample.json`, `report_sample_v03.json`, `report_sample_v04.json`, `forecast_block_v04.json` | disalin verbatim (fixture) | per slice | — |

## Pengecualian disetujui (PRD-00 §7.3)

- **GX-01** — `test_pipeline.py`: `out["schema_version"] == "mc-report/0.3.0"` menjadi
  `"mc-report/0.4.0"` (produk M1 memancarkan report 0.4.0; kit memancarkan 0.3.0).
- **GX-02** — `test_pipeline.py`: `subprocess.run([sys.executable, "pipeline.py", ...])`
  menjadi `[sys.executable, "-m", "mclab", "run", ...]` (pipeline kini paket `mclab`).
- **GX-03** — `test_webui.py` (CR-2026-12-18-05, PRD-M2):
  - Sumber skema: `param_schema.json` kit (47 field, `mc-params/0.3.0`) menjadi
    `schemas/param_schema.json` repo (71 field, `mc-params/0.4.0`); `47 → 71`.
  - Selector level: `select_option("#level", ...)` menjadi klik segmen `[data-level="..."]`
    (`#level-seg` tiga tombol, UI/UX §5.5).
  - Selector kontrol: `[data-key="symbol"]`/`input[data-key=...]` menjadi `[data-control=...]`;
    `select[data-key="sizing.mode"]` menjadi dropdown kustom `[data-dd="sizing.mode"] .dd__btn`
    + klik `.dd__opt[data-value=...]`.
  - Import: `snip_final`/`webui_server` kit menjadi `mclab.config.validator`,
    `mclab.core.hashing`, `mclab.webui.server`.
  - Semua assert perilaku (403, `pattern`, 422, 409, RUNNING/DONE, SSE, journal
    DONE/FAILED + `config_hash`, `minimum 0.01`, `lot besar`, `#ok`, inactive lot,
    SIMULATING/DONE, journal `job-`, konsol bersih) tidak diubah.

## Log perubahan

- S0 (2026-12-17): salinan verbatim seluruh kit ke `tests/golden/`; semua berkas
  golden masuk `collect_ignore` di `conftest.py`. Belum ada perubahan impor,
  pembungkus, atau assert. Pembungkus fungsi `test_*()` dilakukan pada slice yang
  membuka masing-masing golden, dengan nilai assert tidak berubah.
- S2 (2026-12-17): blok ledger/bucket, balance, dan waktu server dipindah dari
  `test_final.py` ke `test_final_ledger.py`, `test_final_balance.py`, dan
  `test_final_servertime.py` (assert, seed, fixture tetap). `reference/test_final.py`
  tetap read-only; `diff_asserts.py` memeriksa berkas pecahan sebagai subsequence
  kit (hanya boleh menghilangkan baris).
- M2-S5 (2026-12-18): `test_webui.py` dibuka dan diporting dengan GX-03; skrip
  menghapus `_journal_test.jsonl` dan `_webui.png` sendiri setelah selesai.
