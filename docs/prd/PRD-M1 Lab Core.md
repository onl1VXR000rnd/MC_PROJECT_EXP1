# Monte Carlo Lab — PRD-M1: Lab Core (Mode L, CLI, Skema, Gerbang)

| Item | Isi |
|---|---|
| **ID / versi** | PRD-M1 v1.0.0 (draft untuk tinjauan pemilik) |
| **Tanggal** | 2026-12-09 |
| **Milestone** | M1 dari M1..M6 (lihat PRD-00 §9) |
| **Dasar desain** | `MonteCarlo_Architecture_Blueprints (FINAL).md` v1.1.0 dan `... Addendum A01 (Mode F).md` v1.0.0 (keduanya READ-ONLY) |
| **Wajib dibaca lebih dulu** | `AGENTS.md`, `PRD-00 Master` (terutama §3, §5, §6, §7, §8, §10) |
| **Kode referensi** | Reference Kit (`mclab_reference_kit.zip`, dibuka ke `reference/`) |

> **Cara membaca dokumen ini.** Setiap persyaratan (FR) bertanda **K** (ada kode referensi yang sudah dijalankan pada data sintetis; tugas agen = memecah ke modul **tanpa mengubah perilaku**) atau **S** (hanya spesifikasi; agen merancang dan **menjelaskan keputusannya**). Kode referensi dan golden test dijalankan pada **data sintetis di Linux**; belum pernah pada data akun nyata atau Windows. Angka yang ditandai 🟦 belum ditetapkan dan **tidak boleh dikarang**.

---

## Daftar Isi

1. Tujuan, Definition of Done, dan Ruang Lingkup
2. Sumber Kebenaran dan Aturan Konflik
3. Peta Modul dan API Publik
4. Persyaratan Fungsional FR-M1-01 s/d FR-M1-26
5. Kontrak Struktur Report (`report_required_keys.json`)
6. Matriks Traceability (FR ↔ rujukan ↔ golden ↔ tes)
7. Rencana Slice (S0–S9)
8. Rencana Tes dan Integrasi Golden
9. Risiko dan Pertanyaan Terbuka M1
10. Templat Prompt Awal untuk Agen
11. Changelog

---

## 1. Tujuan, Definition of Done, dan Ruang Lingkup

### 1.1 Tujuan
Membangun **inti Lab (E1) Mode L** sebagai paket Python `mclab`: dari berkas deal/bar (CSV) sampai `report.json` versi `mc-report/0.4.0` dan keputusan gerbang, lewat CLI, **tanpa UI dan tanpa koneksi ke MT5**. Setelah M1, pemilik dapat menjalankan:

```
mclab run config.json --deals deals.csv --bars bars.csv --out runs/<id>/report.json
mclab gate runs/<id>/report.json --live live.json
```

dan mendapat batas eksposur `k*` / `lot*` serta peluang drawdown beserta ketidakpastiannya, dengan semua pagar dan peringatan FINAL.

### 1.2 Definition of Done (DoD) M1
M1 selesai bila **semua** berikut benar:

| # | Kriteria | Cara verifikasi |
|---|---|---|
| D1 | Semua FR-M1-01..26 lulus acceptance criteria (AC) | `pytest -q` hijau; tabel §6 lengkap |
| D2 | Golden M1 lolos dengan perubahan hanya yang diizinkan PRD-00 §7.3 (GX-01, GX-02) | `tests/golden/PORTING.md` + `git diff` terhadap kit pada baris `assert` |
| D3 | `scripts/check` hijau (ruff check, ruff format --check, pytest) | jalankan |
| D4 | End-to-end: `mclab run` lalu `mclab gate` pada data contoh menghasilkan report valid dan keputusan | AC-20.x, AC-21.x |
| D5 | Determinisme: seed sama ⇒ report sama; 1 vs 3 worker identik | AC-15.1, AC-18.5 |
| D6 | Report 0.4.0 lolos validator struktur dan memuat `forecast = NOT_AVAILABLE` | AC-19.x |
| D7 | Benchmark E-12 dapat dijalankan (`mclab bench`) dan hasilnya tercatat (tanpa ambang) | AC-25.x |
| D8 | Laporan penutup ditulis (PRD-00 §10.4) termasuk daftar penyimpangan yang disetujui | berkas `docs/closure-M1.md` |

### 1.3 In scope M1
Mode L (ledger) end-to-end; skema parameter dan validator (71 parameter, 10 aturan gerbang); report 0.4.0 dengan slot `forecast`; gerbang v0.3 dan v0.4 (sebagai skrip konsumen); konektor `file_import` (CSV); kebijakan edge; eksposur dan `k*`; estimasi drawdown mengambang dari bar; nested loop paralel; CLI; journal dan telemetry; benchmark; fallback ledger sintetis.

### 1.4 Out of scope M1 (jangan dibangun; bila terasa perlu → CR)

| Di luar M1 | Milestone |
|---|---|
| WebUI, server HTTP, SSE | M2 |
| Konektor `mt5_api`, auto-detect offset dari terminal | M3 |
| Recorder EA | M4 |
| Mode P (GARCH/FHS), shuffle/iid bootstrap, EVT, suite validasi V1–V6, eksperimen, pembekuan ambang | M5 |
| Mode F (ramalan, audit EA, walk-forward, EV per setup) | M6 |
| Parquet / `pyarrow` | tidak ada (CR bila diperlukan) |
| Mengirim order, menyambung ke EA | **tidak pernah** (D-36, D-50) |

Slot `forecast/` di repo **kosong** pada M1; hanya blok `forecast = NOT_AVAILABLE` di report dan gerbang v0.4 yang masuk (A01 D-54, fase F0).

---

## 2. Sumber Kebenaran dan Aturan Konflik

| Pertanyaan | Sumber kebenaran |
|---|---|
| Perilaku metodologi dan angka | FINAL (bagian bernomor), bila Addendum tidak menimpanya |
| Kontrak report dan parameter tambahan, gerbang v0.4 | Addendum A01 (A5, A6) |
| Proses, struktur repo, standar kode dan tes | PRD-00, lalu dokumen ini |
| Perilaku kode yang sudah teruji | Reference Kit + golden test |
| Daftar parameter | `schemas/param_schema.json` (hasil gabungan skema FINAL 16.4 dan Addendum A5.5; sumber tunggal, FR-M1-17) |

**Konflik.** Bila dokumen berbeda dari kode referensi, atau FINAL berbeda dari Addendum, atau ada hal yang tak terjawab: **berhenti, jangan menebak, tulis Change Request** (PRD-00 §12.3) dan lanjutkan slice lain. Prioritas desain: Addendum > FINAL; proses/repo: PRD.

**Catatan khusus yang sudah diketahui:**
1. Kit memancarkan report **0.3.0**; M1 memancarkan **0.4.0** (GX-01). Perbedaan = blok `forecast` dan isi `usage_scope` (A01 A5.2). Tidak ada field lama yang berubah arti.
2. Kit memakai berkas datar (`from snip_final import *`); repo memakai paket `mclab`. Pemecahan modul mengikuti PRD-00 §5.2.
3. `test_gate_sample.py` (usang) tidak ada di kit dan **tidak** dibangun ulang.

---

## 3. Peta Modul dan API Publik

Pemetaan fungsi referensi → modul ada di PRD-00 §5.2. Bagian ini menetapkan **API publik** yang dijamin stabil selama M1 (nama dan tanda tangan mengikuti kode referensi bila **K**; boleh ditambah argumen opsional, **tidak** boleh diubah/dihapus tanpa CR).

| Modul | API publik (tanda tangan) | Jenis |
|---|---|---|
| `mclab.core.drawdown` | `max_drawdown_pct(equity)`, `max_drawdown_abs(equity)` | K |
| `mclab.core.bootstrap` | `stationary_bootstrap_paths(x, n_paths, length, mean_block, rng)`, `prob_with_ci(flags, z=1.96)`, `auto_block_length(x)`, `block_length_sensitivity(x, factors=(0.5, 1.0, 2.0))` | K |
| `mclab.core.hashing` | `config_hash(cfg)`, `to_jsonable(obj)`, `make_rng(seed)` (= `np.random.default_rng`), `spawn_seeds(root_seed, n)` (= `SeedSequence(root_seed).spawn(n)`) | K (+S untuk dua yang terakhir) |
| `mclab.core.sizing` | `SIZING_THR`, `classify_sizing`, `sizing_diagnostics(pos, thr)`, `sizing_mismatch` | K |
| `mclab.core.lots` | `LOT_MIN`, `floor_to_step(x, step=0.01)`, `k_to_lot(k_star, reference_lot=1.0, step=0.01)`, `lot_to_k(lot, reference_lot=1.0)`, `validate_lot(lot, spec=None, large_lot_warn=10.0)` | K |
| `mclab.core.edge` | `EDGE_POLICIES`, `edge_stats`, `edge_target_mean`, `apply_edge_policy(cum, st, policy, rng=None, custom_mu=None, points_per_bucket=1)`, `exposure_limits_by_policy(cum, capital, x_pct, alpha, st, seed, policies=..., points_per_bucket=1)`, `edge_dependence` | K |
| `mclab.core.exposure` | `simulate_cum_pnl`, `exposure_curve(cum, capital, factors, x_pct)`, `solve_exposure_limit(cum, capital, x_pct, alpha, k_lo=0.001, k_hi=64.0, iters=40)` | K |
| `mclab.core.parallel` | `draw_task`, `run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, root_seed, workers=3)`, `batch_means_ci(per_draw, z=1.96)` | K |
| `mclab.core.floating` | `floating_series`, `mtm_bucket`, `simulate_cum_mtm` | K |
| `mclab.data.contracts` | tipe/konstanta kolom `Deals`, `Bars`, `AccountInfo`, `SymbolSpec`, `ServerClock`; `Connector` (Protocol, PRD-00 §6) | S |
| `mclab.data.connectors.file_import` | `FileImportConnector(deals_path, bars_path=None, ...)`, `load_deals_csv`, `load_bars_csv` | K (+S pembungkus) |
| `mclab.data.ledger` | `assemble_positions(deals)`, `overlap_diagnostics`, `bucket_pnl`, `sufficiency_tier(n_positions, n_buckets, thr)`, `homogeneity_diagnostics` | K |
| `mclab.data.balance` | `balance_operations(deals)`, `suggest_reference_capital(balance_now, deals)` | K |
| `mclab.data.servertime` | `detect_server_offset_hours(server_tick_epoch, utc_epoch)`, `server_to_utc(ts_server, rule)` | K |
| `mclab.config.validator` | `validate_config(cfg, schema)` → `{ok, errors, warnings, effective, changed_from_default, ignored_inactive}` | K |
| `mclab.report.writer` | `write_report(report, path)`, `build_report(...)`, `validate_report_structure(report)`, `report_text_summary(report)` | K (+S untuk `build_report`, `validate_report_structure`) |
| `mclab.report.journal` | `append_journal(path, entry)`, `Telemetry` | S |
| `mclab.pipeline` | `run_ledger_pipeline(deals, bars, cfg, schema, n_paths=20_000, balance_now=None, emit=None)` → dict report | K (+`emit` S) |
| `mclab.gate.v03` | `RULES`, `evaluate_gate(report, live)` | K |
| `mclab.gate.v04` | `RULES_F`, `evaluate_gate_v04(report, live)` | K |
| `mclab.cli` | `main(argv=None)`; subperintah `run`, `validate-config`, `gate`, `bench` | K (+S) |

**Aturan:** `core/` tidak mengimpor `data/`, `report/`, `gate/`, `cli` (PRD-00 §5.2). Fungsi **murni** (tanpa I/O dan tanpa state global); seed dan RNG selalu dilewatkan sebagai argumen.

---

## 4. Persyaratan Fungsional

**Format tiap FR:** rujukan desain · modul · jenis (**K** / **S**) · perilaku wajib · *Acceptance Criteria* (AC) yang dapat dijalankan · slice. Perintah `pytest` dijalankan dari akar repo. "Golden" = berkas di `tests/golden/` (PRD-00 §7.3). Semua tes acak memakai seed tetap.

### Kelompok A: Fondasi

#### FR-M1-01 — Bootstrap repositori `[S]` · Slice S0
- **Rujukan:** PRD-00 §4, §5, §6; NFR-05, NFR-11.
- **Perilaku:** `pyproject.toml` (paket `mclab`, src layout, `requires-python >= 3.13`, dependensi inti: numpy, pandas, scipy, arch tidak wajib di M1; extras `dev` = pytest, ruff); `ruff` dikonfigurasi; `scripts/check` dan `scripts/check.ps1`; `.gitignore` (data/, runs/, berkas deal/bar nyata, `.env`); `requirements.lock`; salinan FINAL dan Addendum di `docs/blueprint/` beserta `SHA256SUMS`; `reference/` berisi isi Reference Kit (read-only, dikecualikan dari ruff dan dari pengumpulan pytest); `AGENTS.md` di akar.
- **AC:**
  - AC-01.1 `pip install -e .[dev]` sukses pada venv bersih Python 3.13.
  - AC-01.2 `scripts/check` keluar dengan kode 0 pada repo awal (tes kerangka boleh sepele).
  - AC-01.3 `sha256sum -c docs/blueprint/SHA256SUMS` lolos; nilai hash sama dengan yang tertera di PRD-00 header (FINAL v1.1.0, A01 v1.0.0).
  - AC-01.4 (direvisi CR 2026-12-17) `.gitignore` minimal: `.venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.ruff_cache/`; `git check-ignore data/x.csv runs/y.json .env` mengembalikan kosong (repo privat/lokal, semua aspek dev diunggah).
  - AC-01.5 `python -c "import mclab"` berhasil; `mclab --help` menampilkan subperintah `run`, `validate-config`, `gate`, `bench`.

#### FR-M1-02 — Integrasi golden test `[S]` · Slice S0 (kerangka), tiap slice (membuka)
- **Rujukan:** PRD-00 §7.3.
- **Perilaku:** Golden M1 (`test_final`, `test_schema`, `test_gate_v03`, `test_pipeline`, `test_gate_v04`) disalin ke `tests/golden/` dan dibungkus fungsi `test_*()` sesuai aturan PRD-00 §7.3. `tests/golden/conftest.py` memuat `collect_ignore` untuk golden yang slice-nya belum selesai; **tiap slice menghapus entri miliknya**. `test_webui` (M2) dan `test_addendum*` (M6) tetap di `collect_ignore` dengan komentar milestone. `tests/golden/PORTING.md` mencatat setiap perubahan dari kit (impor, pembungkus, GX-01, GX-02).
- **AC:**
  - AC-02.1 Pada akhir M1, `collect_ignore` hanya berisi `test_webui.py` dan tiga `test_addendum*.py`.
  - AC-02.2 Skrip `scripts/diff_asserts.py` (ditulis agen) membandingkan seluruh baris `assert`, literal seed, dan toleransi antara `reference/` dan `tests/golden/`; hasilnya hanya boleh berisi GX-01 dan GX-02.
  - AC-02.3 `PORTING.md` mencantumkan setiap berkas golden dan perubahannya.

### Kelompok B: Inti numerik (fungsi murni)

#### FR-M1-03 — Drawdown `[K]` · S1
- **Rujukan:** FINAL 17.2, 11. **Modul:** `core/drawdown.py`.
- **Perilaku:** drawdown vektor (per baris path) dalam persen terhadap puncak berjalan, dan absolut. Selalu ≥ 0.
- **AC:** AC-03.1 `max_drawdown_pct(np.array([[100,120,90,110.]])) == [0.25]` (nilai terverifikasi pada kode referensi). AC-03.2 untuk 1000 path acak ber-seed, hasil ≥ 0 dan sama dengan implementasi loop naif (toleransi 1e-12). AC-03.3 ekuitas yang menyentuh ≤ 0 menghasilkan nilai ≥ 1 (FINAL 18.6).

#### FR-M1-04 — Bootstrap stasioner, panjang blok, peluang dengan CI `[K]` · S1
- **Rujukan:** FINAL 17.3 (hanya bagian *stationary*), 17.7, 17.15, 9.2. **Modul:** `core/bootstrap.py`.
- **Perilaku:** `stationary_bootstrap_paths` mengembalikan array `(n_paths, length)`; `prob_with_ci` mengembalikan `(p, lo, hi)` (Wilson); `auto_block_length` dan `block_length_sensitivity` seperti referensi. **Shuffle dan iid bootstrap tidak dibangun di M1** (M5).
- **AC:** AC-04.1 bentuk keluaran `(n_paths, length)`. AC-04.2 seed sama ⇒ keluaran identik; seed beda ⇒ berbeda. AC-04.3 `prob_with_ci(flags)` untuk 2 dari 10 `True` mengembalikan `p == 0.2` dan `lo < p < hi`, `0 <= lo`, `hi <= 1`. AC-04.4 semua nilai hasil bootstrap berasal dari data asal (himpunan nilai tidak bertambah). AC-04.5 `block_length_sensitivity` mengembalikan satu entri per faktor.

#### FR-M1-05 — RNG, seed, hash, serialisasi `[K]+[S]` · S1
- **Rujukan:** FINAL 17.1, 17.14, 17.19; NFR-01. **Modul:** `core/hashing.py`.
- **Perilaku:** `make_rng`, `spawn_seeds` (S; `SeedSequence.spawn`, tidak pernah `hash()` Python atau waktu), `config_hash` (SHA-256 JSON kunci terurut), `to_jsonable` (numpy/pandas → tipe JSON; **NaN/Inf menjadi `null`** sesuai FINAL 14.1; `pd.Timestamp` menjadi string `%Y-%m-%dT%H:%M:%SZ`; kunci dict dijadikan string).
- **AC:** AC-05.1 `config_hash` tidak bergantung urutan kunci dan berubah bila satu nilai berubah. AC-05.2 `json.loads(json.dumps(to_jsonable(x)))` berhasil untuk `np.float64`, `np.int64`, `np.ndarray`, `pd.Timestamp`. AC-05.3 `to_jsonable({"a": float("nan"), "b": np.float64("inf")}) == {"a": None, "b": None}` dan `json.dumps(..., allow_nan=False)` berhasil. AC-05.4 `spawn_seeds(1, 5)` dua kali pemanggilan menghasilkan RNG dengan keluaran sama.

### Kelompok C: Data dan ledger

#### FR-M1-06 — Kontrak data E2 dan konektor `file_import` `[S]`+[K] · S2
- **Rujukan:** FINAL 7.17, 17.29; PRD-00 §6. **Modul:** `data/contracts.py`, `data/connectors/file_import.py`.
- **Perilaku:** konstanta kolom: `Deals` = `time, type, entry, magic, position_id, volume, price, commission, swap, profit, fee, symbol, comment`; `Bars` = `time, open, high, low, close`. `FileImportConnector` memenuhi Protocol `Connector` untuk `deals()` dan `bars()`; metode lain (`account_info`, `symbol_spec`, `server_clock`) mengembalikan **objek dari argumen konfigurasi pengguna** atau melempar `NotImplementedError` dengan pesan yang menyebut sumbernya (M3). Kolom hilang ⇒ `ValueError` yang **menyebut nama kolom**. Hanya CSV.
- **AC:** AC-06.1 CSV tanpa kolom `magic` ditolak dengan pesan memuat `magic`. AC-06.2 CSV lengkap dibaca; kolom `time` bertipe datetime. AC-06.3 `isinstance(FileImportConnector(...), Connector)` benar (Protocol `runtime_checkable`). AC-06.4 berkas Parquet ditolak dengan pesan jelas (tidak ada `pyarrow`).

#### FR-M1-07 — Perakitan ledger, tumpang tindih, bucket `[K]` · S2
- **Rujukan:** FINAL 7.4, 7.5, 17.13. **Modul:** `data/ledger.py`.
- **Perilaku:** deal → posisi per `position_id`; P&L bersih = Σ(profit + commission + swap + fee); deal tanpa simbol/bertipe balance dikeluarkan; posisi tanpa deal masuk di jendela dibuang dan dihitung; posisi terbuka dicatat tidak ikut ledger; `assembly_counts` dikembalikan; `overlap_diagnostics`; `bucket_pnl(pos, freq='1D', value_col='net_pnl')` mengagregasi per tanggal tutup.
- **AC:** AC-07.1 Σ P&L posisi = Σ P&L deal terkait (selisih < 1e-9). AC-07.2 Σ P&L bucket = Σ P&L posisi (< 1e-9), termasuk P&L akhir pekan. AC-07.3 partial close (1 masuk, 2 keluar) menjadi satu posisi. AC-07.4 posisi hedging/tumpang tindih terdeteksi di `overlap_diagnostics`. AC-07.5 golden `test_final` (bagian bucket per-lot) lolos.

#### FR-M1-08 — Kecukupan data, homogenitas `[K]` · S2
- **Rujukan:** FINAL 7.6, 17.14, OI-19. **Modul:** `data/ledger.py`.
- **Perilaku:** `sufficiency_tier` mengembalikan `REJECT | LOW_CONFIDENCE | NORMAL | UNCALIBRATED`. **Ambang tidak dikarang:** bila ambang tidak ada di konfigurasi ⇒ `UNCALIBRATED` (🟦 OI-19). `homogeneity_diagnostics` (KS dua sampel) hanya peringatan.
- **AC:** AC-08.1 `sufficiency_tier(n, m, None) == "UNCALIBRATED"`. AC-08.2 dengan ambang uji buatan test, ketiga tingkat lain tercapai. AC-08.3 `homogeneity_diagnostics` dua grup identik ⇒ `warning == False`; dua grup berjauhan ⇒ `True`.

#### FR-M1-09 — Operasi balance dan modal referensi `[K]` · S2
- **Rujukan:** FINAL 7.13, 17.23, OI-21.
- **Perilaku:** `balance_operations(deals)` melaporkan jumlah dan total deposit/withdrawal (`excluded_from_pnl = true`). `suggest_reference_capital(balance_now, deals)`: saran = saldo sekarang − Σ mutasi di jendela; bila hasil ≤ 0 (jendela memuat pendanaan awal) ⇒ **tidak ada saran, pengguna wajib mengisi manual**. Basis drawdown = modal referensi konstan.
- **AC:** AC-09.1 total P&L bucket tidak berubah oleh deposit/withdrawal (golden `test_pipeline` bagian 1). AC-09.2 jendela memuat pendanaan awal ⇒ tanpa saran (golden `test_pipeline` bagian 5). AC-09.3 sumber modal tercatat (`source`).

#### FR-M1-10 — Waktu server → UTC `[K]`+[S] · S2
- **Rujukan:** FINAL 7.14, 17.24, OI-20. **Modul:** `data/servertime.py`.
- **Perilaku:** aturan `fixed`, `zone`, `ny_close_plus7`; `detect_server_offset_hours` membulatkan ke 0,5 jam; jam ambigu/tak ada ⇒ `NaT` (dihitung dan dilaporkan). Deteksi `auto` dari terminal **belum** ada (M3). `file_import` tidak punya `ServerClock`, jadi di M1 mode `auto` tanpa `ServerClock` **tidak boleh menebak**: pipeline mencatat peringatan di `warnings`, mengisi `ledger.server_time.verified_against_terminal = false` dan `detected_offset_hours = null`, dan menyarankan memilih `fixed`/`zone`/`ny_close_plus7`. Perilaku persisnya adalah keputusan agen (**S**) yang dijelaskan di PR.
- **AC:** AC-10.1 `server_to_utc(2026-03-15 12:00, ny_close_plus7)` = `09:00` UTC dan `zone Europe/Athens` = `10:00` UTC (terverifikasi pada referensi; perbedaan DST AS/UE). AC-10.2 `detect_server_offset_hours(t + 7200 + 60, t) == 2.0`. AC-10.3 golden `test_final` (waktu server) lolos.

### Kelompok D: Sizing, edge, eksposur

#### FR-M1-11 — Diagnostik dan klasifikasi sizing `[K]` · S3
- **Rujukan:** FINAL 7.12, 17.20. **Modul:** `core/sizing.py`.
- **Perilaku:** per magic: `n_positions`, `distinct_lots`, `lot_median`, `lot_cv`, `spearman_lot_vs_prev_result`, `after_loss_vs_after_win_lot_ratio`; `classify_sizing` mengembalikan `detected_mode` ∈ `FIX_LOT | NEAR_FIXED | DYNAMIC_LOT`, `state_dependent` ∈ `True | False | None` (`None` = tak dapat ditentukan, mis. kurang dari `min_positions`), dan `direction` ∈ `up_after_loss | up_after_win | None`; satu-satunya aturan keras = lot identik di semua posisi ⇒ `FIX_LOT`. Ambang `SIZING_THR` (`cv_near_fixed` 0,05; `rho_abs` 0,2; `rho_p` 0,01; `ratio_after_loss` 1,25; `min_positions` 30) adalah **nilai sementara dari kode referensi (🟦, ditetapkan di E-15/E-18)**, bukan ambang final. `sizing_mismatch` untuk deklarasi pengguna yang tidak cocok.
- **AC:** AC-11.1 golden `test_final` (sizing) lolos. AC-11.2 data martingale sintetis ⇒ `state_dependent == True`. AC-11.3 deklarasi `FIX_LOT` pada data martingale ⇒ mismatch terdeteksi (golden `test_pipeline` bagian 4).

#### FR-M1-12 — Konversi lot ↔ `k`, validasi lot `[K]` · S3
- **Rujukan:** FINAL 7.12.5, 17.22, D-27, D-28. **Modul:** `core/lots.py`.
- **Perilaku:** lot minimum 0,01; **tanpa lot maksimum keras** (> `large_lot_warn` hanya peringatan); `lot*` = `floor_to_step(k* × reference_lot)` (pembulatan **ke bawah**).
- **AC:** AC-12.1 `validate_lot(0.005)` ⇒ `ok False` dengan error `lot_below_minimum_0.01`. AC-12.2 `validate_lot(100)` ⇒ `ok True`. AC-12.3 `floor_to_step(0.057) == 0.05`. AC-12.4 `lot_to_k(k_to_lot(k, r), r) <= k` untuk 1000 `k` acak. AC-12.5 golden `test_final` (lot) lolos.

#### FR-M1-13 — Kebijakan edge dan `k*` per kebijakan `[K]` · S4
- **Rujukan:** FINAL 10.4, 17.21, OI-26, D-29, D-30. **Modul:** `core/edge.py`.
- **Perilaku:** kebijakan `retain`, `shrink` (draw), `shrink_point`, `zero`, `custom` (`custom_mu` dari pengguna); `edge_stats` (μ̂, λ shrinkage); `edge_dependence(k_live, ks)`; `μ̂ ≤ 0` ⇒ semua varian titik identik. Judul kebijakan: `shrink` default; bila `state_dependent` dan kebijakan `shrink`, headline beralih ke `zero` dengan alasan `sizing_state_dependent_auto_switch_to_zero` (perilaku `_headline_policy` di pipeline referensi).
- **AC:** AC-13.1 golden `test_final` (edge policy) lolos, termasuk urutan `k*_zero ≤ k*_shrink_point ≤ k*_retain` dan monotonisitas pathwise terhadap drift. AC-13.2 `μ̂ ≤ 0` ⇒ varian titik sama. AC-13.3 tes negatif: kebijakan tak dikenal ⇒ `ValueError`.

#### FR-M1-14 — Kurva eksposur dan solusi `k*` `[K]` · S4
- **Rujukan:** FINAL 10.2, 17.16. **Modul:** `core/exposure.py`.
- **Perilaku:** `P(DD>X%)` per faktor `k` dengan **common random numbers**; `solve_exposure_limit` mencari `k*` terbesar dengan P ≤ α lewat bisection pada `[k_lo, k_hi]`; status `OK` atau `CAPPED_AT_K_HI` dan sejenisnya.
- **AC:** AC-14.1 `P(DD>x)` tidak menurun terhadap `k` (cek pada grid, seed tetap). AC-14.2 konsistensi `k*`: batas atas CI di `k*` ≤ α dan di `k*·1,15` > α (FINAL 18.6). AC-14.3 grid batas atas yang tak pernah melampaui α ⇒ status `CAPPED_AT_K_HI`, bukan error diam.

#### FR-M1-15 — Nested loop paralel dan CI batch means `[K]` · S4
- **Rujukan:** FINAL 12.4, 17.17; NFR-01, NFR-09. **Modul:** `core/parallel.py`.
- **Perilaku:** B outer draw, tiap draw memiliki `SeedSequence` anak sendiri; hasil **tidak bergantung jumlah worker**; harus aman `spawn` (fungsi tugas di tingkat modul; pemanggil dilindungi `if __name__ == "__main__":`); `batch_means_ci` pada level outer draw.
- **AC:** AC-15.1 `run_nested_parallel(..., workers=1)` dan `workers=3` menghasilkan nilai identik (bit per bit) pada seed sama. AC-15.2 (D5) idem untuk `workers=2`. AC-15.3 test dijalankan di bawah `multiprocessing.set_start_method("spawn")` pada Linux. **Windows = SPK-02 (belum teruji).**

#### FR-M1-16 — Drawdown mengambang (MTM) dari bar `[K]` · S5
- **Rujukan:** FINAL 7.15, 10.6, 17.25, OI-25, OI-13. **Modul:** `core/floating.py`.
- **Perilaku:** `floating_series(pos, bars, contract_size, fx_to_account=1.0)` mengikuti FINAL 7.15: bar `b` memuat waktu `t` bila `waktu_bar[b] ≤ t < waktu_bar[b+1]`; `floating_close` pada **penutupan** bar; `floating_worst` memakai harga terburuk di dalam bar (Low untuk buy, High untuk sell; konservatif, OI-13); P&L terealisasi masuk tepat sekali di bar tutup. `mtm_bucket` menghasilkan pasangan harian `(delta, trough)` (bar akhir pekan digeser ke Senin); `simulate_cum_mtm` melakukan bootstrap atas pasangan itu dan menghasilkan kumulatif berselang-seling `[0, dip1, akhir1, dip2, akhir2, ...]` (FINAL 10.6). Aktif bila `floating.mode = estimate_m15` **dan** bucket 1D; `floating.mode = off` ⇒ peringatan eksplisit di `warnings`; `recorder` **bukan** M1 (M4). Hasil diberi label `ESTIMATE` dan **bukan equity riil** (SPK-05, E-17).
- **AC:** AC-16.1 golden `test_final` (floating, hitungan tangan) lolos. AC-16.2 `floating_series` sama dengan implementasi brute force (600 bar × 60 posisi; ada di golden). AC-16.3 Σ delta MTM = ekuitas akhir (P&L akhir pekan tidak hilang). AC-16.4 DD jalur berselang-seling ≥ DD jalur tanpa dip untuk semua path, dan `k*` dengan MTM ≤ `k*` tanpa MTM (golden `test_pipeline` bagian 2). AC-16.5 `floating.mode = off` ⇒ `ledger.floating_pnl.included == false` dan satu entri di `warnings`.

#### FR-M1-17 — Skema parameter tunggal dan validator `[K]` · S6
- **Rujukan:** FINAL 16.3–16.6, 17.26; A01 A5.5; NFR-03. **Modul:** `config/validator.py`, `schemas/param_schema.json`.
- **Perilaku:** `schemas/param_schema.json` = gabungan `param_schema.json` (47 parameter, 8 aturan) dan `param_schema_addendum.json` (24 parameter, 2 aturan) dari kit → **71 parameter, 10 aturan**, versi `mc-params/0.4.0`. Kit menyertakan hasil gabungan siap pakai (`param_schema_merged_v04.json`) sebagai **rujukan**; agen menyalinnya ke `schemas/param_schema.json` hanya bila AC-17.1 dan AC-17.2 lolos. `validate_config` mengembalikan `ok, errors, warnings, effective, changed_from_default, ignored_inactive`; satu simbol; lot min 0,01 tanpa maksimum; `horizon: trades` hanya di mode pembanding; pagar keras = error, selebihnya = peringatan (D-27, D-20); parameter tak aktif diabaikan dan dilaporkan.
- **AC:** AC-17.1 `len(params) == 71` dan `len(rules) == 10` (`pytest tests/config/test_schema_merge.py`). AC-17.2 golden `test_schema` lolos **tanpa perubahan** (terverifikasi pada kit dengan skema gabungan). AC-17.3 NFR-03: tes menambah parameter uji ke salinan skema ⇒ muncul pada `effective` tanpa mengubah kode. AC-17.4 config tanpa `symbol` ditolak; dua simbol ditolak. AC-17.5 `config_sample.json` lolos validator.

#### FR-M1-18 — Penulis report, artefak, provenance `[K]+[S]` · S7
- **Rujukan:** FINAL 14.1–14.5, 17.19; NFR-02. **Modul:** `report/writer.py`.
- **Kesenjangan referensi (terverifikasi):** `run_ledger_pipeline` di kit hanya mengisi **12 dari 20** kunci report: `schema_version, illustrative_placeholder, created_utc, scope, config, question, ledger, sizing, assumptions, results, validation, validity`. **Tidak ada:** `report_id, provenance, volatility_model, estimate_uncertainty, model_risk, usage_scope, warnings, forecast`; dan di dalam `ledger` tidak ada `strategy_id, tags, pooling, server_time, homogeneity_diagnostics`. Kunci yang hilang adalah pekerjaan **S** (bentuknya mengikuti contoh FINAL 14.3 dan A01 A5.3). Prinsip FINAL 14.1: field belum terisi bernilai `null` atau status `NOT_RUN`, **tidak dihapus**; NaN/Inf ditulis `null`; blok Mode P (`volatility_model`, `model_risk`) berisi `used: false` / `NOT_RUN` di M1.
- **Perilaku:** `write_report` menulis JSON multi-baris (`indent=2`, urutan kunci stabil). Layout run: `runs/<id>/{report.json, manifest.json, ledger.json, calibration.json, validation.json, config.json, raw/<id>_equity.npy}` (FINAL 14.5; raw `float32`). `provenance` meniru contoh FINAL 14.3: `engine_version`, `python`, `libraries`, `ecosystems`, `master_seed`, `seed_policy`, `parallel`, `dataset`; ditambah **`blueprint_hashes`** (hash FINAL dan Addendum dari `docs/blueprint/SHA256SUMS`; penambahan aditif oleh PRD ini). `illustrative_placeholder = false` pada report hasil run nyata. `report_id` dan `created_utc` hanya ada di report dan dikecualikan dari perbandingan determinisme.
- **AC:** AC-18.1 report dapat di-parse dengan `json.loads(..., parse_constant=raise)` (tidak ada `NaN`/`Infinity`). AC-18.2 semua berkas layout 14.5 ada setelah `mclab run`. AC-18.3 `provenance` memuat kunci `engine_version, python, libraries, master_seed, seed_policy, parallel, dataset, blueprint_hashes`; `config.config_hash` sama dengan `config_hash(effective)`. AC-18.4 raw `.npy` bertipe `float32`. AC-18.5 dua run dengan seed dan data sama menghasilkan report yang sama setelah menghapus `report_id`, `created_utc`, dan durasi.

#### FR-M1-19 — Slot `forecast`, `usage_scope`, validator struktur report `[S]` · S7
- **Rujukan:** A01 A5.1–A5.2, D-54; FINAL 14.7. **Modul:** `report/writer.py`, `schemas/report_required_keys.json`.
- **Perilaku:** `schema_version = "mc-report/0.4.0"`; `forecast = {"status": "NOT_AVAILABLE", "reason": "mode_f_not_enabled"}` selalu ada; `usage_scope` sesuai tabel A5.2 baris pertama: `intended_use = [risk_estimation, exposure_bounds, robustness_audit]`, `not_for = [direction_prediction, entry_signal]`, `direction_information = "none"`. `validate_report_structure(report)` memeriksa kunci wajib (§5), tipe, dan aturan `usage_scope` (menandai `direction_forecast` tanpa `forecast.directional_skill.status == DEMONSTRATED` ⇒ gagal). Report **bebas keputusan** (tidak ada teks LONG/SHORT/WAIT; P15).
- **AC:** AC-19.1 report dari pipeline lolos `validate_report_structure`. AC-19.2 report dengan `direction_forecast` di `intended_use` dan `forecast = NOT_AVAILABLE` **gagal** (tes negatif). AC-19.3 menghapus satu kunci wajib ⇒ gagal dengan pesan menyebut kuncinya. AC-19.4 `grep -R "LONG\|SHORT" ` pada report contoh tidak menemukan keputusan (tes teks). AC-19.5 `report_sample_v04.json` dari kit lolos validator (`illustrative_placeholder = true` diizinkan hanya pada contoh).

#### FR-M1-20 — Pipeline Mode L end-to-end `[K]` · S7
- **Rujukan:** FINAL 8.3, 17.29, 6. **Modul:** `pipeline.py`.
- **Perilaku:** S0b ledger → S0c sizing → blok waktu → edge policy → `k*` per kebijakan (α ∈ {0,01, α pengguna, 0,10}) → floating (opsional) → report lengkap (kesenjangan 12 → 20 kunci: FR-M1-18). Tidak menyentuh jaringan atau broker. Konfigurasi tidak valid ⇒ `ValueError` berisi daftar error. `emit` (callback telemetry, opsional) dipanggil pada tiap tahap (FR-M1-22). Bagian ledger yang belum diisi referensi (`strategy_id`, `tags`, `pooling`, `server_time`, `homogeneity_diagnostics`) diisi dari FR-M1-06..10 dan 08 (S).
- **AC:** AC-20.1 golden `test_pipeline` lolos (dengan GX-01, GX-02). AC-20.2 `rep["results"]["exposure_analysis"]["exposure_limit"]["by_policy"][p]["alpha_0.05"]` memuat `k_star` dan `lot_star` untuk tiap kebijakan `p` (jalur ini dipakai golden). AC-20.3 impor `mclab` (kecuali `mclab.data.connectors` masa depan) tidak membuka jaringan: tes statis memeriksa tidak ada impor `socket`, `http`, `urllib`, `requests`, `MetaTrader5` di `core/`, `data/ledger.py`, `pipeline.py`. AC-20.4 simbol di config yang tidak ada di deal ⇒ error yang jelas, bukan report kosong. AC-20.5 setiap kunci level atas §5 ada di report (`validate_report_structure`).

#### FR-M1-21 — CLI `[K]+[S]` · S7, S8
- **Rujukan:** FINAL 17.29; PRD-00 AGENTS §7. **Modul:** `cli.py`, `__main__.py`.
- **Perilaku:** `mclab run CONFIG --deals CSV [--bars CSV] [--schema PATH] [--out PATH] [--paths N] [--balance-now X]`; `mclab validate-config CONFIG` (cetak hasil validator; kode keluar 0 bila ok, 2 bila tidak); `mclab gate REPORT --live LIVE_JSON` (cetak keputusan + alasan; FR-M1-23/24); `mclab bench` (FR-M1-25). `python -m mclab` setara. Kegagalan ⇒ kode keluar ≠ 0 **dan** journal `FAILED` (NFR-04).
- **AC:** AC-21.1 `mclab run config_sample.json --deals <fixture> --out <tmp>/report.json` membuat report valid (GX-02). AC-21.2 `mclab validate-config` pada config rusak ⇒ kode 2. AC-21.3 `mclab gate` pada report + live fixture ⇒ keputusan `PASS|WAIT` (v0.3) atau `LONG|SHORT|WAIT` (v0.4) dan kode 0. AC-21.4 `mclab --help` memuat keempat subperintah.

#### FR-M1-22 — Telemetry dan journal `[S]` · S7
- **Rujukan:** FINAL 16.7; NFR-04, NFR-10. **Modul:** `report/journal.py`.
- **Perilaku:** telemetry = fungsi `emit({"stage": ..., "pct": ..., "msg": ...})` dengan tahap `LOADING_DATA`, `ASSEMBLING`, `SIMULATING`, `REPORTING`, `DONE`/`FAILED`. Journal `runs/journal.jsonl`: **satu baris JSON per job**, juga untuk job gagal: `{job_id, config_hash, symbol, state, started_utc, ended_utc}` (+ `duration_s`, NFR-08). Penulisan append-only; baris rusak tidak menghentikan pembacaan.
- **AC:** AC-22.1 run sukses ⇒ satu baris `state = DONE`. AC-22.2 run gagal (config invalid) ⇒ satu baris `state = FAILED` dengan `msg`. AC-22.3 urutan tahap yang dipancarkan = urutan di atas (tes dengan callback perekam). AC-22.4 dua run berurutan ⇒ dua baris, tiap baris JSON valid.

#### FR-M1-26 — Ledger sintetis (fallback) `[S]` · S7
- **Rujukan:** FINAL 7.7, 7.8. **Modul:** `data/synthetic.py`.
- **Perilaku:** FINAL 7.7: ledger sintetis adalah **tambahan asumsi, bukan data**; tidak boleh dicampur dengan ledger nyata; `ledger.data_origin ∈ {"real", "synthetic"}` (`"mixed"` **ditolak**); report berbasis sintetis berstatus "asumsi" dan gerbang otomatis WAIT. Kegunaan sah: eksplorasi *what-if* dan Known-Truth Lab (M5). **Tidak ada kode referensi dan FINAL tidak menetapkan bentuk konfigurasinya**: agen merancang parameter generator (mis. jumlah trade, win rate, rasio payoff, sebaran P&L per lot, seed), **menjelaskan keputusannya di PR**, dan setiap parameter baru dicatat sebagai CR bila masuk ke `param_schema.json`. Fungsi ini juga dipakai `mclab bench` (FR-M1-25).
- **AC:** AC-26.1 generator dengan seed tetap reproduksibel (dua panggilan identik). AC-26.2 report dari ledger sintetis memuat `data_origin = "synthetic"`. AC-26.3 gerbang v0.3 pada report itu ⇒ `WAIT` dengan alasan `data_origin_not_real`. AC-26.4 `data_origin = "mixed"` ditolak (tes negatif).

### Kelompok F: Gerbang dan benchmark

#### FR-M1-23 — Gerbang v0.3 (izin risiko) `[K]` · S8
- **Rujukan:** FINAL 15.1–15.5, 15.3. **Modul:** `gate/v03.py`.
- **Perilaku:** semua aturan pada tabel FINAL 15.2 (WAIT bila simbol beda, counterfactual, tail tak andal, validity STALE/INVALID, `data_origin ≠ real`, tier REJECT/LOW_CONFIDENCE/UNCALIBRATED, validasi wajib belum PASS, `k` live > `k*` headline, limit/eksposur live tidak ada, DD live > p99; flag untuk demo, AGING, edge-dependent, status limit ≠ OK, DD live > p95, perbandingan tak setara). **Counterfactual tidak pernah PASS.** Gerbang membaca **berkas report** (dict dari JSON), bukan objek memori (D-24). Cost-hurdle belum ada (H5, OI-12). Angka toleransi 0,25 adalah nilai kode referensi (🟦 dibekukan di M5).
- **AC:** AC-23.1 golden `test_gate_v03` (S1–S11) lolos tanpa perubahan. AC-23.2 untuk 100 kombinasi `lot` dan `drawdown_pct` acak ber-seed pada report dengan `risk_scope = signal_only_counterfactual`, keputusan tidak pernah `PASS` (golden hanya menguji tiga nilai lot). AC-23.3 `gate/v03.py` tidak mengimpor `mclab.core`.

#### FR-M1-24 — Gerbang v0.4 (LONG/SHORT/WAIT) `[K]` · S8
- **Rujukan:** A01 A6, A9.7, invarian I-1..I-6. **Modul:** `gate/v04.py`.
- **Perilaku:** dua lapis: lapis 1 = v0.3 (izin risiko); lapis 2 = arah dari blok `forecast`. Bila `forecast` = `NOT_AVAILABLE` ⇒ `forecast_missing` ⇒ **WAIT** dan seluruh hasil lapis 1 tetap berlaku. Gerbang **tidak** mengirim order dan tidak terhubung ke EA (D-36/D-50). Angka aturan 🟦 (`registered_utc` dibekukan sebelum melihat hasil; M5/M6).
- **AC:** AC-24.1 golden `test_gate_v04` (F1–F12 dan invarian) lolos tanpa perubahan. AC-24.2 report 0.4.0 dari pipeline M1 (`forecast = NOT_AVAILABLE`) ⇒ keputusan `WAIT`, alasan memuat `forecast_missing`. AC-24.3 invarian I-1 (A01: arah tidak pernah melonggarkan `k*`): untuk report yang lapis 1-nya `WAIT` (eksposur live di atas `k*`, atau `risk_scope = signal_only_counterfactual`), keputusan v0.4 tidak pernah `LONG`/`SHORT`, apa pun isi `forecast` (golden `test_gate_v04` menguji kasus eksposur di atas batas; kasus counterfactual ditambahkan sebagai tes baru dan telah diverifikasi pada kode kit).

#### FR-M1-25 — Harness benchmark E-12 `[S]` · S9
- **Rujukan:** FINAL 18.1, 18.3; E-12; SPK-08; NFR-08. **Modul:** `bench.py` (dipanggil dari `cli`).
- **Perilaku:** `mclab bench [--paths N ...]` menjalankan Mode L pada ledger sintetis berukuran bertingkat (mis. 1k, 5k, 20k path; ukuran dikonfigurasi) dengan 1/2/3 worker; mencatat waktu dinding, puncak memori, dan versi pustaka ke `runs/bench-<tanggal>.json`. **Tidak ada ambang lulus/gagal** sampai E-12 selesai; hasil mencantumkan spesifikasi mesin (CPU, RAM). Target perangkat pemilik: i3-10105 / 16 GB (D-17).
- **AC:** AC-25.1 `mclab bench --paths 2000` selesai dan menulis berkas JSON valid. AC-25.2 berkas memuat `wall_s`, `peak_rss_mb`, `workers`, `n_paths`, `python`, `numpy`. AC-25.3 hasil numerik report benchmark identik antar 1 vs 3 worker (determinisme). **Angka kinerja pada mesin pemilik = SPK-08 (belum ada).**

---

---

## 5. Kontrak Struktur Report (`schemas/report_required_keys.json`)

Berkas ini ditulis agen pada slice S7 dan dibaca oleh `validate_report_structure` (FR-M1-19). Isi minimum (agen boleh menambah kunci wajib, **tidak** boleh mengurangi):

```json
{
  "schema_version": "mc-report/0.4.0",
  "top_level": [
    "schema_version", "illustrative_placeholder", "report_id", "created_utc",
    "scope", "provenance", "config", "question", "ledger", "sizing",
    "assumptions", "volatility_model", "results", "estimate_uncertainty",
    "model_risk", "validation", "validity", "usage_scope", "warnings", "forecast"
  ],
  "nested": {
    "scope": ["symbol", "single_symbol", "risk_scope", "account_mode"],
    "ledger": ["data_origin", "unit_of_resampling", "pnl_unit", "assembly_counts",
               "balance_operations", "server_time", "data_sufficiency", "floating_pnl"],
    "sizing": ["tail_reliability", "evaluation_lot", "reference_lot", "unit", "per_strategy"],
    "results": ["exposure_analysis"],
    "validity": ["status"],
    "usage_scope": ["intended_use", "not_for", "direction_information"],
    "forecast": ["status"]
  },
  "enums": {
    "ledger.data_origin": ["real", "synthetic"],
    "forecast.status": ["OK", "NOT_AVAILABLE", "DEGRADED"],
    "usage_scope.direction_information": ["none", "ea_audit", "model"]
  }
}
```

Dasar: 20 kunci level atas = kunci `report_sample_v04.json` (terverifikasi); kunci bersarang = yang dibaca golden `test_pipeline` dan gerbang v0.3/v0.4. Kunci `illustrative_placeholder` bernilai `false` pada report run nyata.

---

## 6. Matriks Traceability (FR ↔ rujukan ↔ golden ↔ tes)

Tabel ini **dibangkitkan** oleh skrip validasi PRD dari judul FR di §4 (kolom Jenis/Slice) dan harus dipertahankan mutakhir oleh agen di `docs/traceability-M1.md` (satu baris per FR: berkas tes baru dan hasil).

| FR | Judul | Jenis | Slice | Rujukan desain | Golden | Tes baru (saran) | AC |
|---|---|---|---|---|---|---|---|
| FR-M1-01 | Bootstrap repositori | [S] | S0 | PRD-00 §4, §5, §6; NFR-05, NFR-11 | — | `tests/static/test_repo.py` | AC-01.1..01.5 |
| FR-M1-02 | Integrasi golden test | [S] | S0 (kerangka), tiap slice (membuka) | PRD-00 §7.3 | (semua golden) | `tests/static/test_golden_diff.py` | AC-02.1..02.3 |
| FR-M1-03 | Drawdown | [K] | S1 | FINAL 17.2, 11 | — | `tests/core/test_drawdown.py` | AC-03.1..03.3 |
| FR-M1-04 | Bootstrap stasioner, panjang blok, peluang dengan CI | [K] | S1 | FINAL 17.3 (hanya bagian *stationary*), 17.7, 17.15, 9.2 | — | `tests/core/test_bootstrap.py` | AC-04.1..04.5 |
| FR-M1-05 | RNG, seed, hash, serialisasi | [K]+[S] | S1 | FINAL 17.1, 17.14, 17.19; NFR-01 | — | `tests/core/test_hashing.py` | AC-05.1..05.4 |
| FR-M1-06 | Kontrak data E2 dan konektor `file_import` | [S]+[K] | S2 | FINAL 7.17, 17.29; PRD-00 §6 | — | `tests/data/test_file_import.py` | AC-06.1..06.4 |
| FR-M1-07 | Perakitan ledger, tumpang tindih, bucket | [K] | S2 | FINAL 7.4, 7.5, 17.13 | `test_final` (bucket per-lot) | `tests/data/test_ledger.py` | AC-07.1..07.5 |
| FR-M1-08 | Kecukupan data, homogenitas | [K] | S2 | FINAL 7.6, 17.14, OI-19 | — | `tests/data/test_sufficiency.py` | AC-08.1..08.3 |
| FR-M1-09 | Operasi balance dan modal referensi | [K] | S2 | FINAL 7.13, 17.23, OI-21 | `test_final` (balance); `test_pipeline` §1, §5 | `tests/data/test_balance.py` | AC-09.1..09.3 |
| FR-M1-10 | Waktu server → UTC | [K]+[S] | S2 | FINAL 7.14, 17.24, OI-20 | `test_final` (waktu server) | `tests/data/test_servertime.py` | AC-10.1..10.3 |
| FR-M1-11 | Diagnostik dan klasifikasi sizing | [K] | S3 | FINAL 7.12, 17.20 | `test_final` (sizing); `test_pipeline` §4 | `tests/core/test_sizing.py` | AC-11.1..11.3 |
| FR-M1-12 | Konversi lot ↔ `k`, validasi lot | [K] | S3 | FINAL 7.12.5, 17.22, D-27, D-28 | `test_final` (lot); `test_schema` §3 | `tests/core/test_lots.py` | AC-12.1..12.5 |
| FR-M1-13 | Kebijakan edge dan `k*` per kebijakan | [K] | S4 | FINAL 10.4, 17.21, OI-26, D-29, D-30 | `test_final` (edge policy) | `tests/core/test_edge.py` | AC-13.1..13.3 |
| FR-M1-14 | Kurva eksposur dan solusi `k*` | [K] | S4 | FINAL 10.2, 17.16 | `test_final` (k* per kebijakan); `test_pipeline` | `tests/core/test_exposure.py` | AC-14.1..14.3 |
| FR-M1-15 | Nested loop paralel dan CI batch means | [K] | S4 | FINAL 12.4, 17.17; NFR-01, NFR-09 | — | `tests/determinism/test_parallel.py` | AC-15.1..15.3 |
| FR-M1-16 | Drawdown mengambang (MTM) dari bar | [K] | S5 | FINAL 7.15, 10.6, 17.25, OI-25, OI-13 | `test_final` (floating, mtm); `test_pipeline` §2 | `tests/core/test_floating.py` | AC-16.1..16.5 |
| FR-M1-17 | Skema parameter tunggal dan validator | [K] | S6 | FINAL 16.3–16.6, 17.26; A01 A5.5; NFR-03 | `test_schema` | `tests/config/test_schema_merge.py` | AC-17.1..17.5 |
| FR-M1-18 | Penulis report, artefak, provenance | [K]+[S] | S7 | FINAL 14.1–14.5, 17.19; NFR-02 | `test_pipeline` | `tests/report/test_writer.py` | AC-18.1..18.5 |
| FR-M1-19 | Slot `forecast`, `usage_scope`, validator struktur report | [S] | S7 | A01 A5.1–A5.2, D-54; FINAL 14.7 | — | `tests/report/test_structure.py` | AC-19.1..19.5 |
| FR-M1-20 | Pipeline Mode L end-to-end | [K] | S7 | FINAL 8.3, 17.29, 6 | `test_pipeline` | `tests/integration/test_pipeline.py` | AC-20.1..20.5 |
| FR-M1-21 | CLI | [K]+[S] | S7, S8 | FINAL 17.29; PRD-00 AGENTS §7 | `test_pipeline` §6 | `tests/e2e/test_cli.py` | AC-21.1..21.4 |
| FR-M1-22 | Telemetry dan journal | [S] | S7 | FINAL 16.7; NFR-04, NFR-10 | — | `tests/report/test_journal.py` | AC-22.1..22.4 |
| FR-M1-26 | Ledger sintetis (fallback) | [S] | S7 | FINAL 7.7, 7.8 | — | `tests/data/test_synthetic.py` | AC-26.1..26.4 |
| FR-M1-23 | Gerbang v0.3 (izin risiko) | [K] | S8 | FINAL 15.1–15.5, 15.3 | `test_gate_v03` | `tests/gate/test_v03.py` | AC-23.1..23.3 |
| FR-M1-24 | Gerbang v0.4 (LONG/SHORT/WAIT) | [K] | S8 | A01 A6, A9.7, invarian I-1..I-6 | `test_gate_v04` | `tests/gate/test_v04.py` | AC-24.1..24.3 |
| FR-M1-25 | Harness benchmark E-12 | [S] | S9 | FINAL 18.1, 18.3; E-12; SPK-08; NFR-08 | — | `tests/e2e/test_bench.py` | AC-25.1..25.3 |

**Cara baca.** *Golden* = tes referensi yang sudah ada di kit (tidak boleh diubah). *Tes baru* = berkas yang **ditulis agen** bersama kodenya; nama berkas boleh disesuaikan, tetapi setiap AC harus dapat ditunjuk ke satu fungsi tes.

---

## 7. Rencana Slice (S0–S9)

Satuan kerja = **slice** (bukan hari atau minggu; D-58). Tiap slice diakhiri `scripts/check` hijau + laporan slice (format AGENTS.md §5) + persetujuan sebelum slice berikutnya (PRD-00 §10.2).

| Slice | Isi | FR | Golden yang dibuka (hapus dari `collect_ignore`) | Keluaran utama |
|---|---|---|---|---|
| **S0** | Bootstrap repo, kerangka golden, `reference/`, docs/blueprint + hash | 01, 02 | — (kerangka) | Repo hijau; `PORTING.md` awal |
| **S1** | Primitif inti: drawdown, bootstrap, RNG/hash | 03, 04, 05 | — | `core/{drawdown,bootstrap,hashing}.py` + tes |
| **S2** | Lapisan data: kontrak, `file_import`, ledger, balance, waktu server, kecukupan | 06, 07, 08, 09, 10 | bagian ledger/balance/waktu dari `test_final` (lihat catatan) | `data/*` + tes |
| **S3** | Sizing dan lot | 11, 12 | `test_final` (sizing, lot) | `core/{sizing,lots}.py` |
| **S4** | Edge, eksposur, nested paralel | 13, 14, 15 | `test_final` (edge policy) | `core/{edge,exposure,parallel}.py`; tes determinisme worker |
| **S5** | Drawdown mengambang | 16 | `test_final` (floating, mtm) → **`test_final` lengkap lolos** | `core/floating.py` |
| **S6** | Skema 71 parameter + validator | 17 | `test_schema` | `schemas/param_schema.json`, `config/validator.py` |
| **S7** | Report 0.4.0, slot forecast, pipeline, CLI `run`/`validate-config`, journal/telemetry, ledger sintetis | 18, 19, 20, 21, 22, 26 | `test_pipeline` (+GX-01, GX-02) | `mclab run` end-to-end |
| **S8** | Gerbang v0.3 dan v0.4, CLI `gate` | 23, 24, 21 | `test_gate_v03`, `test_gate_v04` | `mclab gate` |
| **S9** | Benchmark, determinisme menyeluruh, dokumentasi, penutupan | 25 + DoD | — | `mclab bench`; `docs/closure-M1.md` |

**Catatan S2 dan `test_final`.** `test_final.py` adalah **satu berkas** yang menguji sizing, bucket, edge, lot, balance, waktu server, dan floating. Karena slice membukanya bertahap, agen **memecah berkas itu menjadi beberapa berkas golden per area** (`test_final_ledger.py`, `test_final_sizing.py`, ...) sebagai bentuk "pembungkus fungsi" yang diizinkan, dengan syarat tiap blok `assert` dipindahkan **utuh** dan pemecahan dicatat di `PORTING.md`. Setelah S5, seluruh blok asal sudah hidup kembali.

**Isi laporan slice** (diulang dari AGENTS.md §5): FR yang diselesaikan, AC yang lulus (nomor), golden yang dibuka, penyimpangan/CR (bila ada), hal yang dijalankan di luar `scripts/check`, dan hal yang tidak yakin.

---

## 8. Rencana Tes dan Integrasi Golden

### 8.1 Lapisan tes M1

| Lapisan | Lokasi | Isi |
|---|---|---|
| Golden | `tests/golden/` | Dari kit; aturan PRD-00 §7.3 |
| Unit/invarian | `tests/core/`, `tests/data/`, `tests/config/`, `tests/report/`, `tests/gate/` | AC per FR; invarian FINAL 18.6 |
| Integrasi | `tests/integration/` | ledger → sizing → exposure → report pada fixture |
| End-to-end | `tests/e2e/` | `mclab run` lalu `mclab gate` via `subprocess` |
| Determinisme | `tests/determinism/` | seed sama; 1 vs 2 vs 3 worker |
| Statis | `tests/static/` | tidak ada impor jaringan di `core/`; `core/` tidak mengimpor lapisan lain; tidak ada `except: pass` |

### 8.2 Invarian FINAL 18.6 yang wajib punya tes di M1
Shuffle-total *(M5; dilewati)*; seed sama ⇒ identik; seed sama + worker beda ⇒ identik; DD ≥ 0; Σ P&L posisi = Σ P&L deal; Σ P&L bucket = Σ P&L posisi; `P(DD>x)` tidak menurun di `k`; `k*` konsisten (CI); drift pathwise monoton; urutan `k*` varian titik; `μ̂ ≤ 0` ⇒ varian titik identik; lot manual (0,005 ditolak, ≥ 0,01 diterima); Σ delta MTM = equity akhir; DD berselang-seling ≥ tanpa dip; counterfactual tidak pernah PASS; form vs validator dari skema yang sama *(M2; di M1 cukup skema tunggal, NFR-03)*; JSON report valid tanpa NaN/Inf. Invarian Mode P (GBM drag, label-swap) = M5.

**Peta ke komponen validasi FINAL 13.1.** M1 menutup **V7** (integritas ledger), **V8** (deteksi sizing), **V9** (invarian edge/eksposur) dan **V11** (validator konfigurasi) pada data sintetis. **V10** (rekonsiliasi floating) dan **V12** (waktu server, balance) baru ditutup **pada data sintetis**; pencocokan dengan data nyata/terminal = E-15 (M3) dan E-17 (M4–M5). V1–V6 = M5.

### 8.3 Fixture
Fixture data berasal dari **generator sintetis** di kit (`make_data` di golden `test_pipeline`) dan `config_sample.json`. Agen **tidak** memakai data akun nyata di repo (NFR-05). Pemilik menjalankan data nyata sendiri di luar repo (PRD-00 §13).

---

## 9. Risiko dan Pertanyaan Terbuka M1

| # | Risiko / hal belum jelas | Dampak | Mitigasi |
|---|---|---|---|
| R-1 | Pemecahan monolit mengubah perilaku diam-diam | Angka `k*` bergeser | Golden + AC-02.2 (diff `assert`); jangan refaktor logika saat memecah |
| R-2 | Kesenjangan report 12 → 20 kunci dianggap kecil | Report tidak lengkap, gerbang salah baca | FR-M1-18/19 menyebut kesenjangan eksplisit; `validate_report_structure` |
| R-3 | Agen mengubah `assert` golden agar lolos | Regresi tak terdeteksi | AGENTS.md §3; AC-02.2; tinjauan PRD-00 §10.3 |
| R-4 | Versi pustaka berbeda (numpy 2.5, pandas 3.0, scipy 1.18) memberi angka sedikit beda | Golden gagal tanpa bug | Kunci `requirements.lock` ke versi kit; selisih = temuan, laporkan |
| R-5 | `spawn` di Windows (SPK-02) | Determinisme/hang | Kode aman `spawn` sejak awal (AC-15.3); verifikasi Windows di M3 |
| R-6 | Ambang 🟦 (kecukupan data, toleransi gerbang, `registered_utc`) | Terkesan sudah final | Tetap `UNCALIBRATED`/nilai referensi berlabel; jangan menetapkan angka baru |
| R-7 | Generator sintetis (FR-26) tidak punya spesifikasi bentuk | Desain ad hoc | Jenis **S**: keputusan dijelaskan di PR; CR bila menyentuh skema parameter |
| R-8 | Benchmark tanpa ambang disalahartikan sebagai lulus/gagal | Optimasi prematur | FR-25: hanya mencatat; SPK-08 di mesin pemilik |
| R-9 | Mode `auto` waktu server tanpa terminal | Bucket bergeser | FR-10: tidak menebak; peringatan + saran memilih mode eksplisit |
| R-10 | `ruff` belum pernah dijalankan pada kode proyek ini | Aturan lint mengejutkan | Atur konfigurasi minimal di S0; catat di laporan S0 |

**Pertanyaan terbuka untuk pemilik (tidak memblokir M1):** (1) apakah modul `bench.py` perlu menulis ringkasan teks selain JSON; (2) apakah `mclab gate` perlu format keluaran JSON (`--json`) selain teks. Default bila tidak dijawab: keluaran teks ringkas + `--json` opsional (tambahan kecil, tidak mengubah kontrak).

---

## 10. Templat Prompt Awal untuk Agen

Salin ke sesi agen **setelah** `AGENTS.md`, PRD-00, PRD-M1, blueprint, dan kit ada di repo:

```
Kamu mengerjakan Milestone M1 (Lab Core) proyek mclab.
Baca berurutan: AGENTS.md, docs/prd/PRD-00 Master.md, docs/prd/PRD-M1 Lab Core.md.
FINAL dan Addendum A01 di docs/blueprint/ adalah READ-ONLY. Kode referensi dan golden ada di reference/.

Mulai dari Slice S0 saja. Sebelum menulis kode, kirim RENCANA slice: berkas yang akan dibuat/diubah,
FR dan AC yang dicakup, dan hal yang kamu tidak yakin. Tunggu persetujuan.
Setelah disetujui: tulis kode dan tes bersamaan, jalankan scripts/check sampai hijau, lalu kirim
laporan slice (format AGENTS.md bagian 5). Jangan mulai slice berikutnya sebelum disetujui.

Aturan keras: jangan ubah assert/seed/toleransi golden; jangan tambah dependensi, parameter, endpoint, atau
field report tanpa Change Request; berhenti dan laporkan bila dokumen bertentangan dengan kode.
Requirement bertanda [S]: jelaskan keputusan desainmu di laporan.
```

---

## 11. Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0.0 | 2026-12-09 | Draf pertama PRD-M1 untuk tinjauan pemilik: 26 FR, 10 slice, matriks traceability, kontrak struktur report |
