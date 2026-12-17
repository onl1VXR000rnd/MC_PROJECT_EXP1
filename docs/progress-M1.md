# Progress M1 — Mode L Lab Core

| Slice | Status | Commit | Catatan |
|---|---|---|---|
| S0 | selesai | `e4f0486` | Bootstrap: pyproject, requirements.lock (Python 3.13.18), scripts/check(.ps1), diff_asserts.py, kerangka mclab CLI, golden disalin verbatim ke tests/golden/ (semua di-ignore), tes statis AC-01/AC-02. scripts/check hijau (15 passed). |
| S1 | selesai | (lihat git log) | `core/drawdown.py`, `core/bootstrap.py`, `core/hashing.py` (FR-M1-03/04/05); `arch==9.0.0` masuk dependensi utama; 16 tes baru, scripts/check hijau (31 passed). |
| S2 | selesai | (lihat git log) | FR-M1-06..10: `data/contracts.py`, `data/connectors/file_import.py`, `data/ledger.py`, `data/balance.py`, `data/servertime.py`; golden `test_final_ledger/balance/servertime` dibuka; 20 tes baru, scripts/check hijau (54 passed). |
| S3 | selesai | (lihat git log) | FR-M1-11..12: `core/sizing.py`, `core/lots.py`; golden sizing/lot dibuka; scripts/check hijau (63 passed). |
| S4 | selesai | (lihat git log) | FR-M1-13..15: `core/edge.py`, `core/exposure.py`, `core/parallel.py`; golden edge dibuka; scripts/check hijau (76 passed). |
| S5 | selesai | (lihat git log) | FR-M1-16: `core/floating.py`; golden `test_final_floating` dibuka; `scripts/check` hijau (80 passed). |
| S6 | belum | | |
| S7 | belum | | |
| S8 | belum | | |
| S9 | belum | | |

## CR disetujui
- **CR-2026-12-17-01 — `.gitignore` minimal (disetujui pemilik).** Repo privat/lokal, hanya diakses pemilik dan agen. `.gitignore` hanya mengecualikan cache/tool (`.venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.ruff_cache/`); `data/`, `runs/`, dan `.env` tidak dikecualikan. Aturan "jangan commit data/runs/.env" di AGENTS.md §3 dan AC-01.4 PRD-M1 direvisi mengikuti keputusan ini.

## Lingkungan
- Python 3.13.18 via `uv` di `.venv/` (system Python 3.11.2 tidak dipakai).
- Jalankan: `PATH="$PWD/.venv/bin:$PATH" scripts/check`.

## Catatan verifikasi pemilik (butuh mesin pemilik)
- `scripts/check.ps1` di Windows (SPK-02, SPK-08) belum dieksekusi.
