# CR-2026-12-18 — Pembekuan Ambang v1

| Item | Isi |
|---|---|
| **Status** | Disetujui pemilik lewat VETO V-01 (PRD-Final Scope Plan, 2026-12-18) |
| **Berkas beku** | `thresholds/frozen-v1.json` |
| **Hash** | `sha256:a2c7df4fedef531a1bd7a08410fa343b6d285ce732938ccb9c33bfac04acdee5` |
| **Tanggal beku** | `2026-12-18T00:00:00Z` |
| **Valid sampai** | `2027-12-31` (setelah itu loader menolak sampai pembekuan ulang) |

## Isi yang dibekukan
- `gate_v03` — aturan risiko gerbang v0.3 (sama dengan `src/mclab/gate/v03.py::RULES`).
- `gate_v04` — aturan lapis arah gerbang v0.4 (sama dengan `src/mclab/gate/v04.py::RULES_F`).
- `skill` — ambang status klaim arah (sama dengan `SKILL_THR` golden A01).
- `sizing` — ambang diagnostik sizing (`SIZING_THR`).
- `data_sufficiency`, `floating`, `validation`, `experiment` — angka provisional untuk OI-19/OI-25/validasi/fase; wajib dikalibrasi ulang setelah data nyata tersedia (naik ke `frozen-v2` lewat `mclab freeze-thresholds --new-version`, bukan edit langsung).

## Mekanisme penegakan
- `mclab gate` memuat `thresholds/frozen-v1.json`; hash tidak cocok, field hilang, atau kedaluwarsa -> gagal keras.
- `freeze-thresholds` menolak menimpa berkas beku yang sudah ada tanpa `--new-version`; versi baru menampilkan diff nilai.
- `tests/thresholds/test_thresholds.py` menguji penolakan hash palsu, berkas kedaluwarsa, provisional tanpa flag, dan pembekuan ulang berversi.

## Prosedur perubahan ambang
1. Ubah `thresholds/proposal-v1.json` (atau salinan baru).
2. `mclab freeze-thresholds --dry-run` untuk melihat diff.
3. `mclab freeze-thresholds --new-version` untuk menulis `frozen-vN+1.json`; catat alasan di CR baru.
