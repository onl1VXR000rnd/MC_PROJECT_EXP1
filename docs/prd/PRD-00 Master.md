# Monte Carlo Lab — PRD-00 Master (untuk agentic coding)

| Field | Nilai |
|---|---|
| Dokumen | `MonteCarlo_PRD-00 Master.md` |
| Versi | **PRD-00 v1.0.0** |
| Tanggal | 2026-12-09 |
| Status | **Draf v1.0.0 untuk koreksi pemilik.** Rencana dan arahnya disetujui pemilik pada 2026-12-09; isi dokumen belum ditinjau pemilik. Berlaku untuk semua milestone; setiap milestone punya PRD sendiri (`PRD-Mx`) |
| Dasar | `MonteCarlo_Architecture_Blueprints (FINAL).md` **v1.1.0** · `MonteCarlo_Architecture_Blueprints - Addendum A01 (Mode F).md` **v1.0.0** |
| SHA-256 dokumen dasar | FINAL v1.1.0: `a4fd9e621aa0751706bfa137489e3a1affb9118a581d7e132ac9140e2ae0942c` · Addendum A01 v1.0.0: `bb07a3c52c6b89b52e1e4977de4e00b15f47d3f425f852380caf1a8ce8bddafb` (dipakai AC-01.3 di PRD-M1) |
| Pembaca | Coding agent (pelaksana), pemilik proyek (pemberi persetujuan), Claude (arsitek dan peninjau di percakapan ini) |
| Pendamping | `PRD-M1 Lab Core.md` (lengkap) · `PRD-M2-M6 Outlines.md` (kerangka) · `AGENTS.md` · `mclab_reference_kit.zip` |
| Bahasa | Indonesia; identifier, field, kode alasan, dan perintah CLI dalam Inggris |

> **Catatan kejujuran.** Baca sebelum memakai dokumen ini.
> 1. PRD ini **menerjemahkan** desain yang sudah dikunci menjadi pekerjaan yang bisa dikerjakan agen. Ia **tidak membuktikan** apa pun tentang edge, akurasi, atau kegunaan di data nyata; itu tugas eksperimen (FINAL 19, Addendum A10).
> 2. Setiap requirement ditandai **K** (ada kode referensi yang sudah **dijalankan** pada data sintetis) atau **S** (hanya spesifikasi, **belum ada kode teruji**). Requirement **S** lebih berisiko; agen harus melaporkan bila terpaksa menebak.
> 3. Hal yang **belum pernah diuji** (ekstraksi MT5, `spawn` multiproses di Windows, kompilasi Recorder EA, auto-detect offset server, estimasi floating vs equity nyata, WebUI di peramban sungguhan) **bukan requirement pasti**. Itu **spike** (SPK-xx, §11) dengan kriteria lulus/gagal; kegagalan spike adalah hasil sah, bukan alasan mengarang.
> 4. Semua angka ambang bertanda 🟦 di FINAL/Addendum tetap **belum ditetapkan**. PRD tidak menetapkannya.
> 5. Tes referensi (Reference Kit) membuktikan kode referensi **benar secara mekanisme pada data sintetis**. Lolos kit ≠ sistem terbukti berguna.
> 6. Ukuran pekerjaan dinyatakan dalam **irisan (slice)** dan ukuran relatif (S/M/L), **bukan** estimasi waktu.

---

## Daftar Isi

1. Visi, Tujuan, dan Non-Goal
2. Cara Memakai Dokumen dan Aturan Prioritas
3. Keputusan yang Tidak Boleh Diubah Agen
4. Arsitektur Ringkas, Tech Stack, dan Lingkungan
5. Struktur Repositori dan Peta Modul
6. Standar Kode (OOP Hibrid)
7. Standar Pengujian dan Reference Kit
8. Persyaratan Non-Fungsional Global (NFR)
9. Peta Milestone
10. Alur Kerja Agen dan Serah-Terima
11. Daftar Spike (hal yang belum teruji)
12. Traceability, Skema ID, dan Change Request
13. Input dari Pemilik Proyek
14. Risiko Khusus Pengembangan Agentik
15. Changelog
- Lampiran A: `AGENTS.md`

---

## 1. Visi, Tujuan, dan Non-Goal

**Visi.** Sebuah lab Python yang menjawab dengan **jujur dan terkalibrasi**: *berapa lot maksimum agar P(drawdown > X%) ≤ α* untuk satu simbol berdasarkan riwayat deal MT5 pemilik proyek, dan kelak *apakah ada bukti arah yang lebih baik dari baseline*. Jika R&D berhasil, mesin dapat dipasang ke proyek utama (di luar lingkup).

**Dua lapis (FINAL v1.1.0 dan Addendum A01).**

| Lapis | Pertanyaan | Milestone |
|---|---|---|
| 1. Risk layer | `k*`, `lot*`, P(DD > X%), peluang ruin, deteksi sizing, gerbang izin risiko | **M1** (inti), M2–M5 |
| 2. Forecast layer / Mode F | Probabilitas arah terkalibrasi, audit arah EA, EV per setup, gerbang LONG/SHORT/WAIT | slot di **M1**, isi di **M6** |

**Tiga ekosistem (FINAL 8.0, D-35).** E1 Lab Core (engine headless + CLI) · E2 Data Connector (`file_import`, `mt5_api`, Recorder EA) · E3 WebUI (panel kontrol vanilla). Kontrak antar-ekosistem berupa **berkas** (`config.json`, `report.json`).

**Tujuan PRD-00.** Menjadi pegangan tunggal agar banyak sesi agen, dalam banyak milestone, membangun sistem yang sama tanpa saling bertentangan dan tanpa menyimpang dari desain.

**Non-goal (seluruh seri PRD):**

| Non-goal | Alasan |
|---|---|
| Integrasi ke TradingOS atau sistem lain | D-03: R&D murni |
| Pengiriman order, koneksi ke EA | D-36, D-50 |
| Chart, library UI, framework JS | D-37 |
| Multi-simbol dalam satu run | D-20 |
| Klaim bahwa sistem "meramal pasar" | D-06, D-44 |
| Optimasi atau penyetelan EA | P10 |
| GPU, cloud, basis data server | D-17; kebutuhan belum ada |

---

## 2. Cara Memakai Dokumen dan Aturan Prioritas

### 2.1 Urutan baca untuk agen
1. `AGENTS.md` (Lampiran A)
2. PRD-00 (dokumen ini)
3. PRD milestone aktif
4. Bagian FINAL/Addendum yang dirujuk requirement yang sedang dikerjakan

### 2.2 Aturan prioritas

| Soal | Yang menang |
|---|---|
| Desain, metodologi, kontrak data, angka, status keputusan | **Addendum A01 > FINAL v1.1.0** (Addendum A1.1) |
| Proses kerja, struktur repo, standar kode, urutan pekerjaan | **PRD** |
| Detail yang tidak diatur dokumen mana pun | Putuskan yang paling sederhana, **catat** di laporan slice, jangan diam-diam |
| PRD bertentangan dengan FINAL/Addendum soal desain | **Berhenti dan laporkan** (CR, §12.3); jangan pilih sendiri |

### 2.3 Rujukan
- `FINAL x.y` = bagian di `MonteCarlo_Architecture_Blueprints (FINAL).md`.
- `A01 Ax.y` = bagian di Addendum A01.
- `PRD-00 §n` = bagian dokumen ini.
- `D-xx`, `OI-xx`, `E-xx`, `V-xx` = keputusan, open item, eksperimen, validasi dokumen desain.

---

## 3. Keputusan yang Tidak Boleh Diubah Agen

Tabel ini rangkuman; teks lengkap di FINAL 2.1/2.1b dan Addendum A2. Mengubah salah satunya = **CR dengan persetujuan pemilik** (§12.3).

| ID | Aturan yang mengikat agen |
|---|---|
| D-03 | Murni R&D; tidak ada integrasi ke sistem lain |
| D-06, D-44 | Target = kalibrasi dan kejujuran ketidakpastian; tidak ada klaim ramalan "akurat" |
| D-07, D-20 | Satu simbol per run; keluaran utama = batas eksposur `k*`/`lot*` dengan probabilitas drawdown |
| D-09, D-34 | Ledger sintetis = asumsi (`data_origin = synthetic`), tidak dicampur dengan nyata; `account_mode` demo/live terpisah; demo harus berjalan 100% |
| D-10, D-38 | Puncak drawdown **termasuk modal awal**; satuan horizon default = **hari** (blok waktu) |
| D-11, D-24 | Report **multi-baris dan tanpa teks PASS/WAIT/LONG/SHORT**; keputusan hanya di skrip gerbang terpisah |
| D-15, P14 | Ambang validasi dan gerbang **dibekukan** (hash dan tanggal); tidak digeser setelah melihat hasil |
| D-19 | Resampling default = blok waktu; per-trade hanya mode pembanding |
| D-22 | Posisi dirakit per `position_id`; P&L bersih = profit + komisi + swap (+ fee) |
| D-25..D-28, D-30 | FIX/DYNAMIC LOT per `strategy_id`; lot manual min 0,01 **tanpa maksimum**; `k*` per kebijakan edge + `edge_dependence` |
| D-29 | Kebijakan edge `retain` / `shrink` (default) / `shrink_point` / `zero` / `custom`; shrinkage **satu arah** |
| D-31, D-32 | Operasi balance dikeluarkan dari P&L; zona waktu server auto-detect + override; bucket menurut hari server |
| D-35, D-36 | Tiga ekosistem; lab **tidak pernah** terhubung ke EA pihak ketiga atau mengirim order |
| D-37, D-57 | WebUI vanilla, server stdlib, tanpa chart dan tanpa library; boleh tema gelap modern |
| D-43, D-45, D-46 | Dua lapis; drift nol = baseline; setiap ramalan berlabel `drift_source` |
| D-50 | Gerbang v0.4: arah hanya bila skill `DEMONSTRATED` dan lapis risiko PASS; **lapis arah tidak pernah melonggarkan lapis risiko**; lab tidak kirim order |
| D-54 | Mode F dibangun **setelah** risk engine; M1 hanya menyediakan slot |
| D-56 | OOP hibrid (§6) |
| D-58 | PRD per milestone; tidak ada pekerjaan di luar milestone aktif |
| P20 | **Satu skema parameter** menjadi sumber form, validator, dan config |

**Berkas yang tidak boleh disentuh:** `docs/blueprint/*`, DRAFT 01/02, golden tests (kecuali pemindahan bentuk, lihat §7.3).

---

## 4. Arsitektur Ringkas, Tech Stack, dan Lingkungan

### 4.1 Alur data

```mermaid
flowchart LR
    subgraph E2["E2 Data Connector (hanya membaca)"]
        FI["file_import (M1)"]
        MT["mt5_api (M3)"]
        RE["recorder_ea (M4)"]
    end
    subgraph E1["E1 Lab Core"]
        LG["ledger, sizing, balance, waktu server"] --> EX["edge, exposure, k*, nested loop"] --> RP["report 0.4.0"]
        RP --> GT["gate v0.3 / v0.4 (skrip terpisah)"]
    end
    subgraph E3["E3 WebUI (M2)"]
        FM["form dari skema tunggal"]
        TL["telemetry, journal, ringkasan teks"]
    end
    FI --> LG
    MT --> LG
    RE --> LG
    FM -- "config.json" --> E1
    E1 -- "report.json, telemetry" --> TL
```

### 4.2 Tech stack (versi **yang sudah diuji**)

| Komponen | Versi diuji | Catatan |
|---|---|---|
| Python | **3.13** (3.13.18) | `requires-python = ">=3.13"` di M1; kecocokan paket MT5 dengan versi lain = SPK-06 |
| numpy | 2.5.3 | |
| scipy | 1.18.1 | |
| pandas | 3.0.5 | |
| arch | 9.0.0 | dipakai Mode P (M5); boleh dipasang di M1 sebagai dependensi opsional |
| pytest | 9.1.1 | |
| ruff | versi terbaru saat setup | lint + format; **belum diuji** di proyek ini (standar umum) |
| Playwright (opsional) | — | hanya untuk uji WebUI M2 |
| MetaTrader5 (paket) | **belum diuji** | M3; SPK-06 |
| pyarrow (Parquet) | **tidak dipakai di M1** | CSV saja; Parquet butuh CR |

**Aturan dependensi:** hanya yang tertulis di tabel di atas. Menambah dependensi = CR. Versi tepat dikunci di `requirements.lock` dan dicatat ke `provenance` report.

### 4.3 Lingkungan target
- **Perangkat pemilik:** Intel i3-10105 (4C/8T), RAM 16 GB, RTX 2060 (tidak dipakai), Windows (MT5). Worker multiproses awal = 3 (FINAL 18.1).
- **Lab Core** harus berjalan di Linux **dan** Windows (CI Linux; verifikasi Windows lewat SPK-02).
- **Konektor `mt5_api`** hanya Windows (terminal MT5 lokal).
- **WebUI:** Chrome/Edge terbaru; diuji di Chromium headless (Linux) dan peramban sungguhan (SPK-07).
- **Tanpa jaringan keluar** dari core dan WebUI (NFR-06).

---

## 5. Struktur Repositori dan Peta Modul

### 5.1 Pohon repo

```
mclab/
├─ AGENTS.md
├─ README.md
├─ pyproject.toml
├─ requirements.lock
├─ .gitignore                  # data/, runs/, *.csv deal/bar nyata, .env
├─ scripts/
│  ├─ check                    # ruff check + ruff format --check + pytest -q
│  └─ check.ps1                # padanan Windows
├─ schemas/
│  ├─ param_schema.json        # SUMBER TUNGGAL parameter (mc-params/0.4.0)
│  └─ report_required_keys.json
├─ src/mclab/
│  ├─ __init__.py
│  ├─ core/                    # fungsi murni: drawdown, bootstrap, edge, exposure, sizing, lots, floating, hashing
│  ├─ data/                    # kontrak E2, connectors/, ledger, balance, servertime
│  ├─ config/                  # skema, validator
│  ├─ report/                  # writer, struktur, ringkasan teks, journal
│  ├─ gate/                    # v03.py, v04.py (skrip konsumen; tidak diimpor oleh core)
│  ├─ pipeline.py              # orkestrasi Mode L (S0b..S8)
│  ├─ cli.py                   # entry point `mclab`
│  ├─ webui/                   # M2 (server.py, static/)
│  └─ forecast/                # M6 (kosong di M1)
├─ recorder/                   # M4: Recorder EA (MQL5), pasif
├─ reference/                  # isi Reference Kit (READ-ONLY, bukan paket, dikecualikan dari ruff)
├─ tests/
│  ├─ golden/                  # dari Reference Kit (§7.3)
│  └─ ...                      # tes baru per slice
└─ docs/
   ├─ blueprint/               # FINAL, Addendum A01 (READ-ONLY) + SHA256SUMS
   └─ prd/                     # PRD-00, PRD-M1, outline
```

**Nama paket tetap `mclab`** (FINAL 17.29 memakai `from mclab.core import *`). **Ekstensi:** kode `.py`, konfigurasi dan laporan `.json`, jurnal `.jsonl`, array mentah `.npy` (`float32`), dokumen `.md`, MQL5 `.mq5`.

### 5.2 Peta kode referensi → modul

Kode referensi ada di FINAL 17.x dan Addendum A9, serta di Reference Kit (`snip_final.py` monolit). Agen **memecahnya** ke modul berikut **tanpa mengubah perilaku**.

| Modul target | Fungsi / objek (dari `snip_final.py` kecuali disebut) | Bagian rujukan |
|---|---|---|
| `core/drawdown.py` | `max_drawdown_pct`, `max_drawdown_abs` | FINAL 17.2 |
| `core/bootstrap.py` | `stationary_bootstrap_paths`, `prob_with_ci`, `auto_block_length`, `block_length_sensitivity` | 17.3, 17.7, 17.15 |
| `core/hashing.py`, `report/writer.py` | `config_hash`, `to_jsonable`, `write_report` | 17.14, 17.19 |
| `data/ledger.py` | `assemble_positions`, `overlap_diagnostics`, `bucket_pnl`, `sufficiency_tier`, `homogeneity_diagnostics` | 17.13, 17.14 |
| `data/balance.py` | `balance_operations`, `suggest_reference_capital` | 17.23 |
| `data/servertime.py` | `detect_server_offset_hours`, `server_to_utc` | 17.24 |
| `core/sizing.py` | `SIZING_THR`, `classify_sizing`, `sizing_diagnostics`, `sizing_mismatch` | 17.20 |
| `core/lots.py` | `LOT_MIN`, `floor_to_step`, `k_to_lot`, `lot_to_k`, `validate_lot` | 17.22 |
| `core/edge.py` | `EDGE_POLICIES`, `edge_stats`, `edge_target_mean`, `apply_edge_policy`, `exposure_limits_by_policy`, `edge_dependence` | 17.21 |
| `core/exposure.py` | `simulate_cum_pnl`, `exposure_curve`, `solve_exposure_limit` | 17.16 |
| `core/parallel.py` | `draw_task`, `run_nested_parallel`, `batch_means_ci` | 17.17 |
| `core/floating.py` | `floating_series`, `mtm_bucket`, `simulate_cum_mtm` | 17.25 |
| `config/validator.py` | `_get`, `_set`, `_leaves`, `_test`, `_is_num`, `_type_ok`, `validate_config` | 17.26 |
| `pipeline.py`, `cli.py` | dari `pipeline.py` kit: `load_deals_csv`, `load_bars_csv`, `run_ledger_pipeline`, `report_text_summary`, `main` | 17.29 |
| `gate/v03.py` | `RULES`, `evaluate_gate` (`gate_consumer.py`) | FINAL 15.3 |
| `gate/v04.py` | `RULES_F`, `evaluate_gate_v04` | A01 A9.7 |
| `webui/server.py` (M2) | `make_server` (`webui_server.py`) | 17.27 |
| `core/volmodels.py` (M5) | `VOL_SPECS`, `fit_vol_model`, `fhs_paths_arch` | 17.18 |
| `forecast/*` (M6) | seluruh `snip_addendum.py` selain gerbang | A01 A9.1–A9.6 |

**Aturan impor:** `core/` tidak mengimpor `data/`, `report/`, `gate/`, `webui/`, atau `cli`. `gate/` tidak mengimpor `core/` selain konstanta yang dibutuhkan; ia membaca **berkas report**, bukan objek memori (D-24). `webui/` tidak berisi logika simulasi (FINAL 8.0 aturan 1).

---

## 6. Standar Kode (OOP Hibrid, D-56)

| Elemen | Bentuk |
|---|---|
| **Data** (`Deals`, `Bars`, `AccountInfo`, `SymbolSpec`, `ServerClock`, hasil ledger) | `@dataclass(frozen=True)` atau `pandas.DataFrame` dengan kolom terdokumentasi di kontrak (FINAL 7.17) |
| **Komputasi** | **Fungsi murni** (tanpa I/O, tanpa keadaan global); mudah diuji tanpa mock |
| **Antarmuka** | `typing.Protocol` **hanya** untuk `Connector`, `Generator`, `EdgePolicy`, `SignalSource` |
| **Tidak boleh** | Pewarisan berlapis; kelas "Manager/Factory/Service" tanpa kebutuhan; singleton; keadaan global yang dapat diubah |
| **Tipe** | Anotasi tipe pada seluruh fungsi publik |
| **Dokumentasi** | Docstring ringkas pada fungsi publik: apa, satuan, rujukan bagian FINAL/Addendum |
| **Lint/format** | `ruff check` dan `ruff format`; panjang baris 100 |
| **Pesan untuk pengguna** | Bahasa Indonesia (label, peringatan); **kode mesin** (`reasons`, `flags`, kunci JSON) Inggris `snake_case` |
| **Error** | Pagar keras = exception jelas (mis. lot < 0,01); peringatan = daftar `warnings` di hasil, **bukan** exception (FINAL 16.6) |

**Kerangka antarmuka konektor** (kontrak E2 → E1, FINAL 7.17). Ini **kerangka, bukan kode teruji**; isi tipe kembalian mengikuti tabel kontrak 7.17.

```python
from typing import Protocol, runtime_checkable

import pandas as pd


@runtime_checkable
class Connector(Protocol):
    """Sumber data E2. HANYA membaca (D-36): tidak ada metode yang mengirim order."""

    name: str

    def deals(self, symbol: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame: ...

    def bars(self, symbol: str, timeframe: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame: ...

    def account_info(self) -> dict: ...

    def symbol_spec(self, symbol: str) -> dict: ...

    def server_clock(self) -> dict: ...
```


---

## 7. Standar Pengujian dan Reference Kit

### 7.1 Tingkat uji

| Tingkat | Isi | Contoh |
|---|---|---|
| **Unit / invarian** | Fungsi murni dengan jawaban yang dihitung tangan atau sifat matematis | Drawdown `[100,120,90,110]` = 25%; urutan `k*_zero ≤ k*_shrink_point ≤ k*_retain` |
| **Golden** | Tes referensi dari kit; **angka tidak boleh diubah** agar lolos | `test_final`, `test_schema`, `test_pipeline`, `test_gate_v03` |
| **Integrasi** | Beberapa modul bersama pada data tiruan | Ledger → sizing → exposure → report |
| **End-to-end** | CLI dari `config.json` + CSV sampai `report.json` + gerbang | `mclab run` lalu `mclab gate` |
| **Determinisme** | Seed sama ⇒ hasil sama; 1 vs 3 worker identik | NFR-01 |
| **Spike** | Hal yang belum teruji; lulus/gagal dicatat | §11 |

### 7.2 Aturan tes
1. **Seed tetap** pada semua tes acak; tidak ada tes yang bergantung pada waktu sistem atau urutan eksekusi.
2. **Toleransi** hanya untuk perbandingan float, dan nilainya ditulis di tes. Angka golden dalam dokumen desain adalah **hasil terukur**; bila kode baru menyimpang, itu **temuan**, bukan alasan melonggarkan toleransi.
3. **Tes ditulis bersama kode**, bukan setelahnya.
4. **Tes negatif wajib**: setiap pagar keras (mis. lot < 0,01, simbol > 1, kolom kontrak hilang) punya tes yang membuktikan penolakannya.
5. **Hasil acak ≠ bukti.** Tes yang menegaskan "hasil terlihat masuk akal" tidak cukup; tegaskan sifat yang dapat salah (invarian, kebenaran-diketahui, kecocokan dengan hitungan tangan).
6. Menjalankan seluruh tes = `scripts/check` (hijau sebelum slice dinyatakan selesai).

### 7.3 Reference Kit (`mclab_reference_kit.zip`)
Kumpulan **kode referensi + golden test + data contoh** yang sudah dijalankan; berkas datar (tidak berpaket), agar agen dapat membandingkan perilaku kode barunya.

| Berkas | Isi | Status uji |
|---|---|---|
| `snip_final.py` | Seluruh kode risk layer (monolit) | dijalankan (sintetis) |
| `pipeline.py` | Pipeline Mode L + CLI | dijalankan |
| `gate_consumer.py` | Gerbang v0.3 | dijalankan |
| `webui_server.py` | Server WebUI stdlib (M2) | dijalankan (Chromium headless) |
| `snip_addendum.py` | Kode Mode F + gerbang v0.4 (M6; gerbang di M1) | dijalankan (sintetis) |
| `test_final.py`, `test_schema.py`, `test_gate_v03.py`, `test_pipeline.py`, `test_webui.py` | Golden risk layer | lolos |
| `test_gate_v04.py` | Golden gerbang v0.4 (F1–F12, invarian) | lolos |
| `test_addendum.py`, `test_addendum_power.py`, `test_addendum_params.py` | Golden Mode F dan parameter tambahan | lolos |
| `param_schema.json`, `param_schema_addendum.json` | 47 + 24 parameter, 8 + 2 aturan (skema FINAL dan tambahan Addendum, terpisah) | — |
| `param_schema_merged_v04.json` | **Hasil gabungan** kedua skema di atas: `mc-params/0.4.0`, 71 parameter, 10 aturan. Dibuat untuk rujukan FR-M1-17; agen tetap harus membuktikan AC-17.1 pada `schemas/param_schema.json` miliknya | lolos (golden `test_schema`, `test_pipeline`, `test_gate_v03` lolos bila berkas ini dipakai sebagai `param_schema.json`) |
| `report_sample_v03.json`, `report_sample_v04.json`, `forecast_block_v04.json`, `config_sample.json` | Contoh (angka = placeholder) | — |
| `README_KIT.md` | Cara menjalankan dan batasan | — |

**Batasan kit (jujur).**
- Tes adalah **skrip** (bukan fungsi `test_*` murni): `assert` berada di tingkat modul atau di dalam blok `if __name__ == "__main__":` (mis. `test_final.py`, yang juga memuat fungsi bantu `mock_deals`). Jalankan dengan `python <nama>.py`; keluaran terakhir bertuliskan "OK".
- `test_webui.py` (M2) **memerlukan** Playwright + Chromium pada bagian akhirnya (impor tidak dilindungi); tanpa keduanya skrip berhenti di bagian itu. Tidak relevan untuk M1.
- Sebuah tes lama (`test_gate_sample.py`) **sengaja tidak disertakan** karena usang (digantikan `test_gate_v03.py`).
- Seluruh data **sintetis**. Tidak ada data akun nyata di kit.
- Kit dijalankan di Linux (Python 3.13). **Belum pernah dijalankan di Windows.**

**Aturan pemindahan golden ke repo.** Berkas golden masuk ke `tests/golden/`. Agen **boleh**: (a) mengganti baris `import` agar menunjuk ke `mclab.*`; (b) membungkus isi skrip ke dalam fungsi `test_*()` agar `pytest` mengumpulkannya; (c) mengganti jalur berkas fixture. Agen **tidak boleh**: mengubah nilai `assert`, seed, toleransi, atau data fixture. Semua perubahan dicatat di `tests/golden/PORTING.md`.

**Dua pengecualian yang sudah disetujui** (satu-satunya perubahan `assert`/pemanggilan yang diizinkan; lainnya = CR):

| ID | Berkas | Perubahan | Alasan |
|---|---|---|---|
| GX-01 | `test_pipeline.py` | `out["schema_version"] == "mc-report/0.3.0"` menjadi `"mc-report/0.4.0"` | Produk M1 memancarkan report 0.4.0 (A01 A5); kit memancarkan 0.3.0 |
| GX-02 | `test_pipeline.py` | Baris `subprocess.run([sys.executable, "pipeline.py", ...])` menjadi `[sys.executable, "-m", "mclab", "run", ...]` | Pipeline kini paket `mclab` dengan CLI `mclab run` |

**Fakta terverifikasi (sandbox):** `test_schema.py`, `test_pipeline.py`, dan `test_gate_v03.py` **lolos tanpa perubahan** terhadap skema gabungan 71 parameter / 10 aturan (`param_schema.json` v0.3 + `param_schema_addendum.json`), kecuali GX-01 yang baru relevan setelah pipeline memancarkan 0.4.0. Jadi menambah parameter `forecast.*` tidak mengubah perilaku risk layer.

---

## 8. Persyaratan Non-Fungsional Global (NFR)

| ID | Persyaratan | Verifikasi |
|---|---|---|
| NFR-01 | **Determinisme.** Config + seed + data + versi pustaka sama ⇒ report identik (kecuali `report_id`, `created_utc`, durasi), **termasuk antar jumlah worker 1/2/3** | Tes determinisme (PRD-M1); Windows = SPK-02 |
| NFR-02 | **Provenance.** Versi Python/numpy/scipy/pandas/arch, hash config, seed induk, dan hash dokumen blueprint tercatat di report | Tes struktur report |
| NFR-03 | **Satu skema parameter** (P20): form, validator, dan default dibangkitkan dari `schemas/param_schema.json`; tidak ada daftar parameter kedua | Tes: tambah parameter uji ke skema ⇒ muncul di validator tanpa mengubah kode lain |
| NFR-04 | **Gagal keras dan tercatat.** Tidak ada `except: pass`; job gagal tetap menulis journal dengan `state = FAILED` | Tes negatif + journal |
| NFR-05 | **Privasi.** Tidak ada data akun, deal, atau kredensial di repo; `.gitignore` mencakup `data/`, `runs/`, berkas deal/bar nyata, `.env` | Pemeriksaan `.gitignore` + review |
| NFR-06 | **Tanpa jaringan keluar** dari core dan WebUI; WebUI bind `127.0.0.1` saja (FINAL 16.8) | Tes WebUI (M2); review impor |
| NFR-07 | **Memori.** Chunk + `float32`; matriks ekuitas tidak disimpan penuh untuk N besar (FINAL 18.2) | Tes ukuran memori fungsi simulasi |
| NFR-08 | **Waktu.** Tidak ada ambang waktu keras sampai E-12 selesai; durasi dicatat di journal | Benchmark (FR-M1-25) |
| NFR-09 | **Portabilitas.** Core jalan di Linux dan Windows; multiproses aman `spawn` | CI Linux + SPK-02 |
| NFR-10 | **Observabilitas.** Telemetry `{stage, pct, msg}` dan journal `runs/journal.jsonl` satu baris per job (FINAL 16.7) | Tes pipeline |
| NFR-11 | **Kualitas kode.** `ruff` bersih; tipe pada API publik; tidak ada keadaan global mutable | `scripts/check` |
| NFR-12 | **Kejujuran output.** Tidak ada kata "terbukti/akurat/pasti" di label, ringkasan, atau report; `usage_scope` mengikuti aturan A01 A5.2 | Tes teks + validator report |

---

## 9. Peta Milestone

Milestone **berurutan**; PRD milestone berikutnya baru dibuat penuh setelah milestone sebelumnya selesai (D-58).

```mermaid
flowchart LR
    M1["M1 Lab Core Mode L + CLI + skema + validator + gerbang"] --> M2["M2 WebUI terhubung"]
    M1 --> M3["M3 Konektor MT5 + audit E-15"]
    M3 --> M4["M4 Recorder EA"]
    M3 --> M5["M5 Mode P + validasi + eksperimen"]
    M4 --> M5
    M3 --> M6["M6 Mode F (F1 audit EA lebih awal)"]
    M5 --> M6
    M2 -. "tidak memblokir" .-> M5
```

| Milestone | Isi | Bagian rujukan | Bukti selesai | PRD |
|---|---|---|---|---|
| **M1** | Lab Core **Mode L** (ledger → sizing → edge → exposure → report), CLI, skema + validator (71 param), report 0.4.0 dengan slot `forecast`, gerbang v0.3 dan v0.4, konektor `file_import`, benchmark E-12 | FINAL 7, 10, 14–17; A01 A5–A6 | Golden lolos; `mclab run` → `mclab gate` end-to-end; determinisme 1 vs 3 worker | **`PRD-M1` (lengkap)** |
| **M2** | WebUI vanilla terhubung ke Lab Core: form dari skema, validasi server, satu job, SSE, journal, ringkasan teks, lencana deteksi lot, tema gelap | FINAL 16, 17.27; A01 D-57 | Golden WebUI + SPK-07 | outline |
| **M3** | Konektor `mt5_api`, audit ekstraksi (E-15), auto-detect offset, verifikasi Windows | FINAL 7.17, 17.12; E-15, E-21 | SPK-01, 02, 04, 06 hasil tercatat | outline |
| **M4** | Recorder EA: kompilasi, uji, pembaca rekaman, rekonsiliasi floating (E-17) | FINAL 17.28, 7.15 | SPK-03, 05 | outline |
| **M5** | Mode P (GARCH-FHS, Known-Truth Lab), suite validasi V1–V6, eksekusi eksperimen Fase 1–4 dan **pembekuan ambang** | FINAL 9, 13, 17.4–17.10, 17.18, 19 | Ambang beku; hasil eksperimen | outline |
| **M6** | Mode F: audit arah EA (F1), baseline statistik, shadow forward, gerbang v0.4 aktif di demo | A01 A3–A10 | E-22..E-28; status skill | outline |

**Catatan penyesuaian terhadap usulan awal (D-58).** M5 dibuat eksplisit mencakup **implementasi Mode P dan suite validasi**, karena kode Mode P hanya sebagian ada di FINAL 17.x. M6 dapat memulai F1 (audit EA) segera setelah M3, karena hanya membaca deal dan bar.

---

## 10. Alur Kerja Agen dan Serah-Terima

### 10.1 Paket yang diserahkan per milestone
1. `AGENTS.md`, PRD-00, PRD milestone aktif
2. FINAL dan Addendum A01 (read-only, salin ke `docs/blueprint/`)
3. Reference Kit
4. Data/akses khusus milestone dari pemilik (§13)

### 10.2 Siklus per slice

```mermaid
flowchart LR
    A["Agen: rencana slice"] --> B["Pemilik/Claude: setuju"]
    B --> C["Agen: kode + tes"]
    C --> D["scripts/check hijau"]
    D --> E["Laporan slice (format AGENTS.md §5)"]
    E --> F["Tinjauan: golden utuh, tanpa penyimpangan"]
    F -->|"lolos"| G["Merge; slice berikut"]
    F -->|"temuan"| C
```

### 10.3 Kriteria tinjauan (checklist peninjau)
- Golden tidak diubah selain yang diizinkan (§7.3); `PORTING.md` mutakhir.
- Tidak ada dependensi, parameter, endpoint, atau field report baru tanpa CR.
- Kode referensi dipecah **tanpa perubahan perilaku** (diff perilaku = nol pada golden).
- Tidak ada klaim "terbukti/akurat" (NFR-12) dan tidak ada fungsi trading (D-36).
- Requirement bertanda **S**: agen menjelaskan setiap keputusan yang ia ambil.

### 10.4 Penutupan milestone
Milestone selesai bila: semua FR milestone lulus acceptance criteria-nya, `scripts/check` hijau, laporan penutup ditulis (apa yang dibangun, apa yang belum, hasil spike, daftar penyimpangan yang disetujui), dan tag git `mN-done` dipasang oleh pemilik.

---

## 11. Daftar Spike (hal yang belum teruji)

Spike = pekerjaan penyelidikan dengan **kriteria lulus/gagal**. Gagal = temuan yang dilaporkan, bukan kegagalan agen. Hasil spike menentukan isi PRD milestone terkait.

| ID | Pertanyaan | Milestone | Lulus bila | Rujukan |
|---|---|---|---|---|
| SPK-01 | Apakah kolom `history_deals_get` dan `copy_rates_range` di broker pemilik cocok dengan kontrak 7.17, dan ledger rakitan cocok dengan laporan terminal (jumlah posisi, total P&L, komisi/swap)? | M3 | Rekonsiliasi dalam toleransi yang ditetapkan di E-15 | E-15, FINAL 17.12 |
| SPK-02 | Apakah hasil multiproses identik antar 1/2/3 worker di **Windows (`spawn`)**? | M1 (verifikasi pemilik), M3 | Hasil identik pada config golden | E-21, NFR-01 |
| SPK-03 | Apakah Recorder EA terkompilasi di MetaEditor dan merekam file sesuai format? | M4 | Kompilasi tanpa error; berkas terbaca pembaca | FINAL 17.28 |
| SPK-04 | Apakah auto-detect offset server dan DST cocok dengan broker pemilik? | M3 | Offset terdeteksi = offset yang dikonfirmasi pemilik | D-32, 17.24 |
| SPK-05 | Seberapa dekat estimasi floating DD (dari bar M15) dengan equity nyata/Recorder? | M4–M5 | Bias DD maksimum terukur (toleransi dibekukan setelahnya) | E-17 |
| SPK-06 | Versi Python berapa yang didukung paket `MetaTrader5` di mesin pemilik? | M3 | Versi terdaftar; `requires-python` disesuaikan lewat CR bila perlu | PRD-00 §4.2 |
| SPK-07 | Apakah WebUI bekerja di Chrome/Edge sungguhan (bukan hanya Chromium headless)? | M2 | Form, validasi, job, SSE bekerja | FINAL 16 |
| SPK-08 | Berapa waktu 10k/100k/1M path (dan 1–4 worker) di i3-10105 / 16 GB? | M1 (skrip), dijalankan pemilik | Tabel waktu tercatat (tanpa ambang) | E-12, D-17 |

---

## 12. Traceability, Skema ID, dan Change Request

### 12.1 Skema ID

| Pola | Arti |
|---|---|
| `FR-Mx-nn` | Requirement fungsional milestone `x` |
| `NFR-nn` | Requirement non-fungsional global (§8) |
| `SPK-nn` | Spike (§11) |
| `AC` | Acceptance criteria; selalu **dapat dieksekusi** (perintah, tes, atau pengamatan yang dapat diulang) |
| `GT:<berkas>` | Golden test dari kit |
| `CR-nnn` | Change request |

### 12.2 Aturan traceability
Setiap `FR` mencatat: **rujukan dokumen desain**, **status kode referensi (K atau S)**, **tes yang membuktikannya**, dan **acceptance criteria**. Matriks lengkap berada di PRD milestone. Requirement tanpa tes = tidak boleh dinyatakan selesai.

### 12.3 Change Request (CR)
Dipakai bila agen perlu menyimpang dari PRD/FINAL/Addendum, menambah dependensi/parameter/endpoint/field, atau mengubah ambang.

```
CR-nnn   : <judul>
Pemicu   : <apa yang tidak bisa dipenuhi / ditemukan>
Usulan   : <perubahan konkret>
Dampak   : <dokumen, skema, kode, tes yang berubah; kelas A/B/C menurut FINAL 21.4>
Alternatif ditolak: <...>
Status   : MENUNGGU | DISETUJUI | DITOLAK   (hanya pemilik yang mengubahnya)
```
Perubahan yang menyentuh **desain** (bukan sekadar proses) juga harus masuk ke dokumen desain lewat change-control FINAL 21.4 (Addendum baru atau revisi), **bukan** hanya di PRD.

---

## 13. Input dari Pemilik Proyek

| Kapan | Apa | Catatan |
|---|---|---|
| Sebelum M1 | Keputusan: agen coding yang dipakai; mesin dev (Windows/Linux) | Menentukan perintah `scripts/check` mana yang dijalankan |
| Selama M1 | Menjalankan `mclab bench` di PC target (SPK-08) dan satu run golden di Windows (SPK-02) | Hasil ditempel ke laporan |
| Sebelum M3 | Terminal MT5 + akun **demo** yang dapat dipakai; nama broker/server; konfirmasi offset server | Kredensial **tidak** masuk repo |
| Sebelum M3 | Ekspor riwayat deal (CSV) dan terminal report untuk rekonsiliasi E-15 | Data pribadi: jangan di-commit |
| Sebelum M4 | Izin memasang Recorder EA di terminal demo | Pasif, tidak trading |
| Selama M5–M6 | Keputusan penetapan ambang (OI-08, OI-28 dst.) setelah melihat hasil eksperimen | Dibekukan dengan hash dan tanggal |

Tidak ada input pemilik yang **memblokir** M1 selain pilihan agen/mesin dev.

---

## 14. Risiko Khusus Pengembangan Agentik

| Risiko | Gejala | Mitigasi |
|---|---|---|
| **Drift spesifikasi** | Agen "memperbaiki" desain sendiri | Aturan prioritas §2.2; CR; peninjau memeriksa penyimpangan |
| **Menyetel tes agar lolos** | Nilai golden berubah diam-diam | §7.3; `PORTING.md`; diff golden pada tinjauan |
| **Overfit ke golden** | Kode lolos kit tetapi salah pada kasus lain | Tes invarian dan tes negatif wajib (§7.2) |
| **Pecahnya kode referensi mengubah perilaku** | Hasil bergeser setelah dipisah ke modul | Golden dijalankan setelah **setiap** slice |
| **Keadaan global tersembunyi** | Hasil bergantung urutan pemanggilan | NFR-01, NFR-11, tes determinisme |
| **Multiproses di Windows** | `spawn` gagal atau hasil berbeda | Fungsi tingkat modul; SPK-02 lebih awal |
| **Kebocoran data pribadi** | Deal/akun masuk git | `.gitignore`, NFR-05, tinjauan |
| **Scope creep** | Chart, library, fitur "bagus untuk ada" | D-37; CR; satu milestone per waktu |
| **Requirement S ditebak** | Perilaku tidak sesuai niat | Agen wajib melaporkan keputusan di requirement S; peninjau memeriksa |
| **Klaim berlebihan di UI/report** | Kata "akurat/terbukti" | NFR-12; tes teks |
| **Mode F terlalu dini** | Arah dipakai tanpa bukti | D-54: M1 hanya slot; gerbang v0.4 menolak tanpa `DEMONSTRATED` |
| **Terkunci ke satu agen** | Instruksi khusus produk | `AGENTS.md` generik |

---

## 15. Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| PRD-00 v1.0.0 | 2026-12-09 | Dokumen master pertama: visi, aturan prioritas, keputusan tak-boleh-diubah, arsitektur dan stack (versi teruji), struktur repo dan peta modul, standar kode, standar tes dan Reference Kit, NFR-01..12, peta milestone M1–M6 (M5 diperjelas mencakup implementasi Mode P), alur kerja agen, spike SPK-01..08, traceability dan CR, input pemilik, risiko, `AGENTS.md`. |

---

## Lampiran A: `AGENTS.md`

Salinan persis berkas `AGENTS.md` (ditaruh di akar repo).

~~~~markdown
# AGENTS.md: Monte Carlo Lab (`mclab`)

Baca file ini di awal **setiap sesi**. Ia ringkasan aturan keras; rincian ada di `docs/prd/`.

## 1. Proyek ini
Lab riset Python untuk estimasi risiko (Monte Carlo atas riwayat deal MT5) dan, kelak, ramalan arah yang harus membuktikan diri (Mode F). **Murni R&D**: tidak terhubung ke sistem trading mana pun. Satu simbol per run. Bahasa pengguna: Indonesia; nama identifier, field, kode alasan, dan perintah CLI: Inggris (`snake_case`).

## 2. Urutan baca
1. `docs/prd/PRD-00 Master.md` (aturan umum)
2. PRD milestone yang sedang dikerjakan (`docs/prd/PRD-Mx ...`)
3. Bagian FINAL / Addendum yang dirujuk requirement (read-only, `docs/blueprint/`)

Bila PRD dan FINAL/Addendum bertentangan soal **desain**, FINAL/Addendum menang; soal **proses dan struktur repo**, PRD menang. **Jangan memutuskan sendiri: laporkan** (bagian 5).

## 3. Larangan keras (tidak ada pengecualian tanpa persetujuan tertulis pemilik)
- **Jangan** mengubah `docs/blueprint/*` atau berkas DRAFT. Read-only; hash di `docs/blueprint/SHA256SUMS`.
- **Jangan** menghubungkan lab ke EA mana pun, mengirim order, atau memanggil fungsi trading apa pun (D-36, D-50). Tidak ada `order_send`, `position_close`, dst. di repo ini.
- **Jangan** mengubah **golden test** supaya lolos. Bila golden tidak cocok dengan kode: **berhenti dan laporkan**. Memindahkan golden ke bentuk fungsi pytest boleh **hanya** bila nilai `assert` tidak berubah.
- **Jangan** mengubah ambang beku, rentang pagar parameter, versi skema (`mc-params`, `mc-report`), atau definisi status tanpa change request (CR) yang disetujui.
- **Jangan** menambah dependensi di luar daftar PRD-00 §4, dan **jangan** menambah chart atau library ke WebUI (D-37).
- **Jangan** meng-commit data: deal, bar, `runs/`, laporan nyata, kredensial, `.env`. Semuanya ada di `.gitignore`.
- **Jangan** menulis klaim akurasi, edge, atau "terbukti" di kode, UI, report, atau dokumentasi. Output adalah estimasi dengan ketidakpastian.
- **Jangan** menelan error diam-diam. Gagal harus keras, tercatat, dan terlihat di journal.

## 4. Cara kerja
1. **Rencana dulu.** Sebelum menulis kode untuk sebuah slice, tulis rencana singkat (berkas yang disentuh, urutan, tes yang akan ditambah) dan kirim ke pemilik.
2. **Slice kecil.** Satu slice = satu cabang = satu PR. Slice tidak boleh melompati slice sebelumnya.
3. **Tes bersama kode.** Setiap fungsi publik punya tes. Fungsi murni dulu, I/O belakangan.
4. **Gerbang kualitas sebelum menyatakan selesai:** `scripts/check` (Windows: `scripts\check.ps1`) harus hijau: `ruff check`, `ruff format --check`, `pytest -q`.
5. **Determinisme:** seed selalu dicatat; hasil identik untuk 1, 2, atau 3 worker. Fungsi multiproses harus aman untuk `spawn` (fungsi tingkat modul, guard `if __name__ == "__main__":`).
6. **Commit:** Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`), pesan menyebut ID requirement (mis. `feat(ledger): FR-M1-07 ...`). Tidak ada force-push.

## 5. Berhenti dan laporkan bila
- golden test gagal dan penyebabnya bukan bug kode baru;
- PRD ambigu, kontradiktif, atau meminta sesuatu di luar FINAL/Addendum;
- kamu ingin menambah dependensi, parameter, endpoint, field report, atau mengubah ambang;
- sebuah requirement bertanda **S (dari spesifikasi)** tidak bisa dibuat tanpa menebak;
- ada kebutuhan data/akun nyata yang tidak disediakan pemilik.

Format laporan (tempel di PR): **Slice**, **Requirement yang dicakup**, **Berkas yang berubah**, **Tes yang ditambah dan hasil `scripts/check`**, **Penyimpangan dari PRD (harus kosong atau dijelaskan)**, **Pertanyaan terbuka**.

## 6. Peta repo
```
src/mclab/      kode paket (core/, data/, config/, report/, gate/, cli.py, webui/ [M2], forecast/ [M6])
tests/          tes baru; tests/golden/ = golden dari Reference Kit
schemas/        param_schema.json (sumber tunggal parameter), report_required_keys.json
docs/blueprint/ FINAL dan Addendum (read-only)
docs/prd/       PRD-00 dan PRD milestone
runs/           keluaran run (di-ignore git)
```

## 7. Perintah
```
pip install -e .[dev]
scripts/check
mclab run config.json --deals deals.csv --bars bars.csv --out runs/<id>/report.json
mclab validate-config config.json
mclab gate runs/<id>/report.json --live live.json
mclab bench
```
~~~~

*Dokumen ini adalah PRD-00 v1.0.0. Ia menerjemahkan desain yang sudah dikunci menjadi pekerjaan; ia tidak membuktikan apa pun tentang hasil.*
