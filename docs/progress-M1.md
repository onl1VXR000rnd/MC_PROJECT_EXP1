# Progress M1 — Mode L Lab Core

| Slice | Status | Commit | Catatan |
|---|---|---|---|
| S0 | selesai | `e4f0486` | Bootstrap: pyproject, requirements.lock (Python 3.13.18), scripts/check(.ps1), diff_asserts.py, kerangka mclab CLI, golden disalin verbatim ke tests/golden/ (semua di-ignore), tes statis AC-01/AC-02. scripts/check hijau (15 passed). |
| S1 | selesai | (lihat git log) | `core/drawdown.py`, `core/bootstrap.py`, `core/hashing.py` (FR-M1-03/04/05); `arch==9.0.0` masuk dependensi utama; 16 tes baru, scripts/check hijau (31 passed). |
| S2 | selesai | (lihat git log) | FR-M1-06..10: `data/contracts.py`, `data/connectors/file_import.py`, `data/ledger.py`, `data/balance.py`, `data/servertime.py`; golden `test_final_ledger/balance/servertime` dibuka; 20 tes baru, scripts/check hijau (54 passed). |
| S3 | selesai | (lihat git log) | FR-M1-11..12: `core/sizing.py`, `core/lots.py`; golden sizing/lot dibuka; scripts/check hijau (63 passed). |
| S4 | selesai | (lihat git log) | FR-M1-13..15: `core/edge.py`, `core/exposure.py`, `core/parallel.py`; golden edge dibuka; scripts/check hijau (76 passed). |
| S5 | selesai | (lihat git log) | FR-M1-16: `core/floating.py`; golden `test_final_floating` dibuka; `scripts/check` hijau (80 passed). |
| S6 | selesai | `56ab051` | FR-M1-17: `schemas/param_schema.json` gabungan v0.4.0 (71 parameter, 10 aturan), `schemas/report_required_keys.json`, `config/validator.py`; golden `test_schema` dibuka; scripts/check hijau. |
| S7 | selesai | (commit ini) | FR-M1-18..22: `report/writer.py` (to_jsonable, write_report multi-baris, validate_report_structure, blueprint_hashes, provenance), `report/journal.py` (Telemetry, JobJournal JSONL), `pipeline.py` Mode L end-to-end + `data/servertime.py::server_time_metadata` (auto tidak menebak, OI-20), CLI penuh `run`/`validate-config`; golden `test_pipeline` dibuka dengan GX-01 (import -> mclab.*) dan GX-02 (schema_version 0.3.0 -> 0.4.0, terdaftar di scripts/diff_asserts.py); conftest golden men-chdir ke folder golden saat koleksi (kit membuka file relatif); 43 tes baru. |
| S8 | selesai | (commit ini) | FR-M1-23/24: `gate/v03.py` (izin risiko, port gate_consumer) dan `gate/v04.py` (LONG/SHORT/WAIT, port snip_addendum, RULES_F dibekukan); CLI `gate --rules v0.3|v0.4`; tes gate 21 kasus. |
| S9 | selesai | (commit ini) | FR-M1-25/26: `tools/bench.py` (ledger sintetis, 1/2/3 worker, determinism_ok, machine spec, runs/bench-*.json tanpa ambang E-12), CLI `bench --quick`; closure M1: seluruh FR-M1-01..26 terimplementasi, 8 file golden M1 terbuka, M2/M6 tetap di-ignore; cek statis `test_mclab_missing_subcommands_fail_loudly` disesuaikan dari asumsi skeleton S0 (pola S6). |

## CR disetujui
- **CR-2026-12-17-01 — `.gitignore` minimal (disetujui pemilik).** Repo privat/lokal, hanya diakses pemilik dan agen. `.gitignore` hanya mengecualikan cache/tool (`.venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.ruff_cache/`); `data/`, `runs/`, dan `.env` tidak dikecualikan. Aturan "jangan commit data/runs/.env" di AGENTS.md §3 dan AC-01.4 PRD-M1 direvisi mengikuti keputusan ini.
- **CR-2026-12-18-01 — GX-01/GX-02 pada golden `test_pipeline` (sudah diatur PRD, dicatat eksekusinya).** `tests/golden/pipeline.py` kini mengimpor `mclab.*` (GX-01, PORTING.md §a) dan GX-02 memetakan `assert out["schema_version"] == "mc-report/0.3.0"` ke `mc-report/0.4.0`; `scripts/diff_asserts.py` melaporkan tepat dua pengecualian tersebut (AC-02.2).
- **CR-2026-12-18-02 — Cek statis era-skeleton disesuaikan (pola S6).** `tests/static/test_repo.py::test_mclab_missing_subcommands_fail_loudly` tidak lagi mengasumsikan `bench` gagal "not implemented yet"; kini memverifikasi pemanggilan yang rusak (`--paths not-a-number`) gagal keras dengan returncode != 0. Penyebab: FR-M1-25 mewajibkan `bench` berfungsi di S9.

## Lingkungan
- Python 3.13.18 via `uv` di `.venv/` (system Python 3.11.2 tidak dipakai).
- Jalankan: `PATH="$PWD/.venv/bin:$PATH" scripts/check`.

## Catatan verifikasi pemilik (butuh mesin pemilik)
- `scripts/check.ps1` di Windows (SPK-02, SPK-08) belum dieksekusi.

## Closure M1 (S9, FR-M1-26)
- **FR-M1-01..26: semua terimplementasi**; jalur data -> ledger -> sizing -> blok waktu -> edge -> k* -> report 0.4.0 -> gerbang v0.3/v0.4 -> CLI run/validate-config/gate/bench -> journal.
- **Golden M1:** `test_final*`, `test_schema`, `test_pipeline`, `test_gate_v03`, `test_gate_v04` terbuka; tersisa di `collect_ignore` hanya golden M2 (`test_webui`) dan M6 (`test_addendum*`) sesuai PRD-M1 FR-M1-02.
- **GX:** `scripts/diff_asserts.py` berhenti bersih dengan tepat GX-01 dan GX-02.
- **Determinisme:** run identik untuk seed sama; `mclab bench` memverifikasi `determinism_ok` lintas 1/2/3 worker (AC-25.3).
- **WebUI, Mode F, coverage test E-15/OI-19 kalibrasi:** di luar M1 (M2/M5/M6).
- **Yang masih butuh pemilik:** eksekusi `scripts/check.ps1` di Windows; data MT5 nyata untuk uji end-to-end `mclab run` di luar fixture sintetis.
