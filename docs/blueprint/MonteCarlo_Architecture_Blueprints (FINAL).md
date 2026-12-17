# Monte Carlo Simulation Lab — Architecture Blueprint (FINAL)

| Field | Nilai |
|---|---|
| Dokumen | `MonteCarlo_Architecture_Blueprints (FINAL).md` |
| Versi | **v1.1.0 — FINAL (baseline desain; errata pembingkaian + penunjuk Addendum A01)**; turunan DRAFT 02 (v0.2.0-draft) dan DRAFT 01 (v0.1.0-draft) |
| Tanggal | 2026-12-07 (errata v1.1.0); isi desain lapisan risiko per 2026-12-04 (keputusan terakhir dikonfirmasi 2026-12-03) |
| Status | **FINAL = baseline desain yang dibekukan.** Semua keputusan desain OI-01..OI-27 terkunci. Angka bertanda 🟦 sengaja menunggu eksperimen Fase 1–2 dan dibekukan sebelum Fase 4. **Belum ada eksperimen yang dijalankan pada data nyata milik pemilik proyek.** Perubahan hanya lewat change-control (Bagian 21.4). **v1.1.0 hanya mengoreksi pembingkaian** soal arah/drift (lihat catatan 7 dan Bagian 24); isi lapisan risiko yang sudah diuji tidak berubah |
| Ruang lingkup | Murni R&D Monte Carlo di ekosistem Python: logika, metodologi, implementasi, eksperimen. Integrasi ke sistem lain (mis. TradingOS) ditunda |
| Bahasa | Indonesia; istilah teknis tetap dalam bahasa Inggris |
| Skema | Report `mc-report/0.3.0` (Bagian 14) · Parameter `mc-params/0.3.0` (Bagian 16) |
| Dokumen pendamping | `MonteCarlo_Architecture_Blueprints - Addendum A01 (Mode F).md` (v1.0.0): lapisan **Forecast / Mode F**, keputusan D-43 dst., OI-28 dst., report `mc-report/0.4.0`, gerbang v0.4. **Bila bertentangan dengan dokumen ini, Addendum A01 yang berlaku** (Addendum A1) |
| Dasar pembaruan | Kesimpulan **OI-11 s/d OI-27** hasil diskusi 2026-12-02..03, ditambah keputusan: tiga ekosistem, FIX/DYNAMIC LOT, kebijakan edge tiga lapis, estimasi drawdown mengambang, `account_mode`, panel kontrol WebUI, horizon default = hari |

> **Catatan kejujuran dokumen ini.** Baca sebelum memakai angka atau kode apa pun di sini.
> 1. **Arti "FINAL".** Final = *desain lengkap dan terkunci*, bukan *terbukti*. Default disusun tanpa pernah melihat data milik pemilik proyek. Yang terkunci diberi pemicu buka-ulang (Bagian 21.4); yang bergantung angka ditandai 🟦.
> 2. Semua kode di Bagian 17 dan 15 (kecuali yang ditandai **tidak diuji**) sudah dijalankan di sandbox Linux pada **data sintetis atau ledger tiruan** sebagai uji kewarasan: `Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5, arch 9.0.0`. Itu bukan hasil riset dan bukan bukti pada data nyata.
> 3. **Belum pernah dijalankan:** ekstraksi dari terminal MT5 (17.12; paket `MetaTrader5` hanya jalan di Windows dengan terminal), Recorder EA MQL5 (17.28; **belum pernah dikompilasi**), perilaku `spawn` multiprocessing di Windows, deteksi offset server pada terminal nyata, dan kecocokan estimasi drawdown mengambang dengan equity nyata. Semuanya dibuktikan di E-15 dan E-17.
> 4. Semua angka dalam contoh JSON (Bagian 14) adalah **placeholder ilustrasi**.
> 5. **Urutan `k*` antar-kebijakan edge:** `k*_zero ≤ k*_shrink_point ≤ k*_retain` terbukti pathwise untuk varian titik dan diuji. Varian headline `shrink` (dengan draw posterior) **tidak dijamin** terurut terhadap `zero`: pada uji 14 dataset sintetis, `shrink` berada di bawah `zero` pada 6 dataset (efek ketidakpastian edge, Jensen). Ini perilaku yang dilaporkan, bukan bug (Bagian 10.4).
> 6. Tidak ada klaim performa atau akurasi di dokumen ini yang sudah dibuktikan pada data nyata. Semuanya rancangan yang harus diuji lewat Bagian 13 (Validasi) dan Bagian 19 (Roadmap).
> 7. **Koreksi pembingkaian arah (errata v1.1.0).** Versi 1.0.0 menyebut Monte Carlo *direction-blind* dan menjadikan prediksi arah non-goal, dan menulis drift nol seolah "disepakati karena mustahil diestimasi". Itu mencampur dua hal. (a) **Fakta matematis**: tanpa drift, P(TP sebelum SL) tidak bergantung arah. Itu tetap benar dan kini dibaca sebagai **baseline / null hypothesis**: titik acuan yang wajib dikalahkan setiap klaim arah, bukan larangan meramal. (b) **Keputusan desain** bahwa lab tidak boleh menyatakan arah: itu **tidak lagi berlaku**. Arah menjadi lapisan terpisah (Mode F, Addendum A01) yang dibangun **setelah** risk engine, dinilai dengan kalibrasi di luar sampel, dan baru boleh memengaruhi keputusan bila terbukti. Metodologi dan kode lapisan risiko tidak berubah.

**Legenda status:** `[DECIDED]` sudah disepakati · ✅ terkunci (desain selesai) · 🟦 desain terkunci, **nilai angka menunggu eksperimen** · ⏸ ditunda dengan **pemicu** buka-ulang · `[WORKING]` keputusan kerja (disetujui menyeluruh, belum dibedah satu per satu) · `[PROPOSED]` usulan elemen yang masih bisa diubah lewat change-control.

---

## Daftar Isi

0. Ringkasan Eksekutif
1. Tujuan, Ruang Lingkup, dan Non-Goals
2. Register Keputusan (OI-01 s/d OI-27)
3. Prinsip Desain
4. Fondasi Matematika (ringkas)
5. Taksonomi Sumber Randomness
6. Dua Mode Simulasi: Ledger vs Price (paralel, backbone bersama)
7. Arsitektur Data dan Ledger
8. Arsitektur: Tiga Ekosistem dan Pipeline
9. Katalog Metodologi (Tier 0–3)
10. Reference Design: "Smart Hybrid" H-1
11. Katalog Metrik
12. Ketidakpastian dari Estimasi Itu Sendiri
13. Kerangka Validasi
14. Kontrak Output (Report JSON v0.3)
15. Konsumen Report: Gerbang Izin Risiko
16. Panel Kontrol WebUI dan Parameter
17. Contoh Kode (Python dan MQL5)
18. Catatan Engineering dan Performa
19. Roadmap dan Katalog Eksperimen
20. Risiko dan Failure Modes
21. Open Items dan Change-Control
22. Glosarium
23. Referensi Konsep
24. Changelog

> Dokumen pendamping: **Addendum A01 (Mode F)** menambah lapisan ramalan (D-43..D-58, OI-28..OI-35, E-22..E-28) tanpa mengubah nomor bagian di atas.

---

## 0. Ringkasan Eksekutif

**Apa ini.** Blueprint untuk membangun *Monte Carlo Lab*: pipeline Python yang menerima riwayat deal dan bar dari akun MT5, merakitnya menjadi ledger yang bersih, memeriksa **bagaimana lot berperilaku**, mengkalibrasi generator acak, mensimulasikan ribuan hingga ratusan ribu skenario, lalu menghasilkan **report JSON multi-baris** berisi distribusi metrik risiko beserta ketidakpastiannya. Lab dikendalikan dari **panel kontrol WebUI vanilla** di `127.0.0.1` dan dapat dijalankan headless lewat CLI.

**Apa yang dijawab.** *"Berapa lot maksimum (batas eksposur) supaya P(drawdown > X%) tetap di bawah α, dan seberapa yakin kita pada jawaban itu, termasuk bila edge historis ternyata tidak bertahan?"*
**Apa yang dijawab lapisan kedua (Addendum A01, Mode F).** *"Seberapa besar peluang harga naik atau turun, dan apakah itu lebih baik daripada baseline drift-nol?"* Dijawab **hanya dengan bukti** (kalibrasi di luar sampel); status `directional_skill` menyatakan apakah klaimnya terbukti. Lapisan ini dibangun **setelah** lapisan risiko.
**Apa yang belum dijawab dokumen ini.** *"Ke mana arah harga berikutnya?"* Slot sudah dicadangkan (blok `forecast`, gerbang LONG/SHORT/WAIT), tetapi **tidak ada klaim arah** sebelum Mode F terbukti (Bagian 3, P3 sebagai baseline; Bagian 13, V2).

**Keputusan inti `[DECIDED]`:**

| # | Keputusan | Rujukan |
|---|---|---|
| 1 | Lapisan 1 = **audit dan risk engine** (dokumen ini). Lapisan 2 = **ramalan arah** (Mode F), terpisah dan wajib **membuktikan diri** terhadap baseline drift-nol sebelum boleh dipakai; bukan mesin sinyal tanpa bukti | D-01, D-43..D-45 |
| 2 | "Akurat" = **terkalibrasi dan jujur soal ketidakpastian**, bukan meramal | D-06 |
| 3 | Pertanyaan pertama: **P(DD > X%) vs ukuran eksposur** → **batas lot `k*`** | D-07 |
| 4 | Mode L (ledger) dan Mode P (price) paralel di atas backbone bersama | D-12 |
| 5 | Akun hedging + EA multi-posisi → unit resample = **blok waktu** pada aliran P&L **satu simbol** | D-19, D-20 |
| 6 | **Tiga ekosistem:** E1 Lab Core · E2 Data Connector · E3 WebUI panel kontrol | D-35 |
| 7 | Lab **tidak pernah terhubung ke EA pihak ketiga**; hanya membaca riwayat deal (via magic number) | D-36 |
| 8 | **FIX LOT / DYNAMIC LOT per `strategy_id`**, dicek terhadap bukti; counterfactual berlabel dan **tidak boleh PASS** | D-25, D-26 |
| 9 | Lot manual (mode FIX LOT): **minimum 0,01, tanpa maksimum**; selebihnya peringatan | D-27 |
| 10 | **Kebijakan edge tiga lapis** (`retain` / `shrink` default / `zero` / `custom`), shrinkage satu arah, ketidakpastian edge ikut disimulasikan | D-29, D-30 |
| 11 | Operasi balance **dikeluarkan dari P&L**; modal referensi eksplisit | D-31 |
| 12 | Drawdown mengambang **diestimasi** dari bar M15 (berlabel); Recorder EA pasif opsional untuk ke depan | D-33 |
| 13 | `account_mode` (demo/live) **terpisah** dari `data_origin` (real/synthetic); harus jalan 100% di akun demo | D-34 |
| 14 | **Horizon default = hari**; "trade" hanya di mode pembanding per-trade | D-38 |
| 15 | Report **tanpa teks PASS/WAIT**; keputusan = izin risiko dari script terpisah | D-24 |

**Inti metodologi `[PROPOSED]`:** *Smart Hybrid H-1* = block bootstrap berbasis blok waktu + outer-draw untuk *parameter uncertainty* + **kebijakan edge satu arah dengan ketidakpastian edge** + (Mode P) Filtered Historical Simulation + penghalus ekor EVT + model biaya eksekusi + ensemble antar-model, semuanya **divalidasi lewat walk-forward coverage test** dan hanya mempertahankan komponen yang terbukti memperbaiki kalibrasi (ablation).

**Temuan desain terbesar sejak DRAFT 02.** EA yang menaikkan lot setelah rugi membuat bootstrap P&L mentah **meremehkan ekor**, karena risikonya datang dari rangkaian rugi yang belum pernah terjadi di riwayat. Karena itu sizing diperiksa **sebelum** `k*` dipercaya (Bagian 7.12, 10.5), dan edge in-sample tidak lagi dibawa apa adanya (Bagian 10.4).

### 0.1 Cara membaca dokumen ini

| Kebutuhan | Mulai dari |
|---|---|
| Memahami keputusan dan alasannya | Bagian 2 (register + kesimpulan OI-01..27) |
| Membangun engine | Bagian 8 (arsitektur) → 7 (data/ledger) → 10 (metodologi) → 17 (kode) |
| Membangun konektor data | Bagian 7.1, 7.12–7.17 → 17.12, 17.28 |
| Membangun WebUI | Bagian 16 → 17.26–17.27 |
| Menulis konsumen report | Bagian 14 → 15 |
| Menjalankan eksperimen | Bagian 19 (urutan: E-15 lebih dulu) |
| Mengubah keputusan terkunci | Bagian 21.4 (change-control) |

### 0.2 Perubahan utama dari DRAFT 02

Rinci di Bagian 24. Ringkasnya: register keputusan diperluas ke OI-27 dan D-39 (Bagian 2); sizing per strategi (7.12); operasi balance, waktu server, estimasi floating, mode akun (7.13–7.16); tiga ekosistem (8.0); kebijakan edge tiga lapis dan sizing/ekor (10.4–10.6); skema JSON v0.3 (14); gerbang v0.3 dengan 11 skenario (15); panel kontrol WebUI berbasis skema tunggal (16); kode baru yang teruji termasuk pipeline end-to-end dan kerangka WebUI (17); eksperimen E-17..E-21 (19).

---

## 1. Tujuan, Ruang Lingkup, dan Non-Goals

### 1.1 Tujuan

- Memahami dan mengimplementasikan Monte Carlo secara benar dari fondasi matematikanya.
- Membangun pipeline yang **reproducible**, **teraudit**, dan **tervalidasi**.
- Menghasilkan report JSON yang kaya, multi-baris, dan mudah diaudit manusia, dapat dipakai oleh script terpisah (dan sistem yang lebih besar di masa depan).
- Menjawab pertanyaan eksposur **dengan jujur untuk EA yang sebenarnya dipakai**, termasuk yang menaikkan lot setelah rugi.

### 1.2 In scope (fase ini)

| Area | Isi |
|---|---|
| Logika & matematika | LLN, CLT, estimator, error sampling vs error model |
| Data | Ekstraksi deal/bar dari akun MT5 (API / file / Recorder), perakitan ledger per posisi, gate kecukupan data, operasi balance, waktu server |
| Sizing | Deteksi FIX/DYNAMIC LOT per magic, diagnostik state-dependence, normalisasi per lot, konversi `k` ↔ lot |
| Metodologi | Time-block bootstrap, kebijakan edge, FHS, EVT, parameter uncertainty, kontes model volatilitas, ensemble, estimasi floating |
| Implementasi | Python (NumPy, SciPy, pandas, `arch`, Numba bila perlu, multiprocessing); kerangka MQL5 untuk Recorder |
| Eksperimen | Known-Truth Lab, sensitivitas input, coverage test, audit ekstraksi MT5, benchmark komputasi |
| Output | Report JSON multi-baris + artefak raw binary + journal run |
| Antarmuka | **Panel kontrol WebUI vanilla** (Bagian 16) + CLI headless |

### 1.3 Non-goals (fase ini)

| Non-goal | Alasan |
|---|---|
| Integrasi ke sistem trading / robot / dashboard lain (mis. TradingOS) | Ditunda `[DECIDED]` |
| Prediksi arah BUY/SELL **di dalam lapisan risiko ini** | Lapisan risiko tidak punya informasi arah (P3: baseline drift-nol). Arah ditangani lapisan Forecast terpisah (Mode F, Addendum A01) dan baru boleh dipakai bila `directional_skill = DEMONSTRATED` |
| Eksekusi order / koneksi ke EA pihak ketiga | Lab hanya **membaca** riwayat (D-36); Recorder EA tidak pernah trading |
| Simulasi multi-simbol / korelasi antar-pair | Satu simbol per run `[DECIDED]` (D-20) |
| Risiko akun total lintas simbol | Report hanya mengukur satu simbol; tertulis eksplisit |
| Chart, dashboard interaktif, library front-end | WebUI = panel kontrol teks (D-37); visual lewat PNG opsional dari engine |
| Replay aturan lot EA (rekonstruksi logika martingale) | ⏸ ditunda; pemicu di 21.2 (OI-11) |
| Optimasi GPU | Tidak perlu di skala 10⁴–10⁵ path; masuk benchmark E-12 saja |

### 1.4 Asumsi lingkungan pemakai (dasar desain)

| Fakta | Dampak pada desain |
|---|---|
| Windows + MT5, akun **hedging** | Ledger per `position_id`; blok waktu; `MetaTrader5` Python hanya jalan di Windows |
| Banyak EA berkarakter berbeda, sebagian menaikkan lot setelah rugi | `sizing_diagnostics` per magic; FIX/DYNAMIC LOT (7.12) |
| ±500–1000 posisi tertutup per tahun | Cukup untuk bagian tengah distribusi, **tipis untuk ekor**: α kecil → `LOW_CONFIDENCE` |
| Withdrawal 1–2 kali per bulan, deposit jarang | Operasi balance dikeluarkan dari P&L; modal referensi eksplisit (7.13) |
| Harus jalan 100% di akun **demo** | `account_mode` terpisah dari `data_origin` (7.16) |
| Satu simbol per run; tidak ada beberapa EA aktif pada simbol yang sama (D-18) | `scope.single_symbol`; atribusi per `strategy_id` |
| PC: i3-10105 (4C/8T), 16 GB, RTX 2060 | Multiprocessing, `float32`, chunk (Bagian 18) |
| Pemakai punya EA sendiri dan EA pihak ketiga | Lab tidak pernah menyambung ke EA; hanya membaca riwayat deal (D-36) |

---

## 2. Register Keputusan (OI-01 s/d OI-27)

### 2.1 Tabel keputusan D-01 s/d D-24 (dari DRAFT 02; D-10 dikoreksi, D-18 diberi catatan konsistensi)

Kolom **Asal**: *User* = diputuskan pemilik proyek · *Delegasi* = diputuskan Claude atas delegasi pemilik proyek, lalu disetujui · *Usulan* = diterima sebagai titik awal.

| ID | Keputusan | OI | Status | Asal |
|---|---|---|---|---|
| D-01 | Lapisan risiko Monte Carlo = audit & risk engine. **Dibaca ulang oleh D-44:** ramalan arah bukan dilarang, melainkan lapisan terpisah yang wajib terbukti (Addendum A01) | — | `[DECIDED]` | User |
| D-02 | Output utama = Report JSON ringkasan; raw path disimpan terpisah | — | `[DECIDED]` | User |
| D-03 | Fase ini murni R&D; integrasi ke sistem lain belakangan | — | `[DECIDED]` | User |
| D-04 | Coding/eksperimen ditahan sampai blueprint matang; dibuka saat pemilik proyek memberi aba-aba | — | `[DECIDED]` | User |
| D-05 | "Advanced" = makin sedikit asumsi buatan, makin banyak realisme dari data, makin ketat validasi | — | `[DECIDED]` | User |
| D-06 | Tidak ada metode "super akurat" dalam arti meramal; target = kalibrasi + kejujuran ketidakpastian | — | `[DECIDED]` | User |
| D-07 | Pertanyaan pertama = (a) P(DD > X%) vs ukuran eksposur → batas eksposur; (b) probabilitas ruin ikut gratis; (c) validasi edge belakangan dengan metodologi sendiri | OI-01 | `[DECIDED]` | User |
| D-08 | Data: semua aspek bisa diatur di GUI; default **bar** (tick untuk validasi); baseline ±1 tahun M15 dari MT5 (3–5 tahun bila broker mengizinkan); gate kecukupan data bertingkat per `strategy_id` | OI-02 | `[DECIDED]` | User + Usulan |
| D-09 | Ledger sintetis = **tambahan asumsi, bukan data**: tidak dicampur dengan ledger nyata, dilabeli `data_origin`, report berbasis sintetis berstatus "asumsi" | OI-02 | `[DECIDED]` | User |
| D-10 | Puncak drawdown **termasuk modal awal**. Satuan horizon: default = **hari** (jumlah blok waktu, Mode L dan P); "trade" **hanya** di mode pembanding per-trade. **Dikunci oleh D-38** (teks DRAFT 02 yang menyebut "trade" untuk Mode L sudah digantikan) | OI-03 | `[DECIDED]` | User |
| D-11 | Skema JSON v0.1 (Bagian 13.3 DRAFT 01) jadi titik awal; report **multi-baris**, detail, kaya data, **tanpa teks PASS/WAIT**, field numerik siap dipakai gerbang | OI-04 | `[DECIDED]` | User |
| D-12 | Mode L dan Mode P dibangun **paralel dengan backbone bersama** (metrik, report, validasi); Mode L di data nyata, Mode P di Known-Truth Lab; satu fokus kerja per waktu | OI-05 | `[DECIDED]` | User |
| D-13 | Model volatilitas default **GARCH(1,1)** (fitting Student-t); dropdown GUI: GARCH(1,1) · GJR-GARCH · EGARCH; skewed-t opsi distribusi; kontestan menang hanya bila coverage out-of-sample membaik | OI-06 | `[DECIDED]` | User |
| D-14 | Panjang blok bootstrap **otomatis + uji sensitivitas**; GUI 3 level (Basic/Advanced/Expert) dengan pagar | OI-07 | `[DECIDED]` | User |
| D-15 | Ambang validasi ditetapkan **setelah Fase 1**, **dibekukan sebelum Fase 4** | OI-08 | `[DECIDED]` | User |
| D-16 | Validity awal: umur maks **168 jam** (dihitung jam pasar buka) dan **20% data baru**; deteksi rezim versi awal = volatilitas realisasi vs pita prediksi | OI-09 | `[DECIDED]` | User |
| D-17 | Benchmark **E-12** dulu; PC: i3-10105 (4C/8T), 16 GB RAM, RTX 2060; **multiprocessing** (bukan threading), worker awal 3, `float32` + chunk | OI-10 | `[DECIDED]` | User |
| D-18 | Akun dikunci **hedging** (sementara); satu EA bisa membuka banyak posisi sekaligus; tidak ada beberapa EA aktif di simbol yang sama | OI-11 | `[DECIDED]` | User |
| D-19 | Unit resample default = **blok waktu** pada aliran P&L satu simbol (EA + manual digabung, atribusi per `strategy_id` disimpan); resample per-trade hanya mode pembanding | OI-05/11 | `[DECIDED]` | Delegasi |
| D-20 | **Satu simbol per run**, dikunci di GUI; report wajib `scope.single_symbol = true` dan menyatakan risiko lintas simbol tidak terwakili | OI-15 | `[DECIDED]` | User + Delegasi |
| D-21 | Identitas strategi teknis: `strategy_id = magic number (+ simbol) (+ versi)`; tag Horizon & Gaya setup bersifat **deskriptif**; pooling antar-strategi opsional dengan diagnostik homogenitas (peringatan, bukan larangan) | OI-02/11 | `[DECIDED]` | User |
| D-22 | Posisi dirakit per **`position_id`** (bukan per deal), P&L bersih = profit + komisi + swap (+ fee); comment/magic dari deal **masuk** | OI-02 | `[DECIDED]` | Delegasi |
| D-23 | Diagnostik tumpang tindih/hedge otomatis di report; pengayaan MAE/MFE dari bar M15 opsional, ditandai estimasi | OI-11 | `[DECIDED]` | Delegasi |
| D-24 | PASS/WAIT (gerbang v0.3) = **izin risiko**, bukan sinyal; gerbang v0.4 menambah arah di atasnya (D-50); diturunkan script terpisah; ambang gerbang dibekukan sebelum melihat hasil dan diuji out-of-sample | OI-04 | `[DECIDED]` | User |

> **Catatan konsistensi D-18 ↔ D-19/D-21.** D-18 menyatakan tidak ada beberapa EA aktif pada simbol yang sama, sedangkan D-19/D-21 menggabungkan aliran satu simbol (EA + manual) dan menyimpan atribusi per `strategy_id`. Dibaca bersama, lab **tidak bergantung** pada D-18: bila beberapa magic aktif pada satu simbol, aliran digabung per blok waktu dan **tiap magic mendapat diagnostik sizing sendiri** (7.12); `strategy.magics` memilih magic yang ikut (kosong = semua pada simbol itu). D-18 tetap dicatat sebagai asumsi lingkungan pemilik proyek, bukan prasyarat teknis.

### 2.1b Keputusan baru (D-25 s/d D-42) — hasil OI-11 s/d OI-27 dan diskusi 2026-12-02..03

| ID | Keputusan | OI | Status | Asal |
|---|---|---|---|---|
| D-25 | Mode lot dipilih **per `strategy_id`**: **FIX LOT** atau **DYNAMIC LOT**. Pilihan pengguna dicek terhadap bukti dari data (lencana "terdeteksi", peringatan bila bertentangan). Mismatch = peringatan, tidak pernah penolakan | OI-11 | ✅ `[DECIDED]` | User + Delegasi |
| D-26 | DYNAMIC LOT punya sub-pilihan **as-traded** atau **fixed-lot counterfactual**. Counterfactual hanya menjawab "risiko sinyal", bukan risiko EA asli: report berlabel `scope.risk_scope = "signal_only_counterfactual"` dan **gerbang tidak boleh PASS**. As-traded mentah pada sizing state-dependent → `sizing.tail_reliability = "UNRELIABLE"` dan gerbang WAIT. Cakupan v1: FIX LOT penuh; DYNAMIC + counterfactual; DYNAMIC as-traded mentah dengan peringatan; replay aturan lot ⏸ | OI-11 | ✅ `[DECIDED]` | User + Delegasi |
| D-27 | **Lot manual** pada mode FIX LOT: **minimum 0,01, tanpa maksimum** (100 lot pun diterima). Satu-satunya error keras adalah lot < 0,01 atau bukan angka; selebihnya peringatan (volume min/step/max broker, margin tidak cukup, lot ≥ 10) | OI-11, OI-22 | ✅ `[DECIDED]` | User |
| D-28 | P&L dinormalisasi **per lot** (`pnl_per_lot`) sehingga `k` = ukuran lot (`reference_lot = 1,0`); pada as-traded, `k` = kelipatan lot median historis. **Definisi operasional "fix lot"**: lot identik di semua posisi satu magic = `FIX_LOT` (satu-satunya aturan keras); toleransi lain (`NEAR_FIXED`, ambang state-dependence) **ditetapkan dari data nyata di E-15/E-18, bukan ditebak**. FIX LOT **tidak** menghapus risiko grid/averaging: blok waktu dan drawdown mengambang tetap berlaku | OI-11, OI-22 | ✅ desain · 🟦 ambang | User + Delegasi |
| D-29 | **Kebijakan edge Mode L**: `retain` · `shrink` (default) · `shrink_point` (diagnostik Expert) · `zero` · `custom`. Shrinkage **satu arah** (hanya boleh menurunkan nilai pusat), prior skeptis `s0` (usul awal 0,5 🟦), `se` dari replikasi bootstrap, **ketidakpastian edge disimulasikan** lewat draw posterior di outer loop | OI-26 | ✅ desain · 🟦 `s0` | User + Delegasi |
| D-30 | Report memuat **`k*` untuk tiap kebijakan** plus flag `edge_dependence`. Bila sizing state-dependent terdeteksi, **headline otomatis pindah ke `k*_zero`** (pengguna dapat menimpa dengan peringatan). Urutan `k*_zero ≤ k*_shrink_point ≤ k*_retain` = uji invarian | OI-26 | ✅ `[DECIDED]` | User |
| D-31 | **Operasi balance** (deposit/withdrawal) **dikeluarkan dari P&L**; drawdown % memakai **modal referensi eksplisit** (input pengguna; saran otomatis hanya bila jendela tidak memuat pendanaan awal) | OI-21 | ✅ `[DECIDED]` | User |
| D-32 | **Zona waktu server**: auto-detect sebagai default, dropdown sebagai override (offset tetap · zona IANA · `ny_close_plus7` = GMT+2/+3 dengan tanggal DST AS); bucket menurut **hari server**; divalidasi di E-15 | OI-20 | ✅ `[DECIDED]` | User |
| D-33 | **Drawdown mengambang**: MT5 tidak menyimpan riwayat equity, maka masa lalu **diestimasi** dari bar M15 (mark-to-market, pasangan `(delta, trough)` per hari, berlabel `ESTIMATE`); **ke depan** dicatat oleh **Recorder EA pasif** (opsional, tidak pernah trading) | OI-25 | ✅ desain · 🟦 fidelitas | User + Delegasi |
| D-34 | **`account_mode`** (`demo`/`live`) **terpisah** dari `data_origin` (`real`/`synthetic`). Demo = data nyata dengan flag; gerbang memberi **flag**, bukan WAIT. Lab harus jalan 100% di akun demo | — | ✅ `[DECIDED]` | User |
| D-35 | **Tiga ekosistem**: **E1 Lab Core** (engine headless + CLI + kontrak `config.json`/`report.json`) · **E2 Data Connector** (MT5 Python API default + file import + Recorder EA opsional) · **E3 WebUI** (panel kontrol vanilla) | — | ✅ `[DECIDED]` | User |
| D-36 | Lab **tidak pernah terhubung ke EA pihak ketiga**; hanya **membaca riwayat deal** (difilter lewat magic number). Satu-satunya EA yang boleh ada ialah Recorder milik pemilik proyek, dan ia pasif | — | ✅ `[DECIDED]` | User |
| D-37 | E3 = **WebUI vanilla** (HTML/JS/CSS + server stdlib) sebagai **panel kontrol**: tombol, field, checkbox, dropdown, telemetry log, journal log, ringkasan report sebagai teks. **Tanpa chart dan tanpa library.** Form dibangkitkan dari **satu skema parameter**; validasi pagar di server; satu job aktif; telemetry lewat SSE; bind `127.0.0.1` (port default 8008, dapat diubah, ada fallback). Notebook **bukan** GUI | OI-16, OI-27 | ✅ `[DECIDED]` | User |
| D-38 | **Satuan horizon**: default = **hari** (blok waktu); "trade" hanya untuk mode pembanding per-trade. Ini **mengunci D-10** | OI-03 | ✅ `[DECIDED]` | User |
| D-39 | Status item diganti ke tiga kategori: ✅ terkunci · 🟦 terkunci dengan **nilai menunggu eksperimen** · ⏸ ditunda dengan **pemicu**. Semua yang terkunci memakai **change-control**: tidak diperdebatkan ulang *kecuali* ada bukti baru (Bagian 21.4) | semua | ✅ `[DECIDED]` | User |
| D-40 | Model biaya eksekusi: empiris dari deal history, kondisional sesi; intrabar OHLC: asumsi konservatif eksplisit, tick untuk validasi | OI-12, OI-13 | 🟦 `[WORKING]` | Delegasi (disetujui menyeluruh) |
| D-41 | Tooling: skrip + pytest + log per folder run; raw `.npy` `float32` dengan retensi per run; notebook hanya untuk eksplorasi | OI-16, OI-17 | ✅ `[WORKING]` | Delegasi (disetujui menyeluruh) |
| D-42 | Segmentasi versi strategi lewat **filter tanggal + tag** (`strategy.version_from`, `strategy.version_tag`); frekuensi bucket default **1D**, 1H/4H opsi dengan peringatan (estimasi floating hanya 1D di v1) | OI-23, OI-24 | ✅ OI-23 · 🟦 OI-24 | Delegasi (disetujui menyeluruh) |

### 2.2 Kesimpulan per Open Item (OI-01 s/d OI-10, dari DRAFT 02)

#### OI-01 — Pertanyaan bisnis pertama ✅
- **Keputusan:** (a) P(drawdown > X%) vs ukuran eksposur, dengan jawaban berupa **batas ukuran eksposur** `k*`.
- (a) dan (b) adalah **satu simulasi yang sama** (P(ruin) = kasus khusus X = ambang ruin). (c) validasi edge adalah **tes hipotesis** terpisah: butuh cukup trade, rawan *multiple testing*, metodologi sendiri.
- **Implikasi desain:** satu pipeline hybrid jadi tulang punggung ketiganya; yang beda hanya pertanyaan dan metrik. Lihat Bagian 8, 11, 14 (`exposure_analysis`).

#### OI-02 — Ketersediaan data ✅
- Semua aspek data dikonfigurasi lewat GUI (rentang riwayat, simbol, timeframe default M15, sumber bar vs tick).
- Default **bar**; **tick hanya untuk validasi**. ±22–24 ribu bar M15 XAUUSD per tahun cukup untuk kalibrasi GARCH, tetapi **satu tahun = sedikit rezim**: tarik 3–5 tahun bila broker mengizinkan, sisakan ±1 tahun terbaru sebagai jendela evaluasi.
- **Gate kecukupan data bertingkat** per `strategy_id`: `REJECT` / `LOW_CONFIDENCE` / `NORMAL`. Ambang angka **belum ditentukan** (OI-19, diputuskan lewat E-10, bukan ditebak).
- **Ledger sintetis** hanya sebagai tambahan asumsi (aturan di Bagian 7.7).
- **Implikasi desain:** Bagian 7.

#### OI-03 — Horizon dan definisi metrik ✅
- Horizon: **trade** (jika unit resample = trade) atau **hari/blok waktu** (default Mode L sekarang: blok waktu, jadi horizon = jumlah blok, umumnya hari) dan **hari** di Mode P.
- Puncak drawdown **termasuk modal awal** (kolom 0 matriks ekuitas).
- Catatan konsistensi: karena D-19 memilih blok waktu sebagai default, horizon default Mode L = **hari** juga; "trade" hanya relevan di mode pembanding per-trade.

#### OI-04 — Kontrak JSON ✅
- Skema DRAFT 01 §13.3 jadi titik awal → diperluas menjadi v0.2 di DRAFT 02 dan **v0.3** di dokumen ini (Bagian 14).
- Persyaratan pemilik proyek: **multi-baris (pretty-printed)**, detail dan kaya data, tiap konteks informasi bisa dibaca sendiri oleh developer, **tanpa teks PASS/WAIT**, field numerik siap dipakai gerbang (batas eksposur, persentil drawdown, status validity, CI).
- Gerbang = script terpisah (Bagian 15). Ambang dibekukan **sebelum** melihat hasil; manfaat gerbang diuji **out-of-sample**.

#### OI-05 — Mode prioritas ✅
- **Paralel dengan tulang punggung bersama.** Mode L: data nyata (ledger MT5). Mode P: Known-Truth Lab sintetis. Beda hanya di generator.
- Paralel di tingkat infrastruktur; urutan kerja tetap satu fokus per waktu (menghindari pecahnya energi dan validasi ganda).

#### OI-06 — Model volatilitas ✅
- **Default GARCH(1,1)**, asumsi fitting Student-t; simulasi FHS memakai residual terstandarisasi **empiris** (opsional dihaluskan EVT).
- Dropdown: GARCH(1,1) · GJR-GARCH · EGARCH; distribusi fitting: t (default) · skewed-t · normal.
- Kontestan hanya dipertahankan jika **coverage out-of-sample** membaik (bukan AIC/BIC in-sample saja). Rincian di Bagian 9.3.

#### OI-07 — Panjang blok bootstrap ✅
- **Otomatis** (Politis–White) **+ uji sensitivitas** (×0,5 / ×1 / ×2).
- GUI memberi kebebasan parameter lanjutan lewat 3 level **dengan pagar** (Bagian 16) agar tidak terjadi *cherry-picking*; semua setelan dan hash konfigurasi tercatat di report.

#### OI-08 — Ambang penerimaan validasi ✅
- Ditetapkan **setelah Fase 1** dari variasi di data sintetis; **dibekukan sebelum** evaluasi data nyata (Fase 4). Ambang tidak boleh digeser setelah melihat hasil.

#### OI-09 — Aturan validity ✅
- Mulai dari **168 jam** dan **20% data baru**, dikalibrasi belakangan. Umur dihitung dalam **jam pasar buka**.
- Deteksi perubahan rezim v0: bandingkan volatilitas realisasi terbaru dengan pita prediksi, tandai bila keluar jauh.

#### OI-10 — Anggaran komputasi ✅
- Benchmark **E-12** dulu. PC: i3-10105 (4 core / 8 thread), 16 GB RAM, RTX 2060.
- **Multiprocessing, bukan threading** (GIL); pecah per *outer draw* dengan seed anak `SeedSequence.spawn`. Numba `prange` untuk loop stateful Mode P. GPU bukan prioritas di skala ini.
- Worker awal 3 (sisakan 1 core), `float32` + chunk, guard `if __name__ == "__main__":` untuk Windows. Percepatan realistis ±2,5–3,5× (dibuktikan di E-12).

#### Penutup kasus ledger (hedging + multi-posisi) ✅
Karena akun hedging dan satu EA membuka banyak posisi sekaligus: unit resample = **blok waktu**; diagnostik overlap/hedge otomatis; perakitan per `position_id`; MAE/MFE opsional; satu simbol per run; gate kecukupan per `strategy_id`. Detail di Bagian 7.

### 2.3 Kesimpulan final per Open Item (OI-11 s/d OI-27)

Format: **status** · keputusan · rujukan di dokumen · **pemicu buka-ulang** (kondisi yang membuat keputusan boleh ditinjau lagi). OI-15 sudah tertutup sebelumnya (D-20).

#### OI-11 — Representasi sizing ✅
- **Keputusan:** FIX LOT / DYNAMIC LOT per `strategy_id` (D-25); sub-pilihan as-traded vs counterfactual (D-26); lot manual min 0,01 tanpa maksimum (D-27); normalisasi per lot, `k` = lot (D-28).
- **Alasan:** EA yang menaikkan lot setelah rugi membuat P&L satu posisi bergantung pada rugi sebelumnya. Bootstrap hanya dapat menyusun ulang kerugian yang **pernah terjadi**, sedangkan risiko EA seperti ini datang dari rangkaian rugi yang membuat lot membesar melampaui riwayat apa pun → Mode L mentah hampir pasti **meremehkan ekor**.
- **Rujukan:** 7.12, 10.5, 14 (`sizing`, `risk_scope`), 15 (aturan counterfactual / tail), 17.20, 17.22.
- **Pemicu buka-ulang:** E-15/E-18 menunjukkan klasifikasi sizing tidak stabil pada ledger nyata; atau E-19 menunjukkan counterfactual terlalu optimistis sehingga replay aturan lot perlu dibuka (saat ini ⏸).

#### OI-12 — Model biaya eksekusi 🟦 `[WORKING]`
- **Keputusan:** kalibrasi empiris dari deal history (spread, slippage, komisi), kondisional sesi (Asia/London/NY) (D-40). Mode L **tidak membutuhkannya** (biaya sudah ada di P&L bersih); relevan di Mode P (komponen H5).
- **Nilai yang menunggu:** granularitas kondisioning dan ambang "biaya vs volatilitas" (cost-hurdle) ditentukan lewat eksperimen Mode P.
- **Pemicu:** biaya akun demo berbeda jauh dari live sehingga satu model tidak cukup.

#### OI-13 — Intrabar OHLC 🟦 `[WORKING]`
- **Keputusan:** dari OHLC tidak diketahui apakah High atau Low lebih dulu. Asumsi **konservatif dan eksplisit**: pada bar buka/tutup posisi dipakai harga terburuk di dalam bar (`floating_worst`); tick dipakai hanya untuk validasi (D-40).
- **Nilai yang menunggu:** seberapa konservatif asumsi ini, diukur terhadap rekaman Recorder (E-17).
- **Pemicu:** E-17 menunjukkan bias estimasi melampaui toleransi yang dibekukan.

#### OI-14 — Penanganan rezim ⏸
- **Keputusan:** **ditunda dengan pemicu.** Deteksi rezim v0 = volatilitas realisasi vs pita prediksi (D-16). HMM / bucket volatilitas berbasis aturan tidak dibangun sekarang.
- **Pemicu:** V3 (walk-forward coverage) gagal secara terkonsentrasi di satu rezim; pada saat itu Tier 3 (9.1) dibuka.

#### OI-15 — Multi-instrumen (tertutup sebelumnya) ✅
- Satu simbol per run (D-20). Tidak dibuka.

#### OI-16 — Tooling dan struktur repo ✅ `[WORKING]`
- **Keputusan:** skrip + pytest + log run per folder; **notebook bukan GUI** (GUI = E3). Struktur repo di 18.5 (`connector/`, `webui/`, `schema/` ditambahkan).

#### OI-17 — Penyimpanan raw ✅ `[WORKING]`
- **Keputusan:** `.npy` `float32`, retensi per run; Parquet bila perlu kueri; ringkasan selalu di `report.json`.

#### OI-18 — Kriteria go/no-go ablation 🟦
- **Keputusan:** seberapa besar perbaikan kalibrasi cukup ditetapkan **setelah Fase 1–2**, dibekukan sebelum Fase 4 (13.3). Aturan "bayar tiket" (10.3) tetap berlaku sebagai prinsip.

#### OI-19 — Ambang gate kecukupan data 🟦
- **Keputusan:** ditentukan lewat E-10 dan E-14, **bukan ditebak**. Sampai ditetapkan, tier = `UNCALIBRATED` dan gerbang WAIT.
- **Catatan fakta pemakai:** ±500–1000 posisi/tahun cukup untuk bagian tengah distribusi tetapi tipis untuk ekor; α kecil diperkirakan jatuh ke `LOW_CONFIDENCE`. Itu perkiraan, bukan hasil.

#### OI-20 — Waktu server MT5 ✅
- **Keputusan:** auto-detect sebagai default (selisih waktu tick terakhir terhadap UTC saat pasar buka, dibulatkan 30 menit), dropdown override: offset tetap · zona IANA · `ny_close_plus7`. Bucket menurut hari server (D-32).
- **Rujukan:** 7.14, 17.24. **Pemicu:** E-15 menunjukkan offset/DST broker tidak cocok dengan salah satu aturan.

#### OI-21 — Operasi balance dan basis modal ✅
- **Keputusan:** deposit/withdrawal dikeluarkan dari P&L; modal referensi eksplisit (D-31). Pada akun demo dengan deposit awal besar, aturan yang sama berlaku.
- **Rujukan:** 7.13, 17.23.

#### OI-22 — Linearitas eksposur `k` 🟦
- **Keputusan:** `k` linier pada P&L per lot; lot manual **tanpa maksimum** (D-27) dengan **peringatan** untuk volume broker, margin, dan lot besar (≥ 10 sebagai nilai awal). Slippage tak linier pada lot besar **tidak dimodelkan** dan diumumkan di `warnings`.
- **Nilai yang menunggu:** batas peringatan "lot besar" dan rentang `k` wajar (E-14).
- **Pemicu:** E-14 menunjukkan P&L per lot tidak berskala linier pada lot yang relevan.

#### OI-23 — Segmentasi versi strategi ✅ `[WORKING]`
- **Keputusan:** filter tanggal + tag di panel (`strategy.version_from`, `strategy.version_tag`) (D-42).

#### OI-24 — Frekuensi bucket 🟦
- **Keputusan:** default 1D; 1H/4H tersedia dengan peringatan dependensi memanjang; estimasi floating hanya 1D di v1 (aturan lintas-field di 16.5). Sensitivitas diuji di E-14.

#### OI-25 — Fidelitas drawdown mengambang 🟦
- **Keputusan:** estimasi MTM dari bar M15, berlabel `ESTIMATE`, dipakai default; Recorder EA untuk rekaman nyata ke depan (D-33).
- **Nilai yang menunggu:** besar bias estimasi terhadap rekaman nyata (E-17).
- **Rujukan:** 7.15, 10.6, 17.25, 17.28.

#### OI-26 — Kebijakan edge Mode L ✅
- **Keputusan:** tiga lapis (D-29, D-30): fleksibel (`edge_policy`), stabil (shrinkage satu arah), advanced (ketidakpastian edge disimulasikan). Output `k*` per kebijakan + `edge_dependence`; headline auto-switch ke `k*_zero` bila sizing state-dependent.
- **Keterbatasan jujur:** shrinkage **tidak dapat** memperbaiki ekor yang tidak pernah muncul di sampel (itu tugas OI-11 dan OI-25). `s0 = 0,5` adalah penilaian, bukan fakta; karena itu ia parameter yang terlihat dan disensitivitaskan (E-20).
- **Rujukan:** 10.4, 17.21. **Pemicu:** E-20 menunjukkan `shrink` secara sistematis salah kalibrasi pada coverage walk-forward.

#### OI-27 — Rentang valid pagar panel 🟦
- **Keputusan:** rentang di skema (16.4) adalah **nilai awal**; finalisasi lewat E-16 (apakah rentang menghasilkan hasil wajar, apakah run log menangkap pencarian konfigurasi berlebihan).

### 2.4 Status akhir

| Status | Item |
|---|---|
| ✅ Terkunci (desain selesai) | OI-01..OI-10, OI-11, OI-15, OI-16, OI-17, OI-20, OI-21, OI-23, OI-26 |
| 🟦 Terkunci, **nilai angka menunggu eksperimen** | OI-12, OI-13, OI-18, OI-19, OI-22, OI-24, OI-25, OI-27 (+ `s0` dan ambang deteksi sizing di bawah OI-26/OI-11) |
| ⏸ Ditunda dengan pemicu | OI-14 |

Tiga hal yang perlu dibaca jujur:

1. 🟦 **bukan kebingungan**: angkanya hanya dapat dibuktikan dengan data (Fase 1–2), jadi menebaknya sekarang justru melanggar P14.
2. OI-12, 13, 14, 16, 17 **belum pernah dibedah satu per satu**; statusnya keputusan kerja `[WORKING]` hasil persetujuan menyeluruh, bukan hasil diskusi mendalam.
3. "Terkunci" ≠ "mutlak". Default disusun **tanpa melihat data pemilik proyek**; karena itu setiap keputusan terkunci membawa pemicu buka-ulang (21.4) — disiplin yang sama dengan pembekuan ambang validasi.

---

## 3. Prinsip Desain

| # | Prinsip | Konsekuensi praktis |
|---|---|---|
| **P1** | **Kalibrasi di atas ramalan.** Pita 90% harus menangkap hasil nyata ±90% dari waktu. | Kriteria sukses = coverage, bukan profit |
| **P2** | **Input > N.** Error model tidak mengecil dengan menambah path. | Anggaran usaha ke kualitas input & validasi, bukan jumlah path |
| **P3** | **Baseline drift-nol (tanpa informasi arah).** Dengan drift nol, P(TP sebelum SL) hanya fungsi geometri jarak; BUY dan SELL identik. Ini **null hypothesis** bagi klaim arah, bukan larangan meramal. | Report lapisan risiko tidak memuat informasi arah; setiap klaim arah wajib mengalahkan baseline ini di luar sampel (D-45); *label-swap test* tetap untuk generator Mode P |
| **P4** | **GBM = null hypothesis.** | Edge yang "ditemukan" di data tanpa struktur = bug atau overfit |
| **P5** | **Pertahankan struktur data asli.** Mengacak urutan menghancurkan dependensi. | Default block bootstrap (blok waktu), bukan shuffle iid |
| **P6** | **Kompleksitas harus "membayar tiket".** | Komponen baru dipertahankan hanya bila memperbaiki kalibrasi (ablation) |
| **P7** | **Reproducibility mutlak.** | Seed, `SeedSequence.spawn`, hash dataset & konfigurasi, versi library tercatat |
| **P8** | **Hasil punya umur.** | Status validity FRESH/AGING/STALE/INVALID |
| **P9** | **Jujur soal ekor.** | Laporkan sampel efektif di ekor dan CI estimasinya |
| **P10** | **Monte Carlo membatasi dan mengaudit; tidak mengoptimasi sinyal.** | Hindari feedback loop; lapisan ramalan (Addendum A01) hanya dinilai di luar sampel dan tidak menyetel EA |
| **P11** | **Satu simbol per run.** | GUI mengunci; report menyatakan lingkup |
| **P12** | **Identitas = teknis, tag = deskriptif.** | Tag tidak otomatis alasan menggabung data |
| **P13** | **Ledger sintetis = asumsi, bukan data.** | Tidak dicampur; `data_origin` eksplisit |
| **P14** | **Bekukan ambang sebelum melihat hasil.** | Ambang validasi dan gerbang dikunci lebih dulu |
| **P15** | **Report bebas keputusan.** | PASS/WAIT diturunkan script terpisah |
| **P16** | **GUI bebas, tapi berpagar dan tercatat.** | Tiga level, rentang valid, hash konfigurasi di report |
| **P17** | **Sizing diperiksa sebelum `k*` dipercaya.** | EA yang menaikkan lot setelah rugi membuat bootstrap mentah meremehkan ekor; `sizing_diagnostics` per magic, `risk_scope`, `tail_reliability` (7.12, 10.5) |
| **P18** | **Estimasi diberi label.** | Drawdown mengambang dari bar = `ESTIMATE`; ambang sementara 🟦 diberi `thresholds_status`; tidak ada angka estimasi yang tampil sebagai fakta |
| **P19** | **Lab hanya membaca.** | Tidak ada koneksi ke EA pihak ketiga, tidak ada order; Recorder EA bersifat pasif (D-36) |
| **P20** | **Satu skema = satu sumber kebenaran.** | Form WebUI, validator server, dan CLI memakai `param_schema.json`; menambah parameter = satu entri (Bagian 16) |

### 3.1 Batas kemampuan (capability boundary)

| Keputusan | Bisa dibantu report? | Peran yang valid |
|---|---|---|
| Arah (BUY vs SELL) | **Tidak oleh lapisan risiko; ya, bersyarat, oleh Mode F** | Lapisan risiko tidak punya informasi arah. Mode F (Addendum A01) memberi probabilitas arah yang **terkalibrasi** dan hanya boleh dipakai bila `directional_skill = DEMONSTRATED` |
| Go / No-go (WAIT) | **Ya** | **Izin risiko** (gerbang v0.3): validity, batas eksposur, posisi drawdown live vs distribusi simulasi, kualitas data. Arah (LONG/SHORT) ditambahkan gerbang v0.4 hanya bila izin risiko PASS **dan** skill arah terbukti (Addendum A01) |
| Ukuran eksposur | **Ya** | Keunggulan utama: batas `k*` (dalam lot, `lot*`) yang menjaga P(DD > X%) ≤ α; berlaku bila sizing andal (7.12) |
| Audit edge dari sumber lain | **Ya** (fase lanjut) | Menerjemahkan klaim edge eksternal menjadi distribusi hasil & ketahanannya; **audit arah EA** dari riwayat deal dikerjakan Mode F (Addendum A01) |

**Fakta matematis di balik P3** (zero drift, monitoring kontinu, horizon tak terbatas):

$$P(\text{TP duluan}) = \frac{d_{SL}}{d_{TP} + d_{SL}}$$

Tidak ada variabel arah. Inilah sifat **baseline**: tanpa informasi tambahan tidak ada keunggulan arah, sehingga keunggulan hanya bisa datang dari drift atau sinyal yang **terbukti** (Addendum A01, A3). **Label-swap test:** jika menukar label BUY ↔ SELL tidak mengubah report, report tidak mengandung informasi arah. Pada horizon terbatas dan monitoring diskret sebagian path *timeout* (tidak menyentuh TP maupun SL); itu dilaporkan sebagai kategori sendiri.

### 3.2 PASS/WAIT (gerbang v0.3) adalah *izin risiko*, bukan sinyal

- **PASS** = kondisi risiko masih dalam batas (report berlaku, eksposur di bawah `k*`, drawdown live di dalam distribusi, data memadai).
- **WAIT** = report basi/tidak valid, eksposur melebihi batas, drawdown live menembus persentil tinggi, atau data tidak memadai.
- Pada gerbang v0.3 (lapisan risiko): PASS ≠ "saatnya BUY"; WAIT ≠ "harga akan turun". Arah baru muncul di gerbang v0.4 (LONG/SHORT) dan hanya setelah skill terbukti (Addendum A01, A6). Report **counterfactual** (`risk_scope = signal_only_counterfactual`) dan report dengan ekor **tidak andal** tidak pernah PASS; akun **demo** hanya memberi flag. Detail di Bagian 15.

### 3.2.1 Catatan pada Mode L: edge in-sample ikut terbawa

Bootstrap atas P&L historis **mempertahankan rata-rata in-sample** (termasuk edge, yang bisa overstated). Hasil Mode L karena itu bersyarat pada "edge historis bertahan". Masalah ini **diselesaikan di 10.4** (OI-26, D-29, D-30): kebijakan edge tiga lapis dengan shrinkage satu arah, `k*` untuk tiap kebijakan, dan flag `edge_dependence`. Sizing yang bergantung pada hasil sebelumnya (EA yang menaikkan lot setelah rugi) adalah sumber optimisme **terpisah** dan ditangani di 7.12 dan 10.5.

---

## 4. Fondasi Matematika (ringkas)

### 4.1 Ide inti

Jika jawaban tidak bisa dihitung secara analitis, **sampel acak banyak kali, lalu baca polanya.** Estimasi sebuah ekspektasi dengan rata-rata sampel:

$$\mathbb{E}[f(X)] \approx \frac{1}{N}\sum_{i=1}^{N} f(X_i)$$

### 4.2 Dua pilar

| Pilar | Pernyataan | Fungsi dalam lab |
|---|---|---|
| **Law of Large Numbers** | Rata-rata sampel konvergen ke nilai ekspektasi saat N → ∞ | Menjamin estimator valid |
| **Central Limit Theorem** | Error ≈ σ/√N | Memberi ukuran seberapa akurat estimasi (sampling error) |

Konsekuensi: error 10× lebih kecil butuh **100×** lebih banyak sampel. Keunggulannya, laju ini **tidak bergantung dimensi** masalah.

### 4.3 Dua jenis error

| Jenis error | Sumber | Turun dengan N lebih besar? |
|---|---|---|
| **Sampling error** | Jumlah path terbatas | **Ya** (∝ 1/√N) |
| **Model / input error** | Asumsi, parameter, atau data yang salah | **Tidak sama sekali** |

> Simulasi 100 juta path dengan input salah hanya menghasilkan jawaban salah yang presisi.

### 4.4 Pengaruh input (tidak setara)

| Input | Pengaruh | Seberapa mudah diestimasi |
|---|---|---|
| Volatilitas σ | Besar | Relatif mudah |
| Drift μ | Besar | **Hampir mustahil** (SE ≈ σ/√T; butuh puluhan tahun data untuk membedakan drift kecil dari nol) → default konservatif μ = 0 |
| Korelasi antar instrumen | Besar, berbahaya | Naik ke arah 1 saat krisis; data tenang menyesatkan |
| Bentuk distribusi (fat tail) | Mengubah probabilitas kejadian ekstrem berkali-kali lipat | Sulit di ekor (sampel sedikit) |

### 4.5 PRNG

Python tidak menghasilkan angka "benar-benar acak", melainkan **Pseudo-Random Number Generator** deterministik (NumPy modern: **PCG64**). Seed sama → hasil sama. Distribusi non-uniform dihasilkan dari uniform lewat transformasi (inverse transform, Box–Muller/ziggurat, dll). Vectorization NumPy memproses jutaan sampel tanpa loop Python.

### 4.6 Volatility drag (koreksi Itô)

Pada GBM, rata-rata harga tumbuh e^{μt}, tetapi **median** jalur individu tumbuh sebagai e^{(μ − σ²/2)t}. Volatilitas tinggi merusak compounding; ini bukan bug simulasi.

$$S_{t+\Delta t} = S_t \exp\!\Big[(\mu - \tfrac{1}{2}\sigma^2)\Delta t + \sigma\sqrt{\Delta t}\,Z\Big],\quad Z\sim N(0,1)$$

---

## 5. Taksonomi Sumber Randomness

Semua metode adalah Monte Carlo; bedanya **dari mana randomness datang**.

| Keluarga | Contoh | Sumber randomness | Asumsi model | Ketergantungan pada data |
|---|---|---|---|---|
| **Generator murni** | Estimasi π, uji konvergensi | PRNG | Tidak ada (uji sifat metode) | Tidak ada |
| **Parametrik** | GBM, GARCH-t, jump-diffusion, Heston | Model yang diasumsikan | **Tinggi** | Rendah (hanya kalibrasi parameter) |
| **Non-parametrik** | Shuffle, iid bootstrap, block bootstrap | Data sendiri | **Rendah** | **Tinggi** (kualitas & jumlah data) |
| **Semi-parametrik** | Filtered Historical Simulation | Model dinamika + residual empiris | Menengah | Menengah–tinggi |

Semakin ke bawah di tabel: asumsi buatan berkurang, ketergantungan pada kualitas dan jumlah data naik.

---

## 6. Dua Mode Simulasi: Ledger vs Price (paralel, backbone bersama)

Keputusan arsitektur: **apa yang diacak?** Keduanya dibangun **paralel** di atas backbone yang sama (D-12).

```mermaid
flowchart LR
    subgraph L["Mode L - Ledger blok waktu - data nyata MT5"]
        L1["Deal MT5"] --> L2["Posisi per position_id"] --> L3["P&L per blok waktu"] --> L4["Block bootstrap + outer replicate"] --> L5["Kurva ekuitas"]
    end
    subgraph P["Mode P - Price - Known-Truth Lab dulu"]
        P1["Return nyata atau sintetis"] --> P2["Kalibrasi GARCH(1,1)"] --> P3["FHS + EVT"] --> P4["Replay aturan + biaya"] --> P5["Kurva ekuitas"]
    end
    L5 --> B["Backbone bersama: metrik, exposure analysis, validasi, report JSON"]
    P5 --> B
```

| Aspek | **Mode L (Ledger, blok waktu)** | **Mode P (Price)** |
|---|---|---|
| Yang diacak | Potongan berurutan aliran P&L satu simbol | Harga sintetis (return) |
| Strategy-agnostic? | **Ya** (strategi = kotak hitam) | Tidak (aturan di-replay di tiap path) |
| Menangkap tumpang tindih / hedge | **Ya** (P&L diagregasi per blok waktu) | Bergantung pada replay aturan |
| Menjawab | Batas eksposur, risiko jalur, ketidakpastian expectancy | Ketahanan di kondisi yang tak pernah terjadi, stres biaya/spread |
| Data | Ledger riil dari MT5 | Bar (return) riil, atau sintetis (Known-Truth Lab) |
| Kecepatan | Sangat cepat (vectorized) | Bisa lambat bila aturan stateful (Numba) |
| Risiko utama | Edge in-sample ikut terbawa (kebijakan edge, 10.4); lot dinamis membuat ekor diremehkan (7.12, 10.5); blok waktu terlalu pendek memutus dependensi | Model harga salah; replay aturan tidak identik dengan aslinya |
| Peran di fase awal | **Data nyata** | **Known-Truth Lab sintetis** |

**Backbone bersama:** definisi metrik (Bagian 11), exposure analysis, penghitung CI, validasi (Bagian 13), penulis report JSON (Bagian 14), dan gerbang konsumen (Bagian 15). Generator adalah satu-satunya bagian yang berbeda; keduanya bermuara ke matriks ekuitas N × (T+1). Pada Mode L, aliran yang diacak adalah **P&L per lot** (`k` = ukuran lot; 7.12.5) setelah sizing-nya diperiksa, dan kebijakan edge (10.4) diterapkan sebelum drawdown dihitung.

---

## 7. Arsitektur Data dan Ledger

### 7.1 Sumber data

| Sumber | Isi | Cara |
|---|---|---|
| **Riwayat deal akun MT5** | deal masuk/keluar, magic, simbol, volume, profit, komisi, swap, comment, `position_id` | `history_deals_get` (butuh terminal MT5, Windows) |
| **Bar OHLC** | M15 default; M1/tick untuk validasi | `copy_rates_range` / ekspor |
| **Konfigurasi panel kontrol** | simbol, timeframe, rentang, sumber bar/tick, identitas strategi, mode lot | Bagian 16 |
| **Info akun, spesifikasi simbol, jam server** | `account_info` (mode demo/live), `symbol_info` (contract size, volume min/step/max), tick terakhir untuk offset waktu | E2 (7.17) |
| **Rekaman Recorder EA** (opsional) | equity, balance, margin, posisi terbuka per snapshot | EA pasif (7.17, 17.28) |

Semua aspek (rentang riwayat, simbol, timeframe, bar vs tick) dapat diatur di panel (D-08). Ada **tiga cara** memperoleh data (`mt5_api` default, `file_import`, `recorder_ea`; 7.17). Lab **hanya membaca riwayat** dan tidak pernah terhubung ke EA pihak ketiga (D-36).

### 7.2 Kelas dataset

| Kelas | Isi minimal | Catatan |
|---|---|---|
| `PriceSeries` | timestamp, OHLC (atau tick), frekuensi | Masuk sebagai **log return**, bukan harga mentah |
| `PositionLedger` | open/close time, side, volume, **harga buka**, magic, simbol, comment, P&L bersih, **P&L per lot** | Hasil perakitan deal → posisi (7.4) |
| `TimeBucketSeries` | P&L terealisasi per blok waktu | **Unit resample default Mode L** |
| `ExecutionCosts` | spread, slippage, komisi, swap | Dikalibrasi dari riwayat; variabel acak (Mode P) |
| `AccountState` | modal awal (referensi), leverage, margin, **mode akun** | State awal & batasan, **bukan** sumber randomness |
| `SymbolSpec` | contract size, volume min/step/max, margin per lot | Konversi `k` ↔ lot, estimasi floating (7.12.5, 7.15) |
| `ServerClock` | epoch tick server dan UTC | Offset waktu server (7.14) |
| `SizingProfile` | diagnostik lot per magic, klasifikasi, `risk_scope`, `tail_reliability` | Kelayakan `k*` (7.12) |
| `BalanceOps` | deposit/withdrawal (deal tipe balance) | Dikeluarkan dari P&L (7.13) |

### 7.3 Identitas strategi, tag, dan pooling

**Definisi operasional.** "Strategi" = kelompok trade dengan aturan entry/exit, aturan ukuran risiko, dan skala waktu holding yang konsisten dan **dapat diidentifikasi dari data**. Uji: *"wajarkah trade-trade ini dicampur dalam satu kolam bootstrap?"*

`strategy_id = magic number (+ simbol) (+ versi)`

| Sumber identitas | Catatan |
|---|---|
| Magic number | Satu EA = satu magic; trade manual biasanya magic 0 |
| Simbol | Satu simbol per run (D-20) |
| Comment deal | Ambil dari deal **masuk** (broker bisa menimpa comment saat close, mis. `[sl]`/`[tp]`) |
| Segmen waktu / versi | Sebelum dan sesudah strategi dimodifikasi (OI-23): `strategy.version_from` + `strategy.version_tag` (D-42) |

**Tag deskriptif** (tidak mengubah perhitungan kecuali pooling aktif):

| Dimensi | Contoh | Sumber |
|---|---|---|
| Horizon / tempo | Scalping, Day Trading, Swing, Position | Disarankan otomatis (median durasi holding), user bisa menolak |
| Gaya setup | Trend Following, Range, Breakout, Pullback, News | **Manual** (tidak bisa ditebak dari data MT5) |

**Pooling opsional:** bila user menggabung beberapa strategi, sistem menjalankan `homogeneity_diagnostics` (uji KS berpasangan atas P&L per lot) dan memberi **peringatan**, bukan larangan. Karena default sekarang blok waktu pada aliran satu simbol (EA + manual sudah tergabung), pooling jarang dipakai; atribusi per `strategy_id` tetap penting untuk membedah **kontribusi** tiap strategi.

| Elemen GUI | Pengaruh ke perhitungan |
|---|---|
| Sumber identitas (magic / comment / grup manual) | **Ya** — menentukan `strategy_id` |
| Tag Horizon, tag Gaya | Tidak (label, filter, tampilan) |
| Saran tag otomatis | Tidak |
| Pooling + diagnostik homogenitas | **Ya**, hanya saat diaktifkan |

### 7.4 Perakitan ledger (deal → posisi)

```
 history_deals_get (DataFrame deal)
   │  keluarkan: deal tanpa simbol / tipe balance (deposit, withdrawal) → dicatat di balance_operations (7.13)
   ▼
 kelompokkan per position_id
   │  deal MASUK (entry=0)  → open_time, side, volume, magic, comment
   │  deal KELUAR (entry=1/2/3) → close_time (terakhir)
   │  net_pnl = Σ (profit + commission + swap + fee) semua deal dalam posisi
   ▼
 PositionLedger  (satu baris = satu posisi)
   │  tandai: posisi masih terbuka ; posisi tanpa deal masuk di jendela data (dibuang & dihitung)
   ▼
 aggregate per blok waktu (close_time) → TimeBucketSeries
```

```mermaid
flowchart TD
    A["Deal MT5 mentah"] --> B["Keluarkan deal balance: dicatat, tidak masuk P&L"]
    B --> C["Kelompokkan per position_id"]
    C --> D["Hitung net P&L per posisi"]
    D --> E{"Ada deal masuk di jendela data?"}
    E -- tidak --> F["Dibuang dan dicatat di assembly_counts"]
    E -- ya --> G{"Sudah ada deal keluar?"}
    G -- tidak --> H["Posisi terbuka: dicatat, tidak ikut ledger"]
    G -- ya --> I["PositionLedger"]
    I --> J["Agregasi per blok waktu"]
    J --> K["TimeBucketSeries"]
```

Aturan tambahan:

1. **Deal ≠ posisi.** Satu posisi = deal masuk + satu atau lebih deal keluar (partial close).
2. **P&L bersih** = profit + komisi + swap (+ fee). Komisi sering dibebankan di deal masuk **dan** keluar; menjumlah semua deal dalam posisi menangkap keduanya.
3. **Normalisasi:** **P&L per lot** (`pnl_per_lot = net_pnl / volume`) adalah normalisasi default agar `k` = ukuran lot (7.12.5). R-multiple hanya bila SL awal bisa dipulihkan; SL dapat diubah belakangan, jadi R-multiple perlu verifikasi.
4. **Filter:** simbol, magic number, rentang tanggal, versi.
5. **Kelengkapan riwayat:** broker/terminal membatasi rentang riwayat; kelengkapan dicek eksplisit (OI-20/E-15).
6. **Hasil perakitan dicatat** di `ledger.assembly_counts`: jumlah posisi tertutup, masih terbuka, dibuang; operasi balance di `ledger.balance_operations`.
7. **Harga buka** (`open_price`) dibawa ke ledger untuk estimasi drawdown mengambang (7.15).

### 7.5 Hedging, tumpang tindih, dan blok waktu

Akun **hedging** dengan EA yang membuka banyak posisi sekaligus (averaging/grid/recovery) berarti:

- Risiko akun ditentukan oleh **eksposur bersih sepanjang waktu**, bukan urutan trade satu per satu.
- Resample per trade menghancurkan struktur tumpang tindih dan hedge → drawdown diremehkan.
- P&L trade tertutup tidak menangkap **drawdown mengambang** selama posisi terbuka.

**Keputusan (D-19, D-23):**

| Elemen | Aturan |
|---|---|
| Unit resample default | **Blok waktu** (default 1 hari kerja) pada aliran P&L satu simbol; EA + manual digabung, atribusi per `strategy_id` disimpan |
| Mode pembanding | Resample per-trade (iid / stationary) tetap tersedia; selisihnya dengan blok waktu dilaporkan di `model_risk` (E-13) |
| Diagnostik tumpang tindih | `avg_concurrent_positions`, `pct_active_time_multi_position`, `hedge_fraction_of_active_time` masuk report |
| Rekomendasi otomatis | Bila tumpang tindih signifikan, sistem merekomendasikan blok waktu dan memperingatkan mode per-trade |
| Hari tanpa aktivitas | Bucket bernilai 0 (frekuensi trading adalah bagian dari prosesnya) |
| P&L akhir pekan | Close di Sabtu/Minggu digeser ke Senin agar total P&L tidak hilang |
| Drawdown mengambang | **Diestimasi** dari bar M15 (default, berlabel `ESTIMATE`) atau direkam Recorder EA ke depan; mode `off` memberi peringatan eksplisit (7.15, OI-25) |

### 7.6 Data sufficiency gate (bertingkat, per `strategy_id`)

```mermaid
flowchart TD
    A["Ledger per strategy_id"] --> B{"Jumlah posisi dan blok?"}
    B -- "di bawah ambang tolak" --> R["REJECT: simulasi ditolak"]
    B -- "antara ambang tolak dan normal" --> LC["LOW_CONFIDENCE: jalan, CI melebar, flag di report"]
    B -- "di atas ambang normal" --> N["NORMAL"]
    R --> F["Opsi: pindah Mode P atau ledger sintetis berlabel asumsi"]
    LC --> W["Gerbang konsumen: WAIT secara default"]
```

- Ambang angka **belum ditentukan** (`UNCALIBRATED`, OI-19 🟦); ditentukan lewat eksperimen E-10 dan E-14 (berapa data untuk membuktikan edge kecil / menstabilkan estimasi).
- Gate berlaku **per strategi**; strategi bertrade tipis ditandai sendiri dan tidak ditolong strategi lain.

### 7.7 Ledger sintetis: tambahan asumsi, bukan data

| Aturan | Isi |
|---|---|
| Jangan campur | Ledger nyata dan sintetis **tidak** digabung dalam satu dataset |
| Label tegas | `ledger.data_origin = "real" \| "synthetic"` (nilai `"mixed"` ditolak). `scope.account_mode` (demo/live) **terpisah** (7.16): ledger akun demo tetap `real` |
| Status report | Report berbasis sintetis = **"asumsi"**, bukan bukti; gerbang konsumen otomatis WAIT |
| Fallback lebih jujur | Bila trade nyata kurang: (a) pindah ke Mode P (harga sintetis + replay aturan), atau (b) tetap pakai trade nyata dengan interval melebar + `LOW_CONFIDENCE` |
| Kegunaan sah | Eksplorasi *what-if* dan Known-Truth Lab |

### 7.8 Aturan perlakuan input

1. **Harga → log return.** Hitung σ, distribusi empiris, atau bootstrap dari return.
2. **OHLC lebih kaya dari close-only.** Estimator volatilitas efisien:
   - Parkinson: $\hat\sigma^2 = \frac{1}{4\ln 2}\,\big(\ln\frac{H}{L}\big)^2$
   - Garman–Klass: $\hat\sigma^2 = \tfrac{1}{2}\big(\ln\frac{H}{L}\big)^2 - (2\ln 2 - 1)\big(\ln\frac{C}{O}\big)^2$
3. **Ambiguitas intrabar.** Dari OHLC tidak diketahui apakah High atau Low lebih dulu; simulasi "SL vs TP mana duluan" butuh tick atau asumsi eksplisit (OI-13).
4. **Indikator bukan input distribusi** (double-counting). Pakai indikator sebagai bagian dari *aturan sistem* yang dihitung ulang di atas tiap path sintetis; ATR boleh sebagai estimator volatilitas.
5. **Info akun = state awal + batasan.**
6. **Drift Mode P default μ = 0**, sebagai **baseline / null hypothesis**; drift ≠ 0 adalah klaim arah dan hanya sah lewat Mode F (Addendum A01, D-45). (Mode L: lihat 10.4 dan OI-26.)
7. **Pola intraday:** data M15 punya pola volatilitas per sesi (Asia/London/NY); kalibrasi Mode P perlu memperhitungkannya (OI-14/OI-20).

### 7.9 Pemeriksaan kualitas data (wajib sebelum kalibrasi)

| Cek | Tindakan bila gagal |
|---|---|
| Timestamp monoton, tanpa duplikat | Bersihkan / tolak |
| Gap besar (akhir pekan vs gap abnormal) | Tandai; jangan diperlakukan sebagai return biasa |
| Outlier ekstrem | Investigasi; jangan dibuang otomatis (bisa ekor asli) |
| Look-ahead leakage | Kalibrasi hanya dari data **sebelum** titik forecast |
| Survivorship / seleksi | Tandai di report |
| Jumlah observasi minimum per metode | Tolak metode yang tak didukung ukuran data (gate 7.6) |
| **Waktu server MT5** | Waktu deal/bar adalah waktu server broker (offset/DST); auto-detect + override, catat aturan, bucket menurut hari server (7.14, OI-20) |
| **Operasi balance** | Deposit/withdrawal dikeluarkan dari P&L dan ditangani di modal referensi eksplisit (7.13, OI-21) |
| **Kelengkapan riwayat** | Cek rentang aktual vs yang diminta; tandai bila terpotong broker |
| **Integritas perakitan** | Σ P&L posisi = Σ P&L deal terkait; Σ P&L bucket = Σ P&L posisi (uji di 13 / 18.5) |
| **Sizing per magic** | `sizing_diagnostics`; deklarasi pengguna vs bukti data; mismatch = peringatan (7.12) |
| **Mode akun** | `account_mode` dari `account_info` atau pilihan pengguna; demo = flag, bukan penolakan (7.16) |

### 7.10 Manifest dataset

Tiap dataset dicatat: nama, sumber (konektor E2), rentang waktu, frekuensi, jumlah observasi, hash SHA-256, transformasi, aturan waktu server yang dipakai, hasil cek kualitas. Disalin ke `provenance` di report.

### 7.11 Lingkup satu simbol

Satu run = **satu simbol**, dipilih di GUI; menjalankan simbol A lalu B secara berurutan aman (run terpisah, report terpisah). Report wajib memuat `scope.single_symbol = true`, `scope.covers_other_symbols = false`: bila akun memegang simbol lain secara bersamaan (equity dan margin dipakai bersama), **risiko akun total tidak terwakili**.

### 7.12 Sizing per strategi: FIX LOT vs DYNAMIC LOT (OI-11, OI-22)

**Masalah.** `k*` menjawab "berapa kelipatan ukuran historis yang masih aman". Itu bermakna hanya bila ukuran posisi **tidak bergantung pada hasil sebelumnya**. EA yang menaikkan lot setelah rugi (martingale, grid, recovery) melanggar asumsi itu: bootstrap P&L mentah hanya dapat menyusun ulang kerugian yang pernah terjadi, sementara risiko sebenarnya datang dari rangkaian rugi yang membuat lot membesar **melampaui apa pun yang ada di riwayat**. Hasilnya: ekor diremehkan dengan presisi yang menipu.

**Keputusan (D-25..D-28).** Sizing diperiksa **sebelum** `k*` dipercaya, per `strategy_id` (per magic number):

```mermaid
flowchart TD
    A["PositionLedger per magic"] --> B["sizing_diagnostics"]
    B --> C{"Lot identik di semua posisi?"}
    C -- ya --> F["detected = FIX_LOT"]
    C -- tidak --> D{"Posisi cukup untuk uji?"}
    D -- tidak --> U["state_dependent = tak dapat ditentukan"]
    D -- ya --> E{"Lot bergantung pada hasil sebelumnya?"}
    E -- tidak --> G["DYNAMIC_LOT, state_dependent = false"]
    E -- ya --> H["DYNAMIC_LOT, state_dependent = true, arah up_after_loss atau up_after_win"]
    F --> M["Bandingkan dengan deklarasi pengguna"]
    U --> M
    G --> M
    H --> M
    M --> W["mismatch_warnings: peringatan, bukan penolakan"]
```

#### 7.12.1 Diagnostik per magic

| Field | Arti |
|---|---|
| `n_positions` | Jumlah posisi tertutup pada magic itu |
| `distinct_lots` | Jumlah nilai lot berbeda (dibulatkan 8 desimal) |
| `lot_min` / `lot_median` / `lot_max` / `lot_cv` | Sebaran ukuran lot |
| `spearman_lot_vs_prev_result` (+ `p_value`) | Korelasi peringkat antara lot dan **P&L posisi terakhir yang sudah ditutup** saat posisi ini dibuka. Negatif = lot naik setelah hasil buruk |
| `after_loss_vs_after_win_lot_ratio` | Median lot setelah rugi ÷ median lot setelah untung |
| `classification` | `detected_mode`, `state_dependent`, `direction` |

"Hasil sebelumnya" = posisi pada magic yang sama dengan `close_time ≤ open_time` posisi ini (bukan dirinya sendiri). **Keterbatasan:** basket yang ditutup serentak pada detik yang sama memiliki urutan antar-posisi tak terdefinisi; fungsi mengambil yang terakhir dalam urutan data.

#### 7.12.2 Klasifikasi

| Hasil | Aturan | Sifat |
|---|---|---|
| `FIX_LOT` | `distinct_lots == 1` | **Keras** (satu-satunya aturan yang tidak bergantung ambang) |
| `NEAR_FIXED` | `distinct_lots > 1` dan `lot_cv <` ambang (awal 0,05) | 🟦 ambang sementara |
| `DYNAMIC_LOT` | selain itu | — |
| `state_dependent = true` | `abs(spearman) ≥` ambang (awal 0,20) dengan p < 0,01, **atau** rasio setelah-rugi/setelah-untung ≥ 1,25 (atau ≤ 0,8) | 🟦 ambang sementara |
| `state_dependent = null` | posisi < 30, atau uji tidak dapat dihitung | **Tidak ditebak** |

**Definisi operasional "fix lot" ditetapkan dari data nyata di E-15/E-18, bukan ditebak** (konfirmasi pemilik proyek 2026-12-03). Semua ambang ada di skema parameter Expert (`sizing.detect.*`) dan berstatus `provisional` di report sampai dibekukan.

#### 7.12.3 Menu pengguna dan peringatan mismatch

Per strategi, pengguna memilih **FIX LOT** atau **DYNAMIC LOT**; panel menampilkan **lencana "terdeteksi"** dari 7.12.2. Pilihan tidak pernah ditolak, hanya diperingatkan:

| Deklarasi | Terdeteksi | Peringatan |
|---|---|---|
| FIX LOT | DYNAMIC_LOT | `declared_fix_lot_but_data_shows_dynamic_lot` |
| FIX LOT | `state_dependent = true` | `declared_fix_lot_but_lot_depends_on_previous_result` |
| DYNAMIC LOT | FIX_LOT | `declared_dynamic_lot_but_data_shows_fix_lot` |

#### 7.12.4 Cakupan v1

| Mode | Sub-pilihan | Menjawab | `risk_scope` | `tail_reliability` | Gerbang |
|---|---|---|---|---|---|
| FIX LOT | — | Risiko EA pada lot yang dievaluasi (default: lot historis; atau lot manual) | `as_traded` | `RELIABLE` | Normal |
| DYNAMIC LOT | **fixed-lot counterfactual** (default) | "Risiko **sinyal**" bila lot dibuat tetap; **bukan** risiko EA asli | `signal_only_counterfactual` | `RELIABLE` (hanya untuk risiko sinyal) | **WAIT, tidak boleh PASS** |
| DYNAMIC LOT | **as-traded** (P&L mentah) | Perilaku historis apa adanya | `as_traded` | `UNRELIABLE` bila `state_dependent` (peringatan "ekor tidak andal"); selain itu `RELIABLE` | **WAIT** bila UNRELIABLE |
| DYNAMIC LOT | replay aturan lot di path sintetis | Risiko EA asli termasuk eskalasi lot | — | — | ⏸ **ditunda** (pemicu di 2.3, OI-11) |

**Penting.** FIX LOT **tidak** menghapus risiko grid/averaging: posisi tumpang tindih dan drawdown mengambang tetap ada pada lot tetap. Karena itu blok waktu (7.5) dan estimasi floating (7.15) tetap berlaku di semua mode.

Bila `state_dependent = true` untuk salah satu magic, **headline otomatis pindah ke `k*_zero`** (10.4) dan report memuat `headline_policy_reason = "sizing_state_dependent_auto_switch_to_zero"`. Pengguna dapat menimpa dengan peringatan.

#### 7.12.5 Satuan `k`, normalisasi per lot, dan lot manual

| Skenario | Aliran yang di-bootstrap | `unit` | `reference_lot` | `lot* = floor_to_step(k* × reference_lot)` |
|---|---|---|---|---|
| FIX LOT / counterfactual | `pnl_per_lot` (P&L per **1,0 lot**) | `lot` | 1,0 | `k*` langsung = lot maksimum |
| DYNAMIC as-traded | `net_pnl` (mata uang akun) | `x_historical_median_lot` | lot median historis | kelipatan lot historis |

**Lot manual (FIX LOT)** — field `sizing.fix_lot.value`:

| Aturan | Perlakuan |
|---|---|
| < 0,01 atau bukan angka/NaN | **Error keras** (satu-satunya) |
| ≥ 0,01 | **Diterima, tanpa batas atas** (100 lot pun boleh) |
| Kosong | Memakai lot median historis terdeteksi |
| Bukan kelipatan `volume_step` | Peringatan (`lot_not_multiple_of_step`) |
| ≥ 10 lot | Peringatan `large_lot` (nilai awal 🟦) |
| < `volume_min` / > `volume_max` broker | Peringatan |
| Margin yang dibutuhkan > free margin | Peringatan `margin_insufficient_for_lot` |

Panel juga menampilkan konversi dua arah `lot ↔ k` (`lot_to_k`, `k_to_lot`; kode 17.22). Slippage tak linier pada lot besar **tidak dimodelkan** (OI-22) dan diumumkan di `warnings`.

### 7.13 Operasi balance dan modal referensi (OI-21)

MT5 mencatat deposit/withdrawal sebagai deal bertipe `DEAL_TYPE_BALANCE` (2) tanpa simbol. Pengguna dengan withdrawal 1–2 kali per bulan akan mendapat P&L dan drawdown yang rusak bila deal ini terbaca sebagai untung/rugi.

| Aturan | Isi |
|---|---|
| Pengecualian | Deal tanpa simbol (balance, kredit, koreksi) **tidak** masuk P&L (`assemble_positions` membuangnya) |
| Pelaporan | `ledger.balance_operations`: jumlah dan total deposit/withdrawal, `excluded_from_pnl = true` |
| Basis drawdown % | **Modal referensi eksplisit** (`account.reference_capital`), konstan sepanjang jendela. Withdrawal tidak mengubah penyebut |
| Saran otomatis | `saldo_sekarang − Σ semua mutasi dalam jendela`. **Bila jendela memuat pendanaan awal akun, hasilnya ≤ 0 → tidak ada saran; pengguna wajib mengisi manual** |
| Akun demo | Deposit awal demo yang besar dikeluarkan lewat aturan yang sama; modal referensi tetap input pengguna |
| Jejak audit | `balance_operations.reference_capital.source` ∈ {`user`, alasan saran} |

Implikasi yang diumumkan: karena penyebut konstan, withdrawal besar di tengah jendela membuat drawdown **historis** terbaca relatif terhadap modal referensi, bukan terhadap saldo saat itu.

### 7.14 Waktu server MT5 (OI-20)

Waktu deal dan bar di MT5 adalah **waktu server broker**, bukan UTC. Offset dan DST menggeser batas hari bucket dan penempatan akhir pekan.

| Mode `server_time.mode` | Arti |
|---|---|
| `auto` (default) | Offset = `round((waktu_tick_server − waktu_UTC) / 30 menit) × 0,5 jam`, dibaca **saat pasar buka**. Saat akhir pekan tidak dapat dideteksi → pakai nilai tersimpan terakhir atau minta pengguna memilih |
| `fixed` | Offset tetap (jam), tanpa DST |
| `zone` | Zona IANA (mis. `Europe/Athens`), DST mengikuti zona itu |
| `ny_close_plus7` | Server = waktu New York + 7 jam: **GMT+2 musim dingin / GMT+3 musim panas dengan tanggal DST Amerika**. Umum di broker forex dan membuat hari server berganti pada penutupan New York |

**Mengapa aturan ini perlu dropdown.** Pada 15 Maret 2026 DST Amerika sudah mulai (8 Maret) tetapi DST Eropa belum (29 Maret): `ny_close_plus7` memberi GMT+3 sedangkan `Europe/Athens` memberi GMT+2. Salah memilih = bucket bergeser satu jam pada beberapa pekan setiap tahun (diuji di 17.24).

- **Batas hari bucket = hari server** (sehingga pada `ny_close_plus7` hari berganti 17:00 New York). Konversi ke UTC dipakai untuk umur validity dan jam pasar buka.
- Report mencatat `ledger.server_time` (mode, offset terdeteksi, aturan DST, `verified_against_terminal`). Verifikasi terhadap laporan terminal dilakukan di **E-15**.
- Jam ambigu/tak ada saat pergantian DST jatuh pada akhir pekan (pasar tutup) sehingga praktis tidak berisi deal; fungsi konversi tetap menandai ambiguitas sebagai `NaT` agar dapat dihitung.

### 7.15 Drawdown mengambang: estimasi dari bar dan rekaman ke depan (OI-25, OI-13)

**Masalah.** P&L tertutup tidak menangkap drawdown **selama posisi terbuka**, padahal risiko utama EA grid/averaging adalah posisi rugi yang ditahan. **MT5 tidak menyimpan riwayat equity.**

| Sumber | Status | Label |
|---|---|---|
| **Estimasi dari bar M15** (mark-to-market) | Tersedia untuk **masa lalu**; default (`floating.mode = estimate_m15`) | `ESTIMATE` |
| **Recorder EA pasif** (7.17, 17.28) | Merekam equity/balance/posisi **ke depan** (`floating.mode = recorder`); pembaca rekaman ⏸ belum dibangun | Data nyata sejak mulai merekam |
| Tidak ada (`floating.mode = off`) | Peringatan eksplisit di `warnings` | — |

**Metode estimasi** (kode teruji di 17.25; konvensi indeks diuji dengan angka tangan dan brute force):

1. Bar `b` memuat waktu `t` bila `waktu_bar[b] ≤ t < waktu_bar[b+1]`. Posisi dibuka di bar `i0`, ditutup di bar `i1`.
2. `floating_close[b]` (posisi terbuka pada **penutupan** bar `b`) dihitung untuk `b ∈ [i0, i1−1]`; P&L terealisasi masuk **tepat sekali** di bar `i1` sehingga tidak ada hitung ganda.
3. `floating_worst[b]` memakai harga terburuk di dalam bar (Low untuk buy, High untuk sell) untuk `b ∈ [i0, i1]` — **konservatif** pada bar buka/tutup (OI-13).
4. `equity_close[b] = realized_cum[b] + floating_close[b]` dan `equity_worst[b] = realized_cum[b−1] + floating_worst[b]`.
5. **Blok harian berpasangan** (`mtm_bucket`): `delta` = perubahan `equity_close` akhir hari; `trough` = titik terendah intrahari relatif terhadap akhir hari sebelumnya (selalu ≤ min(delta, 0)). Bar Sabtu/Minggu digeser ke Senin sehingga `Σ delta = equity akhir`.
6. Bootstrap atas **pasangan** `(delta, trough)` (`simulate_cum_mtm`) menghasilkan kumulatif **berselang-seling** `[0, dip₁, akhir₁, dip₂, akhir₂, …]` sehingga drawdown intrahari ikut terhitung; solver `k*` dipakai apa adanya. Kebijakan edge memakai `points_per_bucket = 2`.

**Yang sengaja diumumkan sebagai batas estimasi:** kurs profit→akun dianggap konstan (`fx_to_account`); `contract_size` harus benar (default dari simbol); komisi/swap hanya masuk saat close; ambiguitas intrabar ditangani konservatif; hanya blok 1D di v1; dan **seluruhnya belum direkonsiliasi dengan equity nyata (E-17)**.

### 7.16 Mode akun: demo vs live (D-34)

| Atribut | Nilai | Arti |
|---|---|---|
| `ledger.data_origin` | `real` / `synthetic` | **Asal data**: dari MT5 atau dibuat sintetis |
| `scope.account_mode` | `demo` / `live` | **Jenis akun**: dari `account_info().trade_mode` (`auto`) atau dipilih pengguna |

Keduanya **terpisah**: ledger akun demo adalah `data_origin = "real"` (benar-benar hasil trading di MT5) dengan `account_mode = "demo"`. Memperlakukan demo sebagai "bukan real" (cara kerja DRAFT 02) menghukum data yang sah.

| Aspek | Perlakuan |
|---|---|
| Realisme eksekusi | Demo tidak memiliki slippage/spread yang realistis → report diberi flag; **gerbang memberi flag `account_mode_demo`, bukan WAIT** |
| Fungsionalitas | Seluruh pipeline harus jalan 100% pada akun demo (requirement pemilik proyek) |
| Deposit awal besar | Dikeluarkan dari P&L (7.13) |
| Interpretasi | `k*` dari akun demo = batas pada eksekusi demo; bukan klaim tentang biaya live |

### 7.17 Data Connector (E2): tiga implementasi dan kontrak ke E1

Prinsip: konektor **hanya membaca**. Lab **tidak pernah menyambung ke EA pihak ketiga** dan tidak mengirim order; ia membaca riwayat deal yang sudah ada di terminal (difilter lewat magic number).

| Implementasi | Isi | Syarat | Status |
|---|---|---|---|
| **`mt5_api`** (default) | `history_deals_get`, `copy_rates_range`, `account_info`, `symbol_info`, tick terakhir untuk offset | Windows + terminal MT5 + paket `MetaTrader5` | **tidak diuji** (E-15) |
| **`file_import`** | CSV/Parquet deal dan bar dengan kolom yang sama (tabel di bawah) | Tidak ada; jalan di OS mana pun | **diuji** (CLI di 17.29) |
| **`recorder_ea`** (opsional) | EA pasif milik pemilik proyek merekam snapshot ke file | Terminal MT5 | kerangka MQL5 **belum dikompilasi** (17.28) |

**Kontrak E2 → E1** (nama kolom mengikuti dokumentasi MT5; kecocokan dengan broker nyata dibuktikan di E-15):

| Objek | Kolom / isi |
|---|---|
| `Deals` | `time, type, entry, magic, position_id, volume, price, commission, swap, profit, fee, symbol, comment` |
| `Bars` | `time, open, high, low, close` (M15 default; waktu server) |
| `AccountInfo` | `mode` (demo/live), `currency`, `leverage`, `balance` |
| `SymbolSpec` | `contract_size, volume_min, volume_step, volume_max, margin_per_lot, digits` |
| `ServerClock` | `server_tick_epoch, utc_epoch` (untuk auto-detect offset) |

**Berkas Recorder EA** (format kontrak; satu baris per snapshot, pemisah `;`, waktu = waktu server):

| Berkas | Kolom |
|---|---|
| `mclab_equity_<login>.csv` | `time_server;balance;equity;margin;free_margin;positions` |
| `mclab_positions_<login>.csv` | `time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap` |

Jaminan pasif Recorder: tidak meng-`include` pustaka trading, tidak memanggil fungsi order, hanya `AccountInfo*`, `Position*`, dan tulis file.

---

## 8. Arsitektur: Tiga Ekosistem dan Pipeline

### 8.0 Tiga ekosistem (D-35, D-36, D-37)

Lab dipecah menjadi tiga ekosistem dengan **kontrak berkas** di antaranya, sehingga masing-masing dapat dibangun, diuji, dan diganti terpisah.

```
 ┌──────────────────────────┐      deals / bars / account / symbol       ┌───────────────────────────────┐
 │ E2  DATA CONNECTOR       │ ─────────────────────────────────────────► │ E1  LAB CORE (engine headless)│
 │  • mt5_api   (default)   │      (DataFrame atau berkas CSV/Parquet)   │  ledger → sizing → generator  │
 │  • file_import           │                                            │  → exposure → validasi        │
 │  • recorder_ea (opsional)│                                            │  CLI: mclab config.json       │
 │  HANYA MEMBACA riwayat.  │                                            │  in : config.json             │
 │  Tidak ada koneksi ke EA │                                            │  out: report.json + raw/      │
 │  pihak ketiga.           │                                            └──────────────▲────────────────┘
 └──────────────────────────┘                                                           │ config.json / report.json,
                                                                                         │ telemetry (SSE), journal
                                                                            ┌────────────┴────────────────┐
                                                                            │ E3  WEBUI panel kontrol     │
                                                                            │  vanilla, 127.0.0.1:8008    │
                                                                            │  form dari skema tunggal    │
                                                                            │  TANPA chart / library      │
                                                                            └─────────────────────────────┘
```

```mermaid
flowchart LR
    subgraph E2["E2 Data Connector - hanya membaca"]
        C1["mt5_api"]
        C2["file_import"]
        C3["recorder_ea opsional"]
    end
    subgraph E1["E1 Lab Core - engine headless dan CLI"]
        L["Ledger dan sizing"] --> G["Generator dan exposure"] --> V["Validasi dan report"]
    end
    subgraph E3["E3 WebUI - panel kontrol vanilla"]
        F["Form dari skema tunggal"]
        T["Telemetry log dan journal"]
    end
    C1 --> L
    C2 --> L
    C3 --> L
    F -- "config.json" --> E1
    E1 -- "report.json dan telemetry" --> T
    TP["EA pihak ketiga"] -. "tidak pernah terhubung" .- E2
```

| Ekosistem | Peran | Kontrak masuk | Kontrak keluar | Bahasa / bergantung pada |
|---|---|---|---|---|
| **E1 Lab Core** | Seluruh pipeline (S0..S8), CLI, penulis report | `config.json` (`mc-params/0.3.0`), data dari E2 | `report.json` (`mc-report/0.3.0`), `raw/`, telemetry | Python (NumPy, SciPy, pandas, `arch`) |
| **E2 Data Connector** | Mengambil deal/bar/akun/simbol | Konfigurasi sumber | `Deals`, `Bars`, `AccountInfo`, `SymbolSpec`, `ServerClock` (7.17) | Python (`MetaTrader5`), berkas; MQL5 untuk Recorder |
| **E3 WebUI** | Mengatur parameter, menjalankan job, melihat telemetry dan ringkasan teks | Skema parameter (`GET /api/schema`) | `config.json` valid; status job | Python stdlib + HTML/JS vanilla |

**Aturan antar-ekosistem:**

1. E1 tidak tahu tentang UI; E3 tidak berisi logika simulasi. Semua validasi pagar dilakukan **di server (E1)**; form hanya mencerminkannya.
2. E2 tidak pernah mengirim order dan tidak pernah memodifikasi EA apa pun. Recorder EA adalah satu-satunya EA di dalam lingkup lab dan bersifat pasif.
3. Semua parameter berasal dari **satu skema** (Bagian 16); menambah parameter = menambah satu entri skema, bukan mengubah tiga tempat.
4. Notebook adalah alat eksplorasi, **bukan** GUI (D-37, D-41).

### 8.1 Diagram ASCII pipeline

```
 E2 CONNECTOR / GUI CONFIG                   ATURAN & STATE
 ├─ deal history (hedging account)           ├─ modal referensi, lot evaluasi / faktor eksposur k
 ├─ bar M15 (tick untuk validasi)            ├─ horizon (hari), ambang X% dan α
 ├─ account_mode, SymbolSpec, ServerClock    ├─ kebijakan edge, mode lot (FIX / DYNAMIC)
 └─ simbol tunggal, strategy_id              └─ ambang ruin
          │
          ▼
 ┌────────────────────────────┐
 │ S0 INGEST + VALIDATE       │  cek kualitas, waktu server → UTC, hash, manifest
 └─────────────┬──────────────┘
               ▼
 ┌────────────────────────────┐
 │ S0b LEDGER ASSEMBLY (Mode L)│ deal→posisi→(balance dikeluarkan)→blok waktu,
 │    + SUFFICIENCY GATE      │ overlap; REJECT / LOW_CONFIDENCE / NORMAL
 └─────────────┬──────────────┘
               ▼
 ┌────────────────────────────┐
 │ S0c SIZING CHECK           │ sizing_diagnostics per magic; deklarasi vs data;
 │                            │ tentukan risk_scope dan tail_reliability
 └─────────────┬──────────────┘
               ▼
 ┌────────────────────────────┐
 │ S1 CALIBRATE               │ block length otomatis (+sensitivitas); estimasi floating
 │ S1b EDGE STATS             │ MTM (opsional); edge_stats: mu, se, lambda, posterior
 │                            │ Mode P: GARCH(1,1)-t, tail GPD, biaya
 └─────────────┬──────────────┘
               ▼
 ╔════════════════════════════════════════════╗
 ║ NESTED LOOP (B outer draw × M inner path)  ║  ← dibagi ke worker (multiprocessing)
 ║  S2 OUTER: replikasi data / draw parameter ║
 ║            + draw drift dari posterior edge║
 ║  S3 INNER: generate path (block bootstrap  ║
 ║            atau FHS)                       ║
 ║  S4 APPLY: kebijakan edge + lot/k + biaya  ║
 ╚══════════════════╤═════════════════════════╝
                    ▼
 ┌────────────────────────────┐
 │ S5 METRICS per path        │ drawdown, final equity, streak, ruin flag
 │ S5b EXPOSURE ANALYSIS      │ P(DD>X%) vs k ; solve k* untuk tiap α DAN tiap
 │                            │ kebijakan edge; edge_dependence; lot*
 └─────────────┬──────────────┘
               ▼
 ┌────────────────────────────┐
 │ S6 AGGREGATE + CI          │ persentil, probabilitas, batch means
 └─────────────┬──────────────┘
               ▼
 ┌────────────────────────────┐
 │ S7 VALIDATE                │ integritas ledger, deteksi sizing, urutan k*,
 │                            │ null tests, coverage, konvergensi, sensitivitas
 └─────────────┬──────────────┘
               ▼
 ┌────────────────────────────┐
 │ S8 REPORT                  │ report.json (multi-baris) + raw/*.npy + journal
 └─────────────┬──────────────┘
               ▼
        (di luar lab) script konsumen → gerbang izin risiko (Bagian 15)
```

### 8.2 Diagram Mermaid

```mermaid
flowchart TD
    A["S0 Ingest, waktu server ke UTC, validate"] --> A2["S0b Ledger assembly dan Sufficiency gate"]
    A2 -- REJECT --> X["Berhenti: opsi Mode P atau sintetis berlabel"]
    A2 --> S["S0c Sizing check per magic"]
    S --> B["S1 Calibrate: block length, estimasi floating, edge stats"]
    B --> N
    subgraph N["Nested loop: B outer draw x M path, dibagi ke worker"]
        C["S2 Outer: replikasi data dan draw posterior edge"] --> D["S3 Inner: generate paths"]
        D --> E["S4 Kebijakan edge, lot atau k, biaya"]
    end
    N --> F["S5 Metrics per path"]
    F --> F2["S5b Exposure analysis: k bintang per kebijakan dan edge_dependence"]
    F2 --> G["S6 Aggregate dan CI"]
    G --> H["S7 Validate"]
    H --> I["S8 Report JSON, raw, journal"]
    H -- gagal --> B
    I --> K["Script konsumen: gerbang izin risiko"]
```

### 8.3 Spesifikasi tahap

| Tahap | Input | Output | Artefak |
|---|---|---|---|
| S0 | Data mentah dari E2, `ServerClock` | Dataset tervalidasi (waktu UTC dicatat) + manifest | `manifest.json` |
| S0b | Deal MT5 | `PositionLedger`, `TimeBucketSeries`, diagnostik overlap, `balance_operations`, tier kecukupan | `ledger.json` |
| S0c | `PositionLedger` | `sizing.per_strategy`, `risk_scope`, `tail_reliability`, peringatan mismatch | (dalam `ledger.json`) |
| S1 | Dataset tervalidasi | Block length (+ sensitivitas), (opsional) deret MTM `(delta, trough)`, parameter Mode P | `calibration.json` |
| S1b | Aliran P&L blok | `edge_stats`: `mu_hat`, `se`, `lambda`, `mu_shrunk`, `post_sd` | (dalam `calibration.json`) |
| S2 | Data/parameter + ketidakpastiannya | Replikasi data (Mode L) atau θ⁽ᵇ⁾ (Mode P), draw drift edge, b = 1..B | (in-memory) |
| S3 | Replikasi/θ⁽ᵇ⁾, seed anak | M path per draw | (in-memory / chunk) |
| S4 | Path + kebijakan edge + lot/k + biaya | Kurva ekuitas N × (T+1) (atau 2T+1 bila MTM) | `raw/equity_*.npy` |
| S5 | Kurva ekuitas | Vektor metrik per path | (in-memory) |
| S5b | Kumulatif P&L (common random numbers) | P(DD>X%) per k; `k*` per α **per kebijakan**; `lot*`; `edge_dependence` | (in-memory) |
| S6 | Vektor metrik | Persentil, probabilitas, CI | (in-memory) |
| S7 | Hasil + data holdout | Status validasi (V1–V12) | `validation.json` |
| S8 | Semua di atas | Report final + entri journal | `report.json`, `journal.jsonl` |

**Catatan nested loop.** N total = B × M. Path dalam satu draw berkorelasi; CI dihitung dengan **batch means di level outer draw**. Pada Mode L, "parameter" adalah distribusi empiris data itu sendiri, jadi outer draw = replikasi bootstrap dari dataset.

**Catatan implementasi pipeline teruji (17.29).** Versi ringkas pipeline Mode L (S0b → S8) sudah ditulis dan dijalankan end-to-end pada ledger tiruan lewat CLI `file_import`: ledger → sizing → blok waktu (± MTM) → statistik edge → `k*` untuk empat kebijakan → report v0.3 → gerbang. Versi itu memakai satu proses dan satu lapis simulasi; nested loop paralel (17.17) dan validasi V3/V1 belum tersambung ke sana.

---

## 9. Katalog Metodologi (Tier 0–3)

### 9.1 Tier dan isi

| Tier | Metode | Menangkap | Asumsi / kelemahan | Kapan dipakai |
|---|---|---|---|---|
| **0 — Baseline / null** | GBM | Struktur dasar, volatility drag | Vol konstan, return normal, tanpa edge | **Null hypothesis** (P4) |
| | Shuffle | Risiko jalur dari urutan | Total identik; asumsi independensi | Pertanyaan "urutan sial" |
| | IID bootstrap per trade | Ketidakpastian expectancy | Independensi; **meremehkan** tumpang tindih | Mode pembanding |
| **1 — Pertahankan struktur** | **Stationary bootstrap pada blok waktu** (Politis–Romano) | Dependensi lokal + tumpang tindih/hedge | Pemilihan panjang blok | **Default Mode L** `[DECIDED]` |
| | Moving/circular block | Dependensi lokal | Efek tepi blok | Pembanding |
| | **Kebijakan edge satu arah** (shrinkage, 10.4) | Optimisme edge in-sample | Prior skeptis `s0` adalah penilaian, bukan fakta | **Default Mode L** (headline `shrink`) `[DECIDED]` |
| **2 — Smart Hybrid** | FHS: GARCH + bootstrap residual | Volatility clustering + fat tail dari data | Spesifikasi GARCH; stasioneritas | **Inti Mode P** |
| | EVT (POT, GPD) | Ekor lebih stabil | Threshold; shape noisy | Penghalus ekor FHS |
| | Parameter uncertainty (outer loop) | Ketidakpastian parameter / data | Biaya komputasi ↑ | **Wajib di Tier 2** |
| | Model biaya stokastik | Spread/slippage/latency | Kualitas riwayat biaya | Penting untuk scalping |
| **3 — Ekstensi** | Regime-switching (HMM) | Rezim tenang vs kacau | Definisi/jumlah rezim | Bila validasi menunjukkan kebutuhan |
| | Jump-diffusion / Heston | Lompatan; vol stokastik | Parameter banyak | Pembanding / stres |

### 9.2 Panjang blok bootstrap (OI-07)

- **Otomatis** dengan estimator Politis–White (varian stationary), dihitung dari aliran P&L blok waktu (Bagian 17.15).
- **Uji sensitivitas wajib:** jalankan ulang pada ×0,5, ×1, ×2; hasil dan selisihnya masuk `assumptions` dan `model_risk`.
- Peringatan GUI: panjang blok = 1 berarti dependensi dibuang (setara iid).
- Pagar: batas bawah 1; batas atas pada fraksi tertentu dari panjang seri (rentang di skema 16.4; finalisasi OI-27 🟦).

### 9.3 Model volatilitas (OI-06) — untuk Mode P

**Masalah yang dipecahkan:** volatilitas pasar tidak konstan; hari tenang cenderung diikuti hari tenang, hari kacau diikuti hari kacau (*volatility clustering*). Keluarga GARCH memodelkan volatilitas hari ini sebagai fungsi kejutan kemarin dan volatilitas kemarin.

| Model | Ide | Kelebihan | Kelemahan | Peran |
|---|---|---|---|---|
| **GARCH(1,1)** | Kejutan besar → vol naik lalu meluruh; simetris | Sederhana (3 parameter), stabil, standar industri | Tidak menangkap asimetri | **Default baseline** |
| **GJR-GARCH** | GARCH + suku tambahan: kejutan negatif mengerek vol lebih kuat (*leverage effect*) | Menangkap asimetri | Parameter lebih banyak | Kontestan (dropdown) |
| **EGARCH** | Memodelkan log-variance; asimetri bawaan; tak perlu batasan positivitas | Fleksibel | Lebih sulit dibaca; simulasi multi-langkah lebih ribet | Kontestan (dropdown) |

Efek asimetri terkenal di saham; di emas/forex biasanya lebih lemah dan kadang terbalik (emas sering naik saat krisis). Itu **hipotesis yang diuji lewat validasi**, bukan diasumsikan.

**Dua peran distribusi (sering tertukar):**

| Peran | Pilihan | Catatan |
|---|---|---|
| Saat **fitting** parameter | normal · **Student-t (default)** · skewed-t | Normal meremehkan ekor; t menambah ν; skewed-t menambah kemiringan |
| Saat **simulasi** (FHS) | Residual terstandarisasi **empiris** (opsional + EVT) | Asumsi t hanya membantu estimasi parameter; bentuk kejutan simulasi dari data |

**Aturan "bayar tiket":** kontestan (GJR, EGARCH, skewed-t) hanya dipertahankan bila **coverage out-of-sample** membaik; AIC/BIC in-sample saja tidak cukup (bisa menipu). Kode kontes: Bagian 17.18.

### 9.4 Teknik efisiensi sampling (tidak menambah akurasi model)

| Teknik | Ide | Catatan |
|---|---|---|
| Common random numbers | Pakai kumpulan path yang sama untuk semua faktor eksposur k | Kurva `P(DD>x)` vs k monoton dan perbandingan adil (dipakai di 17.16) |
| Antithetic variates | Pasangan (Z, −Z) | Murah |
| Control variates | Kuantitas berekspektasi diketahui | Perlu kontrol berkorelasi |
| Quasi-Monte Carlo (Sobol) | Low-discrepancy | Hati-hati pada dimensi path tinggi |
| Importance sampling / splitting | Fokus ke skenario langka | Estimasi ekor stabil tanpa miliaran path |

### 9.5 Ensemble antar-model (ukuran *model risk*)

Jalankan beberapa model/konfigurasi sekaligus (blok waktu vs per-trade iid; panjang blok ×0,5/×1/×2; kebijakan edge `retain`/`shrink_point`/`zero` di Mode L; di Mode P: GARCH/GJR/EGARCH) dan laporkan **selisihnya** sebagai `model_risk`. Selisih besar = sinyal jujur bahwa ketidakpastian model besar.

---

## 10. Reference Design: "Smart Hybrid" H-1

Komponen modular yang bisa dinyalakan/dimatikan agar bisa di-ablation (P6).

### 10.1 Komponen

| Kode | Komponen | Fungsi | Mode |
|---|---|---|---|
| **H0** | Perakitan ledger + blok waktu + sufficiency gate | Fondasi data yang jujur | L |
| **H1** | Stationary block bootstrap | Pertahankan dependensi lokal | L, P (sumber residual) |
| **H2** | Filtered Historical Simulation | Dinamika volatilitas dari data | P |
| **H3** | Penghalus ekor EVT | Ekor stabil | P (opsional L) |
| **H4** | Parameter uncertainty (outer loop) | Serang *input error* langsung | L, P |
| **H5** | Model biaya eksekusi stokastik | Realisme eksekusi | P |
| **H6** | Ensemble & model-risk spread | Ukuran ketidaktahuan | L, P |
| **H7** | Efisiensi sampling + rare-event | Estimasi ekor lebih stabil per komputasi | L, P |
| **H8** | Exposure analysis (`k*`) | Jawaban pertanyaan bisnis #1 | L, P |
| **H9** | Kebijakan edge satu arah + ketidakpastian edge (10.4) | Hilangkan optimisme edge in-sample | L |
| **H10** | Estimasi floating MTM + pasangan harian (10.6) | Tangkap drawdown selama posisi terbuka | L |

### 10.2 Matematika inti

**GARCH(1,1), r_t = μ + ε_t, ε_t = σ_t z_t:**

$$\sigma_t^2 = \omega + \alpha\,\varepsilon_{t-1}^2 + \beta\,\sigma_{t-1}^2$$

**GJR-GARCH** menambah suku $\gamma\,\varepsilon_{t-1}^2\,\mathbb{1}[\varepsilon_{t-1}<0]$.

**FHS:** (1) fit GARCH; (2) residual terstandarisasi $\hat z_t = \hat\varepsilon_t/\hat\sigma_t$; (3) simulasi maju dengan menarik $z^*$ dari kumpulan $\hat z$ dan memperbarui $\sigma^{*2}$ lewat rekursi GARCH.

**Stationary bootstrap:** blok berurutan dengan panjang geometrik rata-rata L; pada tiap langkah, peluang $p = 1/L$ mulai blok baru di indeks acak, selain itu lanjut ke observasi berikutnya (data melingkar).

**EVT (POT):** eksedan di atas threshold $u$ dimodelkan dengan GPD:

$$G(y;\xi,\beta) = 1 - \Big(1 + \xi\,y/\beta\Big)^{-1/\xi}$$

**Exposure analysis (Mode L).** Misalkan $C$ modal awal, $S_t$ kumulatif P&L historis **per lot** (atau ukuran 1× pada as-traded), dan $k$ faktor eksposur (**= ukuran lot** pada data per lot; kelipatan lot median historis pada as-traded; 7.12.5). Kebijakan edge (10.4) menggeser $S_t$ sebelum drawdown dihitung, dan $k^*$ dilaporkan untuk tiap kebijakan. Ekuitas $E_t(k) = C + k\,S_t$ dan

$$\text{DD}_{\max}(k) = \max_t\Big(1 - \frac{E_t(k)}{\max_{s\le t}E_s(k)}\Big),\qquad k^*(\alpha) = \max\{k:\ \widehat{P}(\text{DD}_{\max}(k) > x\%)^{\text{upper-CI95}} \le \alpha\}$$

Dengan path yang sama dipakai ulang untuk semua $k$ (common random numbers) dan $C>0$, $\text{DD}_{\max}(k)$ nondecreasing di $k$ untuk tiap path, sehingga `k*` dapat dicari dengan bisection (17.16). Kemonotonan ini diturunkan secara singkat dan **diverifikasi empiris** di uji kode (bukan bukti formal penuh). Memakai **batas atas CI** membuat `k*` konservatif.

**Parameter uncertainty (dua tingkat):**

```
untuk b = 1..B:
    data⁽ᵇ⁾ ← replikasi bootstrap dari data (Mode L)   |  θ⁽ᵇ⁾ ← refit pada sampel bootstrap (Mode P)
    untuk m = 1..M:
        path_{b,m} ← simulasi dari data⁽ᵇ⁾ / θ⁽ᵇ⁾
agregasi seluruh B×M path; CI dihitung lewat batch means di level b
```

### 10.3 Aturan "bayar tiket" (ablation)

| Konfigurasi | H0 | H1 | H2 | H3 | H4 | H5 | Dipertahankan jika… |
|---|---|---|---|---|---|---|---|
| C0 baseline (per-trade iid) | – | – | – | – | – | – | (referensi) |
| C1 | ✓ | ✓ | – | – | – | – | coverage membaik vs C0 |
| C2 | ✓ | ✓ | ✓ | – | – | – | coverage/ekor membaik vs C1 (Mode P) |
| C3 | ✓ | ✓ | ✓ | ✓ | – | – | VaR/ES lebih terkalibrasi vs C2 |
| C4 | ✓ | ✓ | ✓ | ✓ | ✓ | – | under-dispersion berkurang |
| C5 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | biaya terwakili; coverage tetap baik |

Ambang "membaik" ditetapkan di OI-18 (dibekukan sebelum Fase 4). H9 dan H10 (10.7) mengikuti aturan yang sama: H10 diuji di E-17, H9 di E-20.

### 10.4 Kebijakan edge Mode L: tiga lapis (OI-26, D-29, D-30)

**Masalah.** Bootstrap atas P&L historis **mempertahankan rata-rata in-sample**. Di Mode P drift = 0 dipakai sebagai **baseline / null hypothesis** (drift ≠ 0 adalah klaim yang harus dibuktikan di luar sampel; Addendum A01); di Mode L bootstrap justru membawa rata-rata profit historis apa adanya. Untuk EA yang kebetulan untung di sampel, `k*` menjadi terlalu optimistis. Rata-rata positif di sampel pendek adalah bukti edge yang **lemah**, apalagi untuk strategi yang wajar tampak untung sampai ekor langkanya muncul. Ini inkonsistensi prinsip yang diselesaikan di sini.

**Lapis 1 — fleksibel: `edge.policy` (level Expert).**

| Kebijakan | Nilai pusat yang dipakai `μ_used` | Ketidakpastian edge disimulasikan? | Arti |
|---|---|---|---|
| `retain` | `μ̂` (apa adanya) | tidak | Edge historis bertahan penuh (optimistis) |
| **`shrink`** (default, **headline**) | `min(λ·μ̂, μ̂)` | **ya**: drift per-path ~ N(`μ_used`, `post_sd²`) | Edge ditarik ke nol sesuai kuatnya bukti, plus kemungkinan edge sebenarnya nol/negatif |
| `shrink_point` | `min(λ·μ̂, μ̂)` | tidak | Varian titik: diagnostik Expert dan dasar uji urutan |
| `zero` | `min(μ̂, 0)` | tidak | **Tanpa mengandalkan edge positif**; edge negatif tidak dinaikkan |
| `custom` | nilai pengguna (`edge.custom_mu`, P&L per lot per blok) | tidak | Stres terarah; dapat optimistis, peringatan di skema |

**Lapis 2 — stabil: shrinkage satu arah.** Rata-rata yang dipakai ditarik ke nol sesuai kuatnya bukti:

$$\lambda=\frac{\tau^2}{\tau^2+\mathrm{se}^2},\qquad \tau = s_0\,\frac{\hat\sigma}{\sqrt{252}},\qquad \mu_{\text{used}}=\min(\lambda\,\hat\mu,\ \hat\mu),\qquad \mathrm{post\_sd}=\sqrt{\lambda}\,\mathrm{se}$$

- `se` = simpangan baku rata-rata di **replikasi bootstrap** (blok), sehingga korelasi antar-hari ikut terbawa tanpa mesin tambahan.
- `s0` = prior skeptis tentang besarnya edge (skala Sharpe tahunan; usul awal **0,5** 🟦). Ia penilaian, bukan fakta; karena itu parameter yang terlihat dan disensitivitaskan (E-20).
- Bentuk `min(...)` membuat koreksi **hanya menurunkan**: bila rata-rata sampel negatif, ia tidak dinaikkan ke nol. Batas risiko tidak boleh lebih optimistis daripada data.
- Ilustrasi aritmetika (bukan hasil data): bila `se = σ/√n`, maka `λ = s0²n / (s0²n + 252)`. Dengan `s0 = 0,5`: ±250 hari data → λ ≈ 0,2; 4 tahun (±1000 hari) → λ ≈ 0,5. Satu tahun data hanya "dipercaya" sekitar seperlimanya — jujur untuk bukti sependek itu.
- `post_sd = √λ·se` adalah simpangan baku posterior normal-normal (prior N(0, τ²), likelihood N(`μ̂`, se²)).

**Lapis 3 — advanced: ketidakpastian edge ikut disimulasikan.** Pada varian `shrink`, tiap path memperoleh drift dari posterior, sehingga `k*` sudah memperhitungkan kemungkinan edge sebenarnya nol atau negatif. Ini perluasan alami komponen *parameter uncertainty* (H4).

**Implementasi.** Drift dipindahkan secara aditif pada kumulatif P&L: `cum + δ·t`, dengan `δ = μ_target − μ̂` per blok (kode 17.21). Karena itu:

- **Monoton pathwise terhadap drift:** menurunkan drift menaikkan drawdown (persen) **pada setiap path** (untuk pasangan puncak-lembah `(s,t)` dengan `s<t`, pembilang naik dan penyebut turun). Diuji pada tiga pasangan drift dan 40.000 path.
- Akibatnya, untuk **varian titik** berlaku `k*_zero ≤ k*_shrink_point ≤ k*_retain`, sebab `δ_zero = −μ̂ ≤ δ_shrink_point = −(1−λ)μ̂ ≤ 0 = δ_retain`. Bila `μ̂ ≤ 0`, semua varian titik **identik**. Diuji pada 14 dataset sintetis dan pada kasus mean negatif.

**Peringatan jujur: `shrink` dengan draw posterior TIDAK dijamin terurut terhadap `zero`.** Draw drift menambah varians drift; pada `μ̂` kecil atau negatif, varian itu menambah risiko ekor walau rata-rata posterior tidak naik (efek Jensen). Pada uji 14 dataset sintetis (n ∈ {120, 250, 500, 1000}, `μ` ∈ {−0,3…1,5}, AR(1) 0,2; 20.000 path):

| Pengamatan | Hasil |
|---|---|
| Urutan varian titik `zero ≤ shrink_point ≤ retain` | **Berlaku di 14/14** |
| `shrink` (draw) `< zero` | Terjadi di **6/14** dataset (selisih beberapa persen; kebanyakan saat `μ̂` ≈ 0 atau negatif) |
| `shrink` (draw) `> retain` | **0/14** |

Karena itu report memuat `edge_dependence.headline_below_k_zero` sebagai fakta yang dilaporkan, bukan bug, dan uji invarian V9 (13.1) hanya menuntut urutan **varian titik**.

**Output: `k*` untuk tiap kebijakan + flag `edge_dependence`.**

| `edge_dependence` (dihitung dari `k*` titik pada α terpilih) | Kondisi eksposur live `k` | Arti |
|---|---|---|
| `NONE` | `k ≤ k*_zero` | Aman **bahkan tanpa mengandalkan edge** |
| `PARTIAL` | `k*_zero < k ≤ k*_shrink_point` | Keamanan bergantung pada **sebagian** edge yang bertahan |
| `RETAIN_ONLY` | `k*_shrink_point < k ≤ k*_retain` | Aman hanya bila **edge historis bertahan penuh** |
| `EXCEEDS_ALL` | `k > k*_retain` | Melampaui batas pada semua kebijakan |

Gerbang (Bagian 15) memakai `k*` **headline** untuk keputusan dan `edge_dependence` untuk flag `edge_dependent_exposure`.

**Pengaman: headline otomatis pindah ke `zero`** bila `sizing_diagnostics` mendeteksi lot state-dependent pada magic mana pun (7.12.4). Pengguna dapat menimpa kebijakan headline dengan peringatan; `headline_policy_reason` mencatat alasannya.

**Keterbatasan.** Shrinkage **tidak dapat memperbaiki ekor yang tidak pernah terlihat di sampel**; itu tugas sizing (10.5) dan estimasi floating (10.6).

### 10.5 Sizing dan ekor: mengapa bootstrap mentah tidak cukup (OI-11)

Bila lot dinaikkan setelah rugi, P&L satu hari bergantung pada hasil sebelumnya, sehingga mengacak P&L historis (yang sudah terbungkus lot saat itu) memotong mekanisme yang menciptakan risiko. Dua kegagalan yang berbeda:

| Pendekatan | Apa yang dijawab | Kegagalannya |
|---|---|---|
| Bootstrap **as-traded** mentah | Bagaimana EA berperilaku **di riwayat itu** | Ekor diremehkan: eskalasi lot terdalam yang belum pernah terjadi tidak dapat dimunculkan |
| **Counterfactual** lot tetap (P&L per lot) | Risiko **sinyal** | Bukan risiko EA asli; bisa jauh lebih kecil |
| Replay aturan lot di path sintetis | Risiko EA asli | ⏸ belum dibangun (butuh aturan lot yang dapat direkonstruksi) |

**Ilustrasi Known-Truth (sintetis, satu konfigurasi; kode di 17.30).** EA mainan: lot = 0,1 × 2^(hari rugi beruntun, maks. 5 langkah); P&L per lot per hari ~ N(30; 300²); horizon 120 hari; modal 10.000; X = 20%. "Kebenaran" = aturan lot dijalankan ulang pada 20.000 path segar. Lalu 150 "riwayat" 250 hari dibuat dari EA yang sama dan dianalisis dengan bootstrap:

| Penaksir | `P(DD > 20%)` |
|---|---|
| Kebenaran (aturan lot di-replay) | **0,220** |
| Bootstrap as-traded mentah (rata-rata 150 riwayat) | 0,179 |
| Counterfactual lot tetap 0,1 | ≈ 0,000 |
| Fraksi riwayat yang memberi estimasi **< separuh** kebenaran | **0,55** |

Pelajaran: (1) rata-rata taksiran as-traded hanya meremehkan sebagian, tetapi (2) **taksiran per-riwayat sangat tidak stabil** — lebih dari separuh riwayat memberi angka jauh terlalu kecil karena kebetulan tidak memuat episode eskalasi; (3) counterfactual menjawab pertanyaan yang sama sekali berbeda. Ini satu konfigurasi sintetis, **bukan** klaim umum; pengujian pada ledger nyata dijadwalkan di E-19.

### 10.6 Estimasi floating dan jalur berselang-seling (OI-25)

Aliran per blok harian diganti pasangan `(delta_t, trough_t)` (7.15). Kumulatif berselang-seling:

$$\tilde S = \big(0,\ \underbrace{S_0+\tau_1}_{\text{dip hari 1}},\ \underbrace{S_1}_{\text{akhir hari 1}},\ S_1+\tau_2,\ S_2,\ \dots\big),\qquad S_t=\sum_{j\le t}\delta_j,\ \ \tau_j\le\min(\delta_j,0)$$

Karena dip tidak pernah di atas titik akhir hari dan tidak di atas awal hari, drawdown pada jalur ini **tidak pernah lebih kecil** daripada pada jalur tanpa dip (diuji pada 5.000 path), dan `k*` dengan MTM tidak lebih longgar daripada tanpa MTM (diuji). Kebijakan edge dipindahkan dengan waktu `t/2` untuk titik berselang-seling (`points_per_bucket = 2`). Seluruh pengaruh ini adalah **estimasi** dari bar, bukan equity nyata (E-17).

### 10.7 Komponen tambahan H9 dan H10

| Kode | Komponen | Fungsi | Mode |
|---|---|---|---|
| **H9** | Kebijakan edge satu arah + ketidakpastian edge (10.4) | Hilangkan optimisme edge in-sample | L |
| **H10** | Estimasi floating MTM + pasangan harian (10.6) | Tangkap drawdown selama posisi terbuka | L |

Keduanya mengikuti aturan "bayar tiket" (10.3): dipertahankan hanya bila memperbaiki kalibrasi pada walk-forward (E-17, E-20).

---

## 11. Katalog Metrik

Semua metrik dihitung **per path**, lalu diringkas menjadi distribusi.

| Metrik | Definisi | Catatan |
|---|---|---|
| Final equity / return | Ekuitas akhir horizon | Bandingkan mean vs median (volatility drag) |
| Max drawdown (%) | $\max_t(1 - E_t/\max_{s\le t}E_s)$ | Puncak termasuk modal awal |
| Max drawdown (abs) | $\max_t(\max_{s\le t}E_s - E_t)$ | Mode aditif |
| Time under water | Lama ekuitas di bawah puncaknya | Durasi pemulihan |
| Longest losing streak | Deret rugi beruntun terpanjang (blok/hari) | Risiko psikologis/operasional |
| **P(DD > X%) vs k** | Proporsi path dengan max DD > X pada faktor eksposur k | **Metrik utama (OI-01)** |
| **`k*(α)`** | Faktor eksposur terbesar dengan batas atas CI P(DD > X%) ≤ α (= batas lot pada data per lot) | **Jawaban bisnis #1: batas ukuran eksposur** |
| P(ruin) | P(DD > ambang ruin) | Kasus khusus X = ambang ruin |
| VaR / ES (CVaR) | Persentil rugi / rata-rata di luar persentil | ES lebih informatif untuk ekor |
| Expectancy | Rata-rata P&L per blok / trade | Ketidakpastian via bootstrap |
| P(TP duluan) / P(SL duluan) / P(timeout) | First-hit tiga arah | Hanya Mode P |
| Overlap/hedge diagnostics | Rata-rata posisi bersamaan, % waktu multi-posisi, fraksi hedge | Konteks interpretasi (Mode L) |
| **`k*` per kebijakan edge** | `k*` untuk `retain` / `shrink` / `shrink_point` / `zero` pada α yang sama; headline = `shrink` (atau `zero` bila sizing state-dependent) | Optimisme edge terukur (10.4) |
| **`lot*`** | `floor_to_step(k* · reference_lot, 0,01)` | Jawaban bisnis dalam satuan lot (7.12.5) |
| **`edge_dependence`** | NONE / PARTIAL / RETAIN_ONLY / EXCEEDS_ALL untuk eksposur live | Seberapa bergantung keamanan pada edge historis |
| **Diagnostik sizing** | `distinct_lots`, `lot_cv`, Spearman lot vs hasil sebelumnya, rasio lot setelah rugi/untung, `state_dependent`, `tail_reliability` | Kelayakan `k*` (7.12) |
| **Drawdown mengambang (estimasi)** | `estimated_max_floating_drawdown_pct_historical`, berlabel `ESTIMATE` | Risiko selama posisi terbuka (7.15) |

---

## 12. Ketidakpastian dari Estimasi Itu Sendiri

### 12.1 Sampling error untuk probabilitas

Untuk probabilitas p dari N path independen:

$$\text{SE}(\hat p) = \sqrt{\frac{p(1-p)}{N}},\qquad N_{\text{perlu}} \approx \frac{1-p}{p\,r^2}\ \ (\text{error relatif } r)$$

| p sebenarnya | N = 10.000 | N = 100.000 | N = 1.000.000 |
|---|---|---|---|
| 0,01 | SE ≈ 0,0010 (relatif ≈ 10%) | ≈ 0,00031 (≈ 3,1%) | ≈ 0,0001 (≈ 1%) |
| 0,001 | SE ≈ 0,00032 (relatif ≈ 32%) | ≈ 0,0001 (≈ 10%) | ≈ 0,00003 (≈ 3,2%) |

Contoh: p = 0,01 dengan error relatif 5% butuh N ≈ 40.000 path independen.

### 12.2 Ekor itu mahal

Pada N = 10.000, persentil 99 ditopang ±100 sampel. Laporkan: `tail_samples`, CI persentil (order statistics), CI probabilitas (Wilson), dan kontribusi parameter uncertainty vs sampling error.

### 12.3 CI ≠ model error

CI di 12.1 hanya **sampling error**; tidak mencakup model/input error (Bagian 4.3). Report menyatakan ini eksplisit di `estimate_uncertainty.note` dan `warnings`.

### 12.4 Nested loop: CI di level outer draw

Path dalam satu outer draw berkorelasi. Estimasi `p` per draw dikumpulkan, lalu CI dihitung dengan **batch means** (rata-rata ± 1,96·SE di atas B draw) — lihat 17.17. CI Wilson di 12.1 hanya valid bila path independen.

### 12.5 Ketidakpastian pada `k*`

`k*` dihitung dari **batas atas CI** P(DD > X%) sehingga sudah konservatif terhadap **sampling error**. Ia tetap **tidak** mencakup: kesalahan struktur model; edge in-sample yang overstated (**dikurangi sebagian** oleh kebijakan edge, 10.4: shrinkage tidak dapat memperbaiki ekor yang tidak pernah muncul di sampel); sizing yang bergantung pada hasil sebelumnya (**tidak tertangkap** bootstrap mentah; 7.12, 10.5); nonlinearitas eksposur (OI-22); dan error estimasi drawdown mengambang (7.15, E-17). Semuanya dicantumkan di `warnings` dan di `sizing.tail_reliability`.

### 12.6 Ketidakpastian edge dan ketidakstabilan taksiran per riwayat

Dua sumber ketidakpastian yang **tidak** ditangkap CI sampling:

1. **Edge sebenarnya.** Rata-rata P&L yang positif pada sampel pendek adalah bukti lemah. Varian `shrink` menyimulasikannya (drift per path diambil dari posterior), dan `k*` untuk tiap kebijakan memperlihatkan lebarnya: selisih `k*_retain − k*_zero` adalah ukuran ketergantungan pada edge (`edge_dependence`, 10.4). Draw posterior menambah varians drift, sehingga `shrink` tidak dijamin terurut terhadap `zero`; itu dilaporkan, bukan disembunyikan.
2. **Ketidakstabilan per riwayat pada sizing state-dependent.** Ilustrasi 10.5: pada satu konfigurasi martingale sintetis, **55% riwayat** memberi taksiran kurang dari separuh kebenaran karena kebetulan tidak memuat episode eskalasi. CI sampling tidak menunjukkan ini karena semua path berasal dari **satu** riwayat (kesalahan input yang sama).

Karena itu report memuat `sizing.tail_reliability` dan gerbang memberi WAIT pada `UNRELIABLE` (15.2).

---

## 13. Kerangka Validasi

Lapisan yang paling sering dilupakan; pembeda simulasi serius dari "fan chart yang cantik".

```mermaid
flowchart TD
    G["Kandidat generator / konfigurasi"] --> V7["V7 Integritas ledger"]
    V7 --> V8["V8 Deteksi sizing"]
    V8 --> V11["V11 Validator konfigurasi"]
    V11 --> V12["V12 Waktu server dan balance"]
    V12 --> V1["V1 Known-Truth Lab"]
    V1 --> V2["V2 Null tests"]
    V2 --> V4["V4 Diagnostik konvergensi"]
    V4 --> V5["V5 Sensitivitas input"]
    V5 --> V9["V9 Invarian edge dan eksposur"]
    V9 --> V10["V10 Rekonsiliasi floating"]
    V10 --> V3["V3 Walk-forward coverage"]
    V3 --> V6["V6 Ensemble disagreement"]
    V6 --> D{"Lolos kriteria beku?"}
    D -- ya --> R["validation PASS"]
    D -- tidak --> X["Perbaiki atau buang komponen"]
```

### 13.1 Komponen validasi

| ID | Uji | Pertanyaan | Cara |
|---|---|---|---|
| **V1** | **Known-Truth Lab** | Bisakah metode menemukan kembali kebenaran yang ditanam? | Data sintetis dari proses berparameter diketahui (mis. GARCH-t), kalibrasi, bandingkan |
| **V2** | **Null tests** | Adakah "edge" yang ditemukan di tempat yang tidak ada? | Mode P: GBM null, label-swap BUY↔SELL harus tidak mengubah report. Mode L: kebijakan `zero` (10.4) — tanpa edge positif, hasil hanya dari varians |
| **V3** | **Walk-forward coverage** | Apakah pita 90% menangkap ±90% hasil nyata? | Kalibrasi di jendela lalu, forecast, cek realisasi; PIT histogram; Kupiec POF; Christoffersen independence |
| **V4** | **Konvergensi** | Stabil terhadap N dan seed? | Running estimate, beberapa seed, SE vs 1/√N |
| **V5** | **Sensitivitas** | Seberapa jauh hasil bergeser bila input digeser? | σ ±20%, tail index, block length ×0,5/×1/×2, normal vs t → tornado |
| **V6** | **Ensemble disagreement** | Seberapa beda antar-model? | Selisih generator = *model risk* |
| **V7** | **Integritas ledger** | Apakah perakitan dan bucketing tidak kehilangan P&L? | Σ P&L posisi = Σ P&L deal terkait; Σ P&L bucket = Σ P&L posisi; hitungan posisi dibuang/terbuka tercatat; rekonsiliasi dengan laporan terminal (E-15) |
| **V8** | **Deteksi sizing** | Apakah deklarasi lot sesuai bukti? Apakah lot bergantung pada hasil sebelumnya? | `sizing_diagnostics` per magic; mismatch = peringatan; fixture sintetis (FIX / acak / martingale / sampel kecil) harus terklasifikasi benar (uji 17.20); ambang riil di E-15/E-18 |
| **V9** | **Invarian edge dan eksposur** | Apakah urutan `k*` dan monotonisitas berlaku? | Varian titik `zero ≤ shrink_point ≤ retain`; drift pathwise monoton; `μ̂ ≤ 0` ⇒ varian titik identik; `shrink` (draw) **tidak** dituntut terurut, hanya dilaporkan (10.4) |
| **V10** | **Rekonsiliasi floating** | Seberapa dekat estimasi dengan equity nyata? | Interleaved DD ≥ DD tanpa dip; konvensi indeks brute force; pada data nyata dibandingkan dengan terminal/Recorder (E-17) |
| **V11** | **Validator konfigurasi** | Apakah skema menolak yang harus ditolak dan menerima yang harus diterima? | Uji 17.26: lot ≥ 0,01 tanpa maksimum, satu simbol, aturan lintas-field; `config.json` contoh (16.10) lolos |
| **V12** | **Waktu server dan balance** | Apakah offset/DST benar dan balance tidak mengotori P&L? | Uji 17.23–17.24; pada data nyata dicocokkan dengan laporan terminal (E-15) |

### 13.2 Skema walk-forward

```
waktu →
|──── kalibrasi (W) ────|── forecast (H) ──|
          |──── kalibrasi (W) ────|── forecast (H) ──|
                    |──── kalibrasi (W) ────|── forecast (H) ──|
Tiap jendela: fit → simulasi → bandingkan realisasi dengan pita.
Agregasi: berapa kali realisasi keluar dari pita vs yang diharapkan.
```

Catatan: dengan data ±1 tahun, jumlah jendela terbatas dan hanya sedikit rezim; karena itu penarikan 3–5 tahun disarankan (OI-02).

### 13.3 Protokol pembekuan ambang (D-15, P14)

1. **Fase 1:** ukur variasi metrik di data sintetis (Known-Truth Lab) untuk menetapkan toleransi realistis.
2. **Pembekuan:** tulis ambang (toleransi coverage, α Kupiec, jumlah jendela minimum, kriteria ablation) ke berkas bertanggal dan ber-hash; `config.thresholds_frozen = true`.
3. **Fase 4:** evaluasi data nyata **tanpa mengubah** ambang. Perubahan setelah melihat hasil = pembatalan validasi (versi ambang baru, evaluasi di data baru).

### 13.4 Kriteria penerimaan (ambang angka ditetapkan di OI-18 / OI-08)

| Uji | Indikator | Kriteria |
|---|---|---|
| Coverage pita nominal 90% | Proporsi realisasi di dalam pita | Dalam toleransi yang dibekukan |
| Kupiec POF (ekor 1%/5%) | p-value | Tidak menolak H₀ pada α yang dibekukan |
| Label-swap (Mode P) | Selisih maks BUY vs SELL | Dalam kelipatan SE Monte Carlo yang dibekukan |
| Known-truth recovery | Error parameter | Dalam toleransi; ν (tail) diperkirakan paling noisy |
| Konvergensi | Variasi antar-seed | Di bawah SE yang diharapkan |
| Integritas ledger | Selisih total P&L | ≤ toleransi numerik (≈1e-9) |
| Deteksi sizing | Klasifikasi fixture sintetis | Benar pada semua fixture; ambang riil dibekukan setelah E-15/E-18 |
| Urutan `k*` varian titik | `k*_zero ≤ k*_shrink_point ≤ k*_retain` | Selalu (pada kumpulan path yang sama) |
| Validator konfigurasi | Kasus uji skema | Semua lolos |
| Estimasi floating | Bias maksimum drawdown vs equity nyata | Dalam toleransi yang dibekukan setelah E-17 |

---

## 14. Kontrak Output (Report JSON v0.3)

### 14.1 Prinsip

- **Dua lapis artefak:** *raw* (matriks N × (T+1), binary) dan *report* (JSON ringkasan).
- **Multi-baris (pretty-printed, `indent=2`)**, urutan kunci stabil, agar developer dapat mengaudit tiap blok secara manual (D-11).
- **Detail dan kaya data**; setiap blok mandiri dan berisi `_note` singkat bila perlu.
- **Tanpa keputusan PASS/WAIT**; field numerik siap dipakai gerbang (Bagian 15). *Catatan v1.1.0:* `usage_scope` dan `direction_information` pada contoh v0.3 di bawah benar untuk laporan **lapisan risiko saja**; Addendum A01 (A5) memperluas kontrak secara aditif menjadi `mc-report/0.4.0` dengan blok `forecast`. (Status hasil uji di blok `validation`, mis. `"status": "PASS"` untuk satu uji, adalah **hasil uji**, bukan izin risiko.)
- **Satuan selalu eksplisit** (`unit`, `pnl_unit`, `reference_lot`) agar `k*` tidak salah dibaca sebagai kelipatan lot padahal lot, atau sebaliknya.
- **Estimasi diberi label** (`ESTIMATE`) dan ambang sementara diberi `thresholds_status`.
- Skema berversi (`schema_version`); field belum terisi bernilai `null` atau status `NOT_RUN` (tidak dihapus). Konsumen **mengabaikan field yang tidak dikenal**.
- NaN/Inf ditulis sebagai `null` (JSON valid).

### 14.2 Blok-blok report

| Blok | Isi | Tujuan |
|---|---|---|
| `scope` | simbol tunggal, timeframe, tipe akun, **`account_mode`**, **`risk_scope`**, cakupan | Lingkup (D-20, D-26, D-34) |
| `provenance` | seed, versi library, paralelisme, **ekosistem (E1/E2/E3)**, dataset + hash, artefak raw | Reproducibility & audit |
| `config` | skema parameter, level, hash konfigurasi, setelan yang diubah dari default, status pembekuan ambang | Anti-cherry-picking (P16) |
| `question` | pertanyaan, X%, α, horizon (**unit hari**) | Konteks |
| `ledger` | `data_origin`, unit resample, **`pnl_unit`**, `strategy_id`, tag, pooling, hitungan perakitan, **`balance_operations`**, **`server_time`**, overlap, homogenitas, kecukupan data, **`floating_pnl` (estimasi)** | Kualitas & asal data |
| **`sizing`** | deklarasi, cakupan DYNAMIC, lot evaluasi, `reference_lot`, `unit`, diagnostik per magic, `mismatch_warnings`, **`tail_reliability`** | Kelayakan `k*` (7.12) |
| `assumptions` | mode, generator, panjang blok (+sensitivitas), parameter uncertainty, skala eksposur, modal referensi, horizon, **`edge_policy` (statistik shrinkage)** | Transparansi asumsi |
| `volatility_model` | model/distribusi/parameter (Mode P) atau `used:false` | Spesifikasi (OI-06) |
| `results` | metrik, `exposure_analysis`: P(DD>x) vs k, **`exposure_limit.by_policy`**, headline, **`edge_dependence`** | Jawaban inti |
| `estimate_uncertainty` | SE, CI, sampel ekor, porsi parameter uncertainty | Kejujuran presisi |
| `model_risk` | hasil per generator/konfigurasi + selisih | Ketidaktahuan antar-model |
| `validation` | status V1–V12 (termasuk `sizing_detection`, `edge_policy_ordering`) | Kredibilitas |
| `validity` | kesegaran + syarat kedaluwarsa (jam pasar buka) | P8 |
| `usage_scope` | peruntukan & larangan | Cegah salah baca |
| `warnings` | peringatan eksplisit | Batasan |

### 14.3 Contoh report (angka = **placeholder ilustrasi**)

Contoh ini mewakili jalur paling sederhana: **FIX LOT**, `as_traded`, akun live. Isinya dipakai langsung oleh uji gerbang di 15.4 (JSON di bawah ini adalah JSON yang dibaca skrip uji, bukan salinan).

```json
{
  "schema_version": "mc-report/0.3.0",
  "illustrative_placeholder": true,
  "report_id": "mc-2026-12-03-0001",
  "created_utc": "2026-12-03T08:30:00Z",
  "scope": {
    "_note": "Satu run = satu simbol. Risiko simbol lain dan margin bersama tidak terwakili. account_mode TERPISAH dari data_origin.",
    "single_symbol": true,
    "symbol": "XAUUSD",
    "timeframe": "M15",
    "account_type": "hedging",
    "account_mode": "live",
    "risk_scope": "as_traded",
    "covers_other_symbols": false
  },
  "provenance": {
    "engine_version": "mclab 0.3.0-design",
    "python": "3.13",
    "libraries": {
      "numpy": "2.x",
      "scipy": "1.x",
      "pandas": "3.x",
      "arch": "9.x"
    },
    "ecosystems": {
      "e1_lab_core": {
        "entrypoint": "cli",
        "contract": [
          "config.json",
          "report.json"
        ]
      },
      "e2_data_connector": {
        "source": "mt5_api",
        "third_party_ea_connection": false,
        "reads": [
          "history_deals_get",
          "copy_rates_range"
        ]
      },
      "e3_webui": {
        "used": true,
        "bind": "127.0.0.1:8008",
        "job_id": "job-2026-12-03-0001"
      }
    },
    "master_seed": 20261203,
    "seed_policy": "SeedSequence.spawn per outer draw",
    "parallel": {
      "backend": "multiprocessing",
      "workers": 3,
      "reproducible_across_worker_counts": true
    },
    "dataset": {
      "deals": {
        "source": "mt5.history_deals_get",
        "start_utc": "2025-12-01T00:00:00Z",
        "end_utc": "2026-11-30T00:00:00Z",
        "n_deals": 624,
        "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
      },
      "bars": {
        "source": "mt5.copy_rates_range",
        "timeframe": "M15",
        "n_bars": 23400,
        "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
      }
    },
    "raw_artifacts": {
      "equity_paths": "raw/mc-2026-12-03-0001_equity.npy",
      "format": "npy",
      "dtype": "float32",
      "shape": [
        200000,
        121
      ]
    }
  },
  "config": {
    "_note": "Semua setelan panel kontrol dicatat. changed_from_default memperlihatkan apa yang digeser user.",
    "schema": "mc-params/0.3.0",
    "gui_level": "advanced",
    "config_hash": "0000000000000000000000000000000000000000000000000000000000000000",
    "changed_from_default": [
      "question.x_pct",
      "sizing.fix_lot.value"
    ],
    "run_log_id": "runlog-2026-12-03-0001",
    "thresholds_frozen": false
  },
  "question": {
    "id": "Q1",
    "text": "P(max drawdown > X%) vs ukuran lot; cari lot maksimum untuk tiap alpha",
    "x_pct": 20,
    "alpha_levels": [
      0.01,
      0.05,
      0.1
    ],
    "horizon": {
      "unit": "days",
      "value": 120
    }
  },
  "ledger": {
    "_note": "Ledger dirakit per position_id; unit resample = blok waktu karena akun hedging dan EA multi-posisi. Operasi balance TIDAK ikut P&L.",
    "data_origin": "real",
    "unit_of_resampling": "time_block_1D",
    "pnl_unit": "per_1.0_lot",
    "strategy_id": "magic=1001|XAUUSD|v1",
    "identity_source": "magic_number",
    "tags": {
      "horizon": {
        "value": "Day Trading",
        "source": "suggested_auto_accepted"
      },
      "style": {
        "value": "Breakout",
        "source": "manual"
      }
    },
    "pooling": {
      "enabled": false,
      "members": []
    },
    "assembly_counts": {
      "positions_closed": 612,
      "positions_still_open": 1,
      "positions_dropped_no_entry_in_window": 2
    },
    "balance_operations": {
      "n_deposits": 1,
      "total_deposits": 5000.0,
      "n_withdrawals": 6,
      "total_withdrawals": 1800.0,
      "excluded_from_pnl": true,
      "reference_capital": {
        "value": 10000.0,
        "source": "user"
      }
    },
    "server_time": {
      "mode": "auto",
      "detected_offset_hours": 2.0,
      "dst_rule": "ny_close_plus7",
      "day_boundary": "server_midnight",
      "verified_against_terminal": false
    },
    "overlap_diagnostics": {
      "avg_concurrent_positions": 1.26,
      "pct_active_time_multi_position": 0.23,
      "hedge_fraction_of_active_time": 0.12
    },
    "homogeneity_diagnostics": {
      "evaluated": false,
      "reason": "pooling disabled"
    },
    "data_sufficiency": {
      "tier": "UNCALIBRATED",
      "n_positions": 612,
      "n_buckets": 241,
      "thresholds_status": "not_calibrated (OI-19)"
    },
    "floating_pnl": {
      "included": true,
      "label": "ESTIMATE",
      "method": "mark_to_market_from_m15_bars",
      "bucket": "1D",
      "bar_ambiguity": "worst price inside bar used for opening and closing bars (conservative)",
      "estimated_max_floating_drawdown_pct_historical": 0.071,
      "note": "Riwayat equity tidak disimpan MT5; ini estimasi. Rekaman nyata hanya ke depan lewat Recorder EA (opsional)."
    }
  },
  "sizing": {
    "_note": "Deklarasi pengguna dicek terhadap bukti dari data. Mismatch = peringatan, bukan penolakan.",
    "declared_mode": "FIX_LOT",
    "dynamic_scope": null,
    "evaluation_lot": 0.7,
    "reference_lot": 1.0,
    "unit": "lot",
    "per_strategy": {
      "magic=1001|XAUUSD|v1": {
        "n_positions": 612,
        "distinct_lots": 1,
        "lot_median": 0.1,
        "lot_cv": 0.0,
        "spearman_lot_vs_prev_result": null,
        "after_loss_vs_after_win_lot_ratio": 1.0,
        "detected_mode": "FIX_LOT",
        "state_dependent": false,
        "direction": null,
        "mismatch_warnings": []
      }
    },
    "thresholds_status": "provisional (E-15)",
    "tail_reliability": "RELIABLE",
    "tail_reliability_reason": "lot tetap; sizing tidak bergantung pada hasil sebelumnya"
  },
  "assumptions": {
    "mode": "ledger_time_block",
    "generators": [
      {
        "name": "stationary_bootstrap_time_block",
        "block_length": {
          "method": "politis_white_auto",
          "value": 4.1,
          "sensitivity": {
            "0.5": 2.05,
            "1.0": 4.1,
            "2.0": 8.2
          }
        }
      }
    ],
    "parameter_uncertainty": {
      "enabled": true,
      "outer_draws": 200,
      "inner_paths": 1000,
      "ci_method": "batch_means_over_outer_draws"
    },
    "exposure_scaling": {
      "type": "linear_lot_multiplier",
      "unit": "lot",
      "baseline": "pnl normalised per 1.0 lot",
      "factor_grid": [
        0.25,
        0.5,
        0.75,
        1.0,
        1.5
      ]
    },
    "capital": {
      "initial": 10000,
      "currency": "USD",
      "peak_includes_initial_capital": true
    },
    "edge_policy": {
      "policy": "shrink",
      "one_sided": true,
      "s0_annual_sharpe_prior": 0.5,
      "mu_hat_per_lot_per_day": 41.0,
      "se_of_mean": 38.0,
      "lambda": 0.19,
      "mu_used_per_lot_per_day": 7.8,
      "posterior_sd": 16.6,
      "edge_uncertainty_simulated_in_outer_loop": true
    },
    "ruin_threshold_pct": 50
  },
  "volatility_model": {
    "used": false,
    "reason": "Mode ledger_time_block tidak memakai model volatilitas",
    "default_when_mode_p": {
      "model": "GARCH(1,1)",
      "fit_distribution": "t",
      "simulation_residuals": "empirical"
    }
  },
  "results": {
    "n_paths_total": 200000,
    "metrics": {
      "_note": "Metrik di bawah dihitung pada lot evaluasi dan kebijakan edge headline.",
      "at_exposure_k": 0.7,
      "max_drawdown_pct": {
        "quantiles": {
          "p50": 0.074,
          "p90": 0.152,
          "p95": 0.178,
          "p99": 0.226
        },
        "quantile_ci95": {
          "p95": [
            0.173,
            0.183
          ],
          "p99": [
            0.217,
            0.235
          ]
        },
        "expected_shortfall_95": 0.201
      },
      "final_return_pct": {
        "quantiles": {
          "p05": -0.11,
          "p50": 0.05,
          "p95": 0.27
        }
      },
      "longest_losing_streak_blocks": {
        "quantiles": {
          "p50": 5,
          "p95": 9,
          "p99": 12
        }
      }
    },
    "exposure_analysis": {
      "x_pct": 20,
      "unit": "lot",
      "reference_lot": 1.0,
      "factor_grid": [
        0.25,
        0.5,
        0.75,
        1.0,
        1.5
      ],
      "headline_policy": "shrink",
      "p_dd_gt_x": {
        "0.25": {
          "p": 0.0002,
          "ci95": [
            0.0,
            0.0005
          ]
        },
        "0.5": {
          "p": 0.006,
          "ci95": [
            0.0054,
            0.0066
          ]
        },
        "0.75": {
          "p": 0.031,
          "ci95": [
            0.03,
            0.032
          ]
        },
        "1.0": {
          "p": 0.083,
          "ci95": [
            0.0817,
            0.0843
          ]
        },
        "1.5": {
          "p": 0.3,
          "ci95": [
            0.2979,
            0.3021
          ]
        }
      },
      "exposure_limit": {
        "_note": "k* = lot maksimum (data dinormalisasi per lot, reference_lot = 1.0); memakai batas ATAS CI95 (konservatif). lot_star = floor_to_step(k_star x reference_lot, 0.01).",
        "headline_policy": "shrink",
        "headline_policy_reason": "default",
        "by_policy": {
          "retain": {
            "alpha_0.01": {
              "k_star": 0.8,
              "lot_star": 0.8,
              "status": "OK"
            },
            "alpha_0.05": {
              "k_star": 1.1,
              "lot_star": 1.1,
              "status": "OK"
            },
            "alpha_0.10": {
              "k_star": 1.38,
              "lot_star": 1.38,
              "status": "OK"
            }
          },
          "shrink": {
            "alpha_0.01": {
              "k_star": 0.58,
              "lot_star": 0.58,
              "status": "OK"
            },
            "alpha_0.05": {
              "k_star": 0.83,
              "lot_star": 0.83,
              "status": "OK"
            },
            "alpha_0.10": {
              "k_star": 1.05,
              "lot_star": 1.05,
              "status": "OK"
            }
          },
          "shrink_point": {
            "alpha_0.01": {
              "k_star": 0.6,
              "lot_star": 0.6,
              "status": "OK"
            },
            "alpha_0.05": {
              "k_star": 0.86,
              "lot_star": 0.86,
              "status": "OK"
            },
            "alpha_0.10": {
              "k_star": 1.08,
              "lot_star": 1.08,
              "status": "OK"
            }
          },
          "zero": {
            "alpha_0.01": {
              "k_star": 0.41,
              "lot_star": 0.41,
              "status": "OK"
            },
            "alpha_0.05": {
              "k_star": 0.62,
              "lot_star": 0.62,
              "status": "OK"
            },
            "alpha_0.10": {
              "k_star": 0.8,
              "lot_star": 0.8,
              "status": "OK"
            }
          }
        }
      },
      "edge_dependence": {
        "_note": "Dihitung dari varian TITIK (zero <= shrink_point <= retain). Varian 'shrink' (draw posterior) tidak dijamin terurut terhadap 'zero' (Jensen).",
        "point_variants_ordered": true,
        "headline_below_k_zero": false,
        "k_star_alpha_0.05": {
          "zero": 0.62,
          "shrink_point": 0.86,
          "retain": 1.1
        }
      }
    }
  },
  "estimate_uncertainty": {
    "tail_samples_p99": 2000,
    "mc_standard_error": {
      "p_dd_gt_x_at_k0.7": 0.0002
    },
    "parameter_uncertainty_share_of_variance": 0.35,
    "note": "CI hanya mencakup sampling error dan parameter uncertainty (termasuk ketidakpastian edge); tidak mencakup kesalahan struktur model, nonlinearitas eksposur, atau estimasi floating yang meleset."
  },
  "model_risk": {
    "ensemble": [
      {
        "generator": "stationary_bootstrap_time_block",
        "p_dd_gt_x_at_k0.7": 0.025
      },
      {
        "generator": "stationary_bootstrap_time_block_x0.5",
        "p_dd_gt_x_at_k0.7": 0.0221
      },
      {
        "generator": "stationary_bootstrap_time_block_x2.0",
        "p_dd_gt_x_at_k0.7": 0.0293
      },
      {
        "generator": "iid_trade_bootstrap",
        "p_dd_gt_x_at_k0.7": 0.0071
      }
    ],
    "spread_p_dd_gt_x_at_k0.7": 0.0222,
    "note": "Resample per-trade lebih rendah: meremehkan risiko pada ledger tumpang tindih."
  },
  "validation": {
    "ledger_integrity": {
      "status": "PASS",
      "checks": [
        "sum_positions_equals_sum_deals",
        "sum_buckets_equals_sum_positions",
        "balance_ops_excluded"
      ]
    },
    "sizing_detection": {
      "status": "PASS",
      "checks": [
        "declared_vs_detected_consistent"
      ]
    },
    "edge_policy_ordering": {
      "status": "PASS",
      "checks": [
        "k_zero <= k_shrink_point <= k_retain"
      ]
    },
    "direction_blind_test": {
      "status": "NOT_APPLICABLE",
      "reason": "Mode L"
    },
    "known_truth_recovery": {
      "status": "NOT_RUN"
    },
    "coverage_test": {
      "status": "NOT_RUN",
      "nominal": 0.9,
      "observed": null,
      "kupiec_p_value": null
    },
    "sensitivity": {
      "status": "NOT_RUN"
    }
  },
  "validity": {
    "status": "FRESH",
    "valid_from_utc": "2026-12-03T08:30:00Z",
    "expires_after": {
      "max_age_market_hours": 168,
      "max_new_data_fraction": 0.2
    },
    "thresholds_status": "initial_unvalidated",
    "invalidated_by": []
  },
  "usage_scope": {
    "intended_use": [
      "risk_estimation",
      "exposure_bounds",
      "robustness_audit"
    ],
    "not_for": [
      "direction_prediction",
      "entry_signal"
    ],
    "direction_information": "none"
  },
  "warnings": [
    "Angka pada contoh ini adalah placeholder ilustrasi.",
    "Hasil bersyarat pada asumsi di blok 'assumptions' dan pada kebijakan edge headline (shrink); lihat by_policy untuk varian lain.",
    "Drawdown mengambang adalah ESTIMASI dari bar M15 dan belum direkonsiliasi dengan riwayat equity nyata.",
    "Validasi coverage belum dijalankan; ambang kecukupan data dan ambang deteksi sizing belum dikalibrasi."
  ]
}
```

### 14.3.1 Fragmen: DYNAMIC LOT dengan fixed-lot counterfactual

Hanya blok yang **berbeda** dari contoh di atas yang ditampilkan (fragmen, bukan report lengkap). Perhatikan `risk_scope`, deteksi state-dependence, dan pindahnya headline ke `zero`:

```json
{
  "_fragment": true,
  "scope": { "account_mode": "demo", "risk_scope": "signal_only_counterfactual" },
  "sizing": {
    "declared_mode": "DYNAMIC_LOT",
    "dynamic_scope": "fixed_lot_counterfactual",
    "evaluation_lot": 0.1,
    "reference_lot": 1.0,
    "unit": "lot",
    "per_strategy": {
      "magic=2002|XAUUSD|v1": {
        "n_positions": 540,
        "distinct_lots": 5,
        "lot_median": 0.1,
        "lot_cv": 1.26,
        "spearman_lot_vs_prev_result": -0.88,
        "after_loss_vs_after_win_lot_ratio": 2.0,
        "detected_mode": "DYNAMIC_LOT",
        "state_dependent": true,
        "direction": "up_after_loss",
        "mismatch_warnings": []
      }
    },
    "tail_reliability": "RELIABLE",
    "tail_reliability_reason": "counterfactual lot tetap: andal hanya untuk risiko sinyal, bukan risiko EA asli"
  },
  "results": {
    "exposure_analysis": {
      "headline_policy": "zero",
      "exposure_limit": {
        "headline_policy": "zero",
        "headline_policy_reason": "sizing_state_dependent_auto_switch_to_zero"
      }
    }
  },
  "warnings": [
    "Counterfactual: hanya menjawab risiko sinyal dengan lot tetap; BUKAN risiko EA asli yang menaikkan lot setelah rugi.",
    "Gerbang tidak boleh memberi PASS pada report dengan risk_scope signal_only_counterfactual.",
    "Akun demo: slippage dan spread tidak realistis."
  ]
}
```

### 14.4 Status validity

| Status | Arti | Kondisi (usulan; ambang di OI-09) |
|---|---|---|
| `FRESH` | Layak dipakai | Umur < ambang (jam pasar buka); data baru < ambang; validasi lolos |
| `AGING` | Dengan hati-hati | Mendekati batas umur / fraksi data baru |
| `STALE` | Kedaluwarsa | Melewati batas umur / data baru terlalu banyak |
| `INVALID` | Tidak boleh dipakai | Validasi gagal, asumsi dilanggar, atau volatilitas realisasi keluar jauh dari pita prediksi |

### 14.5 Layout artefak

```
runs/
├─ journal.jsonl                  # satu baris per job (dari E3 dan CLI)
└─ mc-2026-12-03-0001/
   ├─ report.json                 # multi-baris, untuk dibaca manusia dan script
   ├─ manifest.json
   ├─ ledger.json                 # hasil perakitan + sizing + balance + overlap
   ├─ calibration.json            # block length, edge_stats, parameter Mode P
   ├─ validation.json
   ├─ config.json                 # setelan panel lengkap (hash ada di report)
   └─ raw/
      └─ mc-2026-12-03-0001_equity.npy
```

### 14.6 Peta perubahan v0.2 → v0.3

| Perubahan | Field | Alasan |
|---|---|---|
| Baru | `scope.account_mode`, `scope.risk_scope` | D-34, D-26 |
| Baru | blok `sizing` (+ `tail_reliability`) | D-25, D-26 |
| Baru | `ledger.balance_operations`, `ledger.server_time`, `ledger.pnl_unit` | D-31, D-32, D-28 |
| Diubah | `ledger.floating_pnl`: `included:false` → estimasi berlabel (`label: ESTIMATE`, `method`, `estimated_max_floating_drawdown_pct_historical`) | D-33 |
| Diubah | `assumptions.edge_policy`: string → objek statistik shrinkage | D-29 |
| Diubah | `results.exposure_analysis.exposure_limit`: `{alpha_x: …}` → `{headline_policy, headline_policy_reason, by_policy: {kebijakan: {alpha_x: {k_star, lot_star, status}}}}` | D-30 |
| Baru | `results.exposure_analysis.unit`, `reference_lot`, `headline_policy`, `edge_dependence` | D-28, D-30 |
| Diubah | `results.metrics.at_exposure_factor` → `at_exposure_k` | Konsisten dengan satuan lot |
| Diubah | `question.horizon.unit`: `blocks_1D` → `days` | D-38 |
| Baru | `provenance.ecosystems`, `config.schema` | D-35 |
| Baru | `validation.sizing_detection`, `validation.edge_policy_ordering` | V8, V9 |

### 14.7 Aturan stabilitas skema

1. Menambah field = perubahan minor (`0.3.x`); konsumen mengabaikan field tak dikenal.
2. Menghapus atau mengubah arti field = perubahan mayor dan wajib lewat change-control (21.4).
3. Semua field yang dibaca gerbang (15.2) bersifat **kontrak**: `scope.symbol`, `scope.account_mode`, `scope.risk_scope`, `sizing.tail_reliability`, `validity.status`, `ledger.data_origin`, `ledger.data_sufficiency.tier`, `validation.*.status`, `results.exposure_analysis.{reference_lot, exposure_limit.headline_policy, exposure_limit.by_policy}`, `results.metrics.{at_exposure_k, max_drawdown_pct.quantiles}`.

---

## 15. Konsumen Report: Gerbang Izin Risiko

Report **tidak** berisi PASS/WAIT. Script terpisah membaca report + keadaan live lalu menurunkan keputusan, sehingga pemilik proyek dapat mengaudit alasan tiap keputusan. Ini gambaran pemakaian masa depan; integrasi ke sistem lain tetap ditunda. *Catatan v1.1.0:* gerbang di bagian ini adalah **lapisan 1 (izin risiko, v0.3)** dan tidak berubah; Addendum A01 (A6) menambahkan lapisan 2 (arah, v0.4) **di atasnya**, tanpa pernah melonggarkan lapisan 1.

```mermaid
flowchart LR
    R["report.json v0.3"] --> S["Script gerbang: evaluate_gate"]
    L["Keadaan live: simbol, lot atau k, drawdown live"] --> S
    C["Ambang beku: rules, registered_utc"] --> S
    S --> O["decision + reasons + flags + evidence"]
```

### 15.1 Prinsip

| Prinsip | Isi |
|---|---|
| Izin risiko | PASS = risiko dalam batas, bukan "saatnya masuk" |
| Deterministik | Tanpa keacakan; aturan eksplisit; alasan tercatat |
| Ambang beku | `rules.registered_utc` ditulis **sebelum** melihat hasil; mengubahnya setelah melihat hasil = feedback loop |
| Diuji out-of-sample | Manfaat gerbang (mis. apakah WAIT benar-benar menghindari periode buruk) diuji di data yang tak dipakai menyetel ambang |
| Konservatif | Data tak memadai / validasi belum jalan / asal data bukan `real` / **cakupan counterfactual** / **ekor tidak andal** → WAIT |
| Flag ≠ WAIT | Hal yang perlu diketahui tetapi tidak membatalkan izin (akun demo, ketergantungan edge, DD di atas p95) menjadi **flag** |

### 15.2 Aturan gerbang v0.3 `[PROPOSED]`

| Aturan | Hasil bila terpenuhi |
|---|---|
| Simbol report ≠ simbol live | WAIT `symbol_mismatch` |
| `scope.risk_scope` = `signal_only_counterfactual` | **WAIT** `risk_scope_counterfactual` — counterfactual **tidak boleh PASS** (D-26) |
| `sizing.tail_reliability` = `UNRELIABLE` | **WAIT** `sizing_tail_unreliable` |
| `scope.account_mode` = `demo` | **flag** `account_mode_demo` (bukan WAIT; D-34) |
| `validity.status` ∈ {STALE, INVALID} | WAIT; `AGING` → flag |
| `ledger.data_origin` ≠ `real` | WAIT `data_origin_not_real` |
| Tier kecukupan `REJECT` | WAIT; `LOW_CONFIDENCE`/`UNCALIBRATED` → WAIT (bisa dilonggarkan) |
| Validasi wajib belum PASS (`ledger_integrity`, `coverage_test`) | WAIT |
| `k` live (dari `lot / reference_lot` atau `exposure_k`) > `k*` **headline** pada α terpilih | WAIT `exposure_above_limit` |
| `edge_dependence` ≠ `NONE` (live > `k*_zero`, varian titik) | **flag** `edge_dependent_exposure` |
| Status limit ≠ `OK` (mis. `CAPPED_AT_K_HI`) | flag `exposure_limit_<status>` |
| Limit atau eksposur live tidak ada | WAIT `exposure_limit_or_live_exposure_missing` |
| Drawdown live > p99 simulasi | WAIT; > p95 → flag |
| `abs(k_live − k_dasar) / k_dasar` > toleransi relatif (0,25) | flag `dd_comparison_not_like_for_like` (perbandingan DD live dilewati) |

Cost-hurdle (biaya vs volatilitas) belum masuk karena membutuhkan model biaya Mode P (H5, OI-12).

### 15.3 Kode gerbang v0.3

Disimpan sebagai berkas terpisah (`gate_consumer.py`); sudah diuji pada **sebelas skenario** (dan satu uji konversi lot→k) terhadap JSON contoh di Bagian 14.3. Perubahan dari v0.2: aturan `risk_scope`, `tail_reliability`, `account_mode`, `by_policy` + `headline_policy`, `edge_dependence`, konversi lot→k lewat `reference_lot`, dan toleransi **relatif**.

```python
import json

RULES = {
    "registered_utc": "2026-12-03T00:00:00Z",       # dibekukan SEBELUM melihat hasil apa pun
    "alpha_key": "alpha_0.05",
    "require_data_origin": "real",
    "flag_account_modes": ["demo"],                   # demo -> flag, bukan WAIT
    "block_risk_scope": ["signal_only_counterfactual"],   # counterfactual tidak boleh PASS
    "block_sizing_tail": ["UNRELIABLE"],
    "block_on_validity": ["STALE", "INVALID"],
    "wait_on_low_confidence": True,
    "required_validation": ["ledger_integrity", "coverage_test"],
    "k_rel_tolerance": 0.25,                          # toleransi relatif untuk perbandingan DD live
}


def _edge_dependence(k_live, ks):
    if k_live <= ks["zero"]:
        return "NONE"
    if k_live <= ks["shrink_point"]:
        return "PARTIAL"
    if k_live <= ks["retain"]:
        return "RETAIN_ONLY"
    return "EXCEEDS_ALL"


def evaluate_gate(report, live, rules=RULES):
    """Gerbang IZIN RISIKO (bukan sinyal arah). Deterministik; report tidak berisi teks PASS/WAIT.
    live = {"symbol", "lot" ATAU "exposure_k", "drawdown_pct"}."""
    reasons, flags, evidence = [], [], {}
    scope = report["scope"]

    if scope["symbol"] != live["symbol"]:
        reasons.append("symbol_mismatch")
    if scope.get("account_mode") in rules["flag_account_modes"]:
        flags.append(f"account_mode_{scope['account_mode']}")
    if scope.get("risk_scope", "as_traded") in rules["block_risk_scope"]:
        reasons.append("risk_scope_counterfactual")
    if report["sizing"]["tail_reliability"] in rules["block_sizing_tail"]:
        reasons.append("sizing_tail_unreliable")

    status = report["validity"]["status"]
    if status in rules["block_on_validity"]:
        reasons.append(f"validity_{status.lower()}")
    elif status == "AGING":
        flags.append("validity_aging")

    if report["ledger"]["data_origin"] != rules["require_data_origin"]:
        reasons.append("data_origin_not_real")

    tier = report["ledger"]["data_sufficiency"]["tier"]
    if tier == "REJECT":
        reasons.append("data_insufficient")
    elif tier in ("LOW_CONFIDENCE", "UNCALIBRATED") and rules["wait_on_low_confidence"]:
        reasons.append(f"data_{tier.lower()}")

    for name in rules["required_validation"]:
        st = report["validation"].get(name, {}).get("status", "MISSING")
        if st != "PASS":
            reasons.append(f"validation_{name}_{st.lower()}")

    ea = report["results"]["exposure_analysis"]
    ref_lot = ea["reference_lot"]
    k_live = live["lot"] / ref_lot if "lot" in live else live.get("exposure_k")
    by_pol = ea["exposure_limit"]["by_policy"]
    headline = ea["exposure_limit"]["headline_policy"]
    limit = by_pol.get(headline, {}).get(rules["alpha_key"])
    if limit is None or k_live is None:
        reasons.append("exposure_limit_or_live_exposure_missing")
    else:
        evidence.update({"headline_policy": headline, "k_star": limit["k_star"], "lot_star": limit["lot_star"], "k_live": k_live})
        if limit["status"] != "OK":
            flags.append(f"exposure_limit_{limit['status'].lower()}")
        if k_live > limit["k_star"]:
            reasons.append("exposure_above_limit")
        ks = {p: by_pol[p][rules["alpha_key"]]["k_star"] for p in ("zero", "shrink_point", "retain")}
        dep = _edge_dependence(k_live, ks)
        evidence["edge_dependence"] = dep
        if dep != "NONE":
            flags.append("edge_dependent_exposure")

    m = report["results"]["metrics"]
    base_k = m["at_exposure_k"]
    if k_live is not None and abs(k_live - base_k) / base_k > rules["k_rel_tolerance"]:
        flags.append("dd_comparison_not_like_for_like")
    elif k_live is not None:
        q = m["max_drawdown_pct"]["quantiles"]
        evidence["live_dd"] = live["drawdown_pct"]
        if live["drawdown_pct"] > q["p99"]:
            reasons.append("live_drawdown_above_p99")
        elif live["drawdown_pct"] > q["p95"]:
            flags.append("live_drawdown_above_p95")

    return {"decision": "WAIT" if reasons else "PASS",
            "reasons": reasons, "flags": flags, "evidence": evidence}


if __name__ == "__main__":
    import sys
    rep = json.load(open(sys.argv[1], encoding="utf-8"))
    live = json.load(open(sys.argv[2], encoding="utf-8"))
    print(json.dumps(evaluate_gate(rep, live), indent=2))
```

### 15.4 Hasil uji skenario (data contoh; bukan bukti kegunaan gerbang)

Keadaan live dasar: `lot = 0,6` (di bawah `k*_zero` = 0,62 dan dekat dengan `k` dasar 0,7), DD live 8%. Ambang dari JSON contoh: p95 = 17,8%, p99 = 22,6%, `k*` headline (α = 0,05) = 0,83.

| # | Skenario | Hasil diharapkan |
|---|---|---|
| S1 | Report contoh apa adanya (coverage belum jalan, kecukupan belum dikalibrasi) | **WAIT** (`data_uncalibrated`, `validation_coverage_test_not_run`) |
| S2 | Report disetel hipotetis: tier NORMAL, coverage PASS; live dasar | **PASS**, tanpa flag |
| S3 | S2 dengan DD live 20% (di antara p95 dan p99) | **PASS** + flag `live_drawdown_above_p95` |
| S4 | S2 dengan DD live 24% (di atas p99) | **WAIT** (`live_drawdown_above_p99`) |
| S5 | S2 dengan lot live 1,2 (> `k*` = 0,83; di atas `k*_retain`) | **WAIT** (`exposure_above_limit`) + flag `edge_dependent_exposure`, `dd_comparison_not_like_for_like` |
| S6 | S2 dengan `data_origin = synthetic` | **WAIT** (`data_origin_not_real`) |
| S7 | S2 dengan `risk_scope = signal_only_counterfactual` | **WAIT** (`risk_scope_counterfactual`); diuji juga untuk lot 0,01 / 0,3 / 0,6: **tidak pernah PASS** |
| S8 | S2 dengan `account_mode = demo` | **PASS** + flag `account_mode_demo` |
| S9 | S2 dengan `tail_reliability = UNRELIABLE` | **WAIT** (`sizing_tail_unreliable`) |
| S10 | S2 dengan lot live 0,8 (antara `k*_zero` 0,62 dan `k*` headline 0,83) | **PASS** + flag `edge_dependent_exposure` (`PARTIAL`) |
| S11 | S2 dengan lot live 0,5 (≤ `k*_zero`, tetapi selisih 29% dari `k` dasar 0,7) | **PASS** + flag `dd_comparison_not_like_for_like` (`NONE`) |
| S12 | `reference_lot = 0,1`, `k` dasar 7,0, lot live 0,07 | `k_live = 0,7` (konversi lot→k benar) |

### 15.5 Batasan gerbang

1. **Arti "lot live".** Konversi `k = lot / reference_lot` mengandaikan skala lot berlaku **proporsional pada semua posisi** strategi. Untuk EA multi-posisi, `lot` yang dimasukkan adalah **ukuran lot dasar** yang dievaluasi, bukan jumlah lot seluruh posisi terbuka.
2. **Counterfactual tidak pernah PASS** adalah kebijakan, bukan kesalahan: ia mencegah "risiko sinyal" dibaca sebagai "risiko EA".
3. **Demo memberi flag, bukan WAIT**: data demo sah, tetapi eksekusinya tidak realistis.
4. `edge_dependent_exposure` memakai varian **titik** (`zero` ≤ `shrink_point` ≤ `retain`), bukan draw posterior (10.4).
5. Gerbang belum menguji dirinya sendiri secara out-of-sample; itu syarat Fase 5.

---

## 16. Panel Kontrol WebUI dan Parameter

E3 (ekosistem ketiga, 8.0) adalah **panel kontrol riset**, bukan dashboard. Ia mengatur parameter, menjalankan job, dan menampilkan **teks** (telemetry, journal, ringkasan report). Keputusan terkait: D-37 (vanilla, tanpa chart/library), D-35 (tiga ekosistem), P16 dan P20 (berpagar dan tercatat; skema tunggal).

### 16.1 Filosofi dan batas

| Prinsip | Isi |
|---|---|
| Panel kontrol, bukan dashboard | Tombol, field, checkbox, dropdown, **telemetry log**, **journal log**. **Tanpa chart, tanpa library front-end** |
| Satu sumber kebenaran | **Satu skema** (`param_schema.json`, 16.4) menentukan field, tipe, rentang, default, level, dan aturan lintas-field. Form dibangkitkan dari skema; validasi dijalankan **di server** (E1) |
| Server yang menentukan | Form hanya mencerminkan pagar. Konfigurasi yang tidak lolos server ditolak (HTTP 422) walau form diakali |
| Tiga level | **Basic** (hal yang pasti dibutuhkan setiap run) · **Advanced** (dengan peringatan) · **Expert** (kebijakan edge, ambang deteksi, compute). Field turun-level tidak pernah menghilang, hanya disembunyikan |
| Kebebasan berpagar | Pengguna bebas menyetel, tetapi setiap run mencatat hash konfigurasi, daftar setelan yang diubah dari default, dan log run (16.9) |
| Lokal saja | Hanya di `127.0.0.1` (16.8). Bukan layanan jaringan |
| Hasil sebagai teks | Ringkasan report (angka, flag, peringatan) sebagai teks; visual lewat PNG opsional dari engine di luar panel |

### 16.2 Wireframe (ASCII)

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ MC LAB — panel kontrol                                127.0.0.1:8008     status: IDLE      │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Level: (•) Basic  ( ) +Advanced  ( ) +Expert                       [ Validasi ] [ Jalankan ]│
├───────────────────────────────────────────────┬──────────────────────────────────────────┤
│ DATA                                          │ HASIL VALIDASI (server)                  │
│  Simbol ............ [XAUUSD     ]            │  ✔ konfigurasi valid                     │
│  Sumber data ....... [mt5_api   ▾]            │  ⚠ account.mode: akun demo: slippage ... │
│  Rentang (hari) .... [365       ]             │  ⚠ account.reference_capital kosong ...  │
│  Mode akun ......... [auto      ▾]            │  ✖ (error menghalangi tombol Jalankan)   │
│  Modal referensi ... [10000.0   ]             ├──────────────────────────────────────────┤
│ STRATEGI                                      │ TELEMETRY (SSE)                          │
│  Sumber identitas .. [magic_number ▾]         │  [LOADING_DATA 10%] membaca deal ...     │
│  Magic ............. [1001      ]            │  [ASSEMBLING   35%] 412 posisi, 2 dibuang│
│  Pakai deal sejak .. [2026-01-15]             │  [SIMULATING   70%] draw 140/200         │
│ LOT                                           │  [REPORTING    95%] report.json ditulis  │
│  Mode lot .......... [FIX_LOT   ▾]  terdeteksi: FIX_LOT (lencana)                         │
│  Lot evaluasi ...... [0.70      ]   min 0,01 · tanpa maksimum                            │
│ PERTANYAAN                                    ├──────────────────────────────────────────┤
│  X (%) [20]  Alpha [0.05]  Horizon [120] hari │ JOURNAL (JSONL, satu baris per job)      │
│ (Advanced / Expert tampil sesuai level)       │  job-… DONE  hash=ab12…  XAUUSD  ...     │
└───────────────────────────────────────────────┴──────────────────────────────────────────┘
```

Lencana "terdeteksi" di samping mode lot berasal dari `sizing_diagnostics` (7.12.3). Pada skeleton teruji (17.27) lencana belum tersambung ke data: yang diuji ialah pembangkitan form dari skema, filter level, validasi server, menjalankan job, telemetry, dan journal.

### 16.3 Tiga level dan daftar parameter

Tabel di bawah **dibangkitkan otomatis dari `param_schema.json`** saat dokumen dirakit, sehingga tidak dapat menyimpang dari skema. `Default` kosong = `null` (tidak diisi).

**Level Basic** (18 parameter)

| Parameter | Label | Tipe | Default | Rentang / pilihan | Syarat aktif | Peringatan |
|---|---|---|---|---|---|---|
| `symbol` | Simbol | str | `—` | pola [A-Za-z0-9._#+\-]{1,32}; wajib |  |  |
| `engine.mode` | Mode simulasi | enum | `"ledger"` | ledger · price |  |  |
| `timeframe` | Timeframe bar | enum | `"M15"` | M1 · M5 · M15 · M30 · H1 · H4 · D1 |  |  |
| `history.lookback_days` | Rentang riwayat (hari) | int | `365` | min 30; maks 3650 |  | < 365: kurang dari 1 tahun: sedikit rezim pasar |
| `connector.source` | Sumber data | enum | `"mt5_api"` | mt5_api · file_import · recorder_ea |  |  |
| `account.mode` | Mode akun | enum | `"auto"` | auto · demo · live |  | = demo: akun demo: slippage/spread tidak realistis; report diberi flag |
| `account.reference_capital` | Modal referensi untuk DD% | float | `—` | > 0; boleh kosong |  |  |
| `strategy.identity_source` | Sumber identitas strategi | enum | `"magic_number"` | magic_number · comment · manual_group |  |  |
| `strategy.magics` | Magic number (kosong = semua pada simbol ini) | int_list | `[]` | min 0 |  |  |
| `strategy.version_tag` | Tag versi strategi (deskriptif) | str | `—` | boleh kosong |  |  |
| `strategy.version_from` | Pakai deal sejak tanggal (batas versi, YYYY-MM-DD) | str | `—` | pola \d{4}-\d{2}-\d{2}; boleh kosong |  |  |
| `sizing.mode` | Mode lot | enum | `"FIX_LOT"` | FIX_LOT · DYNAMIC_LOT |  |  |
| `sizing.fix_lot.value` | Lot evaluasi (kosong = lot historis terdeteksi) | float | `—` | min 0.01; boleh kosong | `sizing.mode` ∈ ['FIX_LOT'] | ≥ 10: lot besar (>= 10): hanya peringatan, tidak ada batas atas |
| `sizing.dynamic_scope` | Cakupan DYNAMIC LOT | enum | `"fixed_lot_counterfactual"` | fixed_lot_counterfactual · as_traded | `sizing.mode` ∈ ['DYNAMIC_LOT'] |  |
| `question.x_pct` | Ambang drawdown X (%) | float | `20` | min 1; maks 90 |  |  |
| `question.alpha` | Alpha | float | `0.05` | min 0.001; maks 0.25 |  |  |
| `question.horizon.value` | Horizon | int | `120` | min 20; maks 1000 |  |  |
| `question.horizon.unit` | Satuan horizon | enum | `"days"` | days · trades |  |  |

**Level Advanced** (18 parameter)

| Parameter | Label | Tipe | Default | Rentang / pilihan | Syarat aktif | Peringatan |
|---|---|---|---|---|---|---|
| `simulation.generator` | Generator Mode L | enum | `"time_block"` | time_block · per_trade_comparison |  |  |
| `simulation.block_length.mode` | Mode panjang blok | enum | `"auto"` | auto · factor · manual |  |  |
| `simulation.block_length.value` | Nilai panjang blok / faktor | float | `—` | min 1; boleh kosong | `simulation.block_length.mode` ∈ ['factor', 'manual'] | ≤ 1: panjang blok 1 membuang dependensi (setara iid) |
| `simulation.n_paths_total` | Jumlah path total | int | `100000` | min 10000; maks 1000000 |  |  |
| `simulation.outer_draws` | Outer draw B | int | `200` | min 50; maks 1000 |  | < 100: B kecil: CI kasar |
| `simulation.factor_grid` | Grid faktor eksposur k | float_list | `[0.5, 1.0, 1.5, 2.0, 3.0]` | > 0 |  |  |
| `simulation.bucket` | Frekuensi blok | enum | `"1D"` | 1D · 4H · 1H |  | in ['1H', '4H']: blok pendek memperpanjang dependensi (OI-24); estimasi floating hanya 1D |
| `floating.mode` | Drawdown mengambang | enum | `"estimate_m15"` | off · estimate_m15 · recorder |  | = off: drawdown mengambang tidak tertangkap |
| `floating.contract_size` | Contract size (kosong = dari simbol) | float | `—` | > 0; boleh kosong |  |  |
| `server_time.mode` | Zona waktu server | enum | `"auto"` | auto · fixed · zone · ny_close_plus7 |  |  |
| `server_time.fixed_hours` | Offset tetap (jam) | float | `—` | min -12; maks 14; boleh kosong | `server_time.mode` ∈ ['fixed'] |  |
| `server_time.zone` | Nama zona IANA | str | `—` | boleh kosong | `server_time.mode` ∈ ['zone'] |  |
| `vol_model.model` | Model volatilitas | enum | `"garch"` | garch · gjr · egarch | `engine.mode` ∈ ['price'] |  |
| `vol_model.distribution` | Distribusi fitting | enum | `"t"` | t · skewt · normal | `engine.mode` ∈ ['price'] | = normal: normal meremehkan ekor |
| `pooling.enabled` | Pooling antar-strategi | bool | `false` |  |  |  |
| `tags.horizon` | Tag Horizon (deskriptif) | str | `—` | boleh kosong |  |  |
| `tags.style` | Tag Gaya (deskriptif) | str | `—` | boleh kosong |  |  |
| `seed` | Seed induk (kosong = acak, dicatat) | int | `—` | min 0; boleh kosong |  |  |

**Level Expert** (11 parameter)

| Parameter | Label | Tipe | Default | Rentang / pilihan | Syarat aktif | Peringatan |
|---|---|---|---|---|---|---|
| `edge.policy` | Kebijakan edge | enum | `"shrink"` | retain · shrink · shrink_point · zero · custom |  | = retain: optimistis: edge historis dipertahankan penuh |
| `edge.s0` | Prior skeptis s0 (Sharpe tahunan) | float | `0.5` | min 0.1; maks 2.0 | `edge.policy` ∈ ['shrink', 'shrink_point'] |  |
| `edge.custom_mu` | Mean custom per blok (P&L per lot) | float | `—` | boleh kosong | `edge.policy` ∈ ['custom'] |  |
| `evt.tail_q` | Threshold EVT (tail_q) | float | `0.05` | min 0.02; maks 0.1 | `engine.mode` ∈ ['price'] |  |
| `mode_p.drift` | Drift Mode P | float | `0` | min 0 | `engine.mode` ∈ ['price'] | ≠ 0: drift tidak nol: peringatan keras (P3, P4) |
| `compute.workers` | Worker | int | `3` | min 1; maks 7 |  | ≥ 7: tidak menyisakan core untuk sistem |
| `compute.dtype` | dtype raw | enum | `"float32"` | float32 · float64 |  |  |
| `validity.max_age_market_hours` | Umur maks (jam pasar buka) | int | `168` | min 1; maks 2000 |  |  |
| `validity.max_new_data_fraction` | Fraksi data baru maks | float | `0.2` | min 0.01; maks 1.0 |  |  |
| `sizing.detect.cv_near_fixed` | Ambang CV lot 'hampir tetap' (sementara, E-15) | float | `0.05` | min 0; maks 1 |  |  |
| `sizing.detect.rho_abs` | Ambang \|Spearman\| lot vs hasil sebelumnya (sementara, E-15) | float | `0.2` | min 0.01; maks 1 |  |  |

Catatan membaca tabel: *level* menentukan kapan field tampil; *syarat* berarti field hanya aktif bila field lain bernilai tertentu (field tidak aktif diabaikan dan dilaporkan di `ignored_inactive`); *peringatan* adalah pagar lunak (tidak menghalangi run).

### 16.4 Skema parameter (`mc-params/0.3.0`)

Satu berkas; **inilah isi berkas yang dibaca server, form, dan uji** (bukan salinan terpisah). Satu parameter per baris agar mudah ditinjau lewat diff.

```json
{
  "schema_version": "mc-params/0.3.0",
  "params": [
    {"key": "symbol", "level": "basic", "type": "str", "default": null, "required": true, "pattern": "[A-Za-z0-9._#+\\-]{1,32}", "pattern_msg": "tepat satu simbol, tanpa spasi/koma (D-20)", "label": "Simbol"},
    {"key": "engine.mode", "level": "basic", "type": "enum", "choices": ["ledger", "price"], "default": "ledger", "label": "Mode simulasi"},
    {"key": "timeframe", "level": "basic", "type": "enum", "choices": ["M1", "M5", "M15", "M30", "H1", "H4", "D1"], "default": "M15", "label": "Timeframe bar"},
    {"key": "history.lookback_days", "level": "basic", "type": "int", "min": 30, "max": 3650, "default": 365, "label": "Rentang riwayat (hari)", "warn": [{"op": "lt", "value": 365, "msg": "kurang dari 1 tahun: sedikit rezim pasar"}]},
    {"key": "connector.source", "level": "basic", "type": "enum", "choices": ["mt5_api", "file_import", "recorder_ea"], "default": "mt5_api", "label": "Sumber data"},
    {"key": "account.mode", "level": "basic", "type": "enum", "choices": ["auto", "demo", "live"], "default": "auto", "label": "Mode akun", "warn": [{"op": "eq", "value": "demo", "msg": "akun demo: slippage/spread tidak realistis; report diberi flag"}]},
    {"key": "account.reference_capital", "level": "basic", "type": "float", "nullable": true, "exclusive_min": 0, "default": null, "label": "Modal referensi untuk DD%"},
    {"key": "strategy.identity_source", "level": "basic", "type": "enum", "choices": ["magic_number", "comment", "manual_group"], "default": "magic_number", "label": "Sumber identitas strategi"},
    {"key": "strategy.magics", "level": "basic", "type": "int_list", "min": 0, "default": [], "label": "Magic number (kosong = semua pada simbol ini)"},
    {"key": "strategy.version_tag", "level": "basic", "type": "str", "nullable": true, "default": null, "label": "Tag versi strategi (deskriptif)"},
    {"key": "strategy.version_from", "level": "basic", "type": "str", "nullable": true, "default": null, "pattern": "\\d{4}-\\d{2}-\\d{2}", "pattern_msg": "format YYYY-MM-DD", "label": "Pakai deal sejak tanggal (batas versi, YYYY-MM-DD)"},
    {"key": "sizing.mode", "level": "basic", "type": "enum", "choices": ["FIX_LOT", "DYNAMIC_LOT"], "default": "FIX_LOT", "label": "Mode lot"},
    {"key": "sizing.fix_lot.value", "level": "basic", "type": "float", "min": 0.01, "nullable": true, "default": null, "requires": {"key": "sizing.mode", "in": ["FIX_LOT"]}, "label": "Lot evaluasi (kosong = lot historis terdeteksi)", "warn": [{"op": "ge", "value": 10, "msg": "lot besar (>= 10): hanya peringatan, tidak ada batas atas"}]},
    {"key": "sizing.dynamic_scope", "level": "basic", "type": "enum", "choices": ["fixed_lot_counterfactual", "as_traded"], "default": "fixed_lot_counterfactual", "requires": {"key": "sizing.mode", "in": ["DYNAMIC_LOT"]}, "label": "Cakupan DYNAMIC LOT"},
    {"key": "question.x_pct", "level": "basic", "type": "float", "min": 1, "max": 90, "default": 20, "label": "Ambang drawdown X (%)"},
    {"key": "question.alpha", "level": "basic", "type": "float", "min": 0.001, "max": 0.25, "default": 0.05, "label": "Alpha"},
    {"key": "question.horizon.value", "level": "basic", "type": "int", "min": 20, "max": 1000, "default": 120, "label": "Horizon"},
    {"key": "question.horizon.unit", "level": "basic", "type": "enum", "choices": ["days", "trades"], "default": "days", "label": "Satuan horizon"},
    {"key": "simulation.generator", "level": "advanced", "type": "enum", "choices": ["time_block", "per_trade_comparison"], "default": "time_block", "label": "Generator Mode L"},
    {"key": "simulation.block_length.mode", "level": "advanced", "type": "enum", "choices": ["auto", "factor", "manual"], "default": "auto", "label": "Mode panjang blok"},
    {"key": "simulation.block_length.value", "level": "advanced", "type": "float", "min": 1, "nullable": true, "default": null, "requires": {"key": "simulation.block_length.mode", "in": ["factor", "manual"]}, "label": "Nilai panjang blok / faktor", "warn": [{"op": "le", "value": 1, "msg": "panjang blok 1 membuang dependensi (setara iid)"}]},
    {"key": "simulation.n_paths_total", "level": "advanced", "type": "int", "min": 10000, "max": 1000000, "default": 100000, "label": "Jumlah path total"},
    {"key": "simulation.outer_draws", "level": "advanced", "type": "int", "min": 50, "max": 1000, "default": 200, "label": "Outer draw B", "warn": [{"op": "lt", "value": 100, "msg": "B kecil: CI kasar"}]},
    {"key": "simulation.factor_grid", "level": "advanced", "type": "float_list", "exclusive_min": 0, "default": [0.5, 1.0, 1.5, 2.0, 3.0], "label": "Grid faktor eksposur k"},
    {"key": "simulation.bucket", "level": "advanced", "type": "enum", "choices": ["1D", "4H", "1H"], "default": "1D", "label": "Frekuensi blok", "warn": [{"op": "in", "value": ["1H", "4H"], "msg": "blok pendek memperpanjang dependensi (OI-24); estimasi floating hanya 1D"}]},
    {"key": "floating.mode", "level": "advanced", "type": "enum", "choices": ["off", "estimate_m15", "recorder"], "default": "estimate_m15", "label": "Drawdown mengambang", "warn": [{"op": "eq", "value": "off", "msg": "drawdown mengambang tidak tertangkap"}]},
    {"key": "floating.contract_size", "level": "advanced", "type": "float", "exclusive_min": 0, "nullable": true, "default": null, "label": "Contract size (kosong = dari simbol)"},
    {"key": "server_time.mode", "level": "advanced", "type": "enum", "choices": ["auto", "fixed", "zone", "ny_close_plus7"], "default": "auto", "label": "Zona waktu server"},
    {"key": "server_time.fixed_hours", "level": "advanced", "type": "float", "min": -12, "max": 14, "nullable": true, "default": null, "requires": {"key": "server_time.mode", "in": ["fixed"]}, "label": "Offset tetap (jam)"},
    {"key": "server_time.zone", "level": "advanced", "type": "str", "nullable": true, "default": null, "requires": {"key": "server_time.mode", "in": ["zone"]}, "label": "Nama zona IANA"},
    {"key": "vol_model.model", "level": "advanced", "type": "enum", "choices": ["garch", "gjr", "egarch"], "default": "garch", "requires": {"key": "engine.mode", "in": ["price"]}, "label": "Model volatilitas"},
    {"key": "vol_model.distribution", "level": "advanced", "type": "enum", "choices": ["t", "skewt", "normal"], "default": "t", "requires": {"key": "engine.mode", "in": ["price"]}, "label": "Distribusi fitting", "warn": [{"op": "eq", "value": "normal", "msg": "normal meremehkan ekor"}]},
    {"key": "pooling.enabled", "level": "advanced", "type": "bool", "default": false, "label": "Pooling antar-strategi"},
    {"key": "tags.horizon", "level": "advanced", "type": "str", "nullable": true, "default": null, "label": "Tag Horizon (deskriptif)"},
    {"key": "tags.style", "level": "advanced", "type": "str", "nullable": true, "default": null, "label": "Tag Gaya (deskriptif)"},
    {"key": "seed", "level": "advanced", "type": "int", "min": 0, "nullable": true, "default": null, "label": "Seed induk (kosong = acak, dicatat)"},
    {"key": "edge.policy", "level": "expert", "type": "enum", "choices": ["retain", "shrink", "shrink_point", "zero", "custom"], "default": "shrink", "label": "Kebijakan edge", "warn": [{"op": "eq", "value": "retain", "msg": "optimistis: edge historis dipertahankan penuh"}]},
    {"key": "edge.s0", "level": "expert", "type": "float", "min": 0.1, "max": 2.0, "default": 0.5, "requires": {"key": "edge.policy", "in": ["shrink", "shrink_point"]}, "label": "Prior skeptis s0 (Sharpe tahunan)"},
    {"key": "edge.custom_mu", "level": "expert", "type": "float", "nullable": true, "default": null, "requires": {"key": "edge.policy", "in": ["custom"]}, "label": "Mean custom per blok (P&L per lot)"},
    {"key": "evt.tail_q", "level": "expert", "type": "float", "min": 0.02, "max": 0.1, "default": 0.05, "requires": {"key": "engine.mode", "in": ["price"]}, "label": "Threshold EVT (tail_q)"},
    {"key": "mode_p.drift", "level": "expert", "type": "float", "min": 0, "default": 0, "requires": {"key": "engine.mode", "in": ["price"]}, "label": "Drift Mode P", "warn": [{"op": "ne", "value": 0, "msg": "drift tidak nol: peringatan keras (P3, P4)"}]},
    {"key": "compute.workers", "level": "expert", "type": "int", "min": 1, "max": 7, "default": 3, "label": "Worker", "warn": [{"op": "ge", "value": 7, "msg": "tidak menyisakan core untuk sistem"}]},
    {"key": "compute.dtype", "level": "expert", "type": "enum", "choices": ["float32", "float64"], "default": "float32", "label": "dtype raw"},
    {"key": "validity.max_age_market_hours", "level": "expert", "type": "int", "min": 1, "max": 2000, "default": 168, "label": "Umur maks (jam pasar buka)"},
    {"key": "validity.max_new_data_fraction", "level": "expert", "type": "float", "min": 0.01, "max": 1.0, "default": 0.2, "label": "Fraksi data baru maks"},
    {"key": "sizing.detect.cv_near_fixed", "level": "expert", "type": "float", "min": 0, "max": 1, "default": 0.05, "label": "Ambang CV lot 'hampir tetap' (sementara, E-15)"},
    {"key": "sizing.detect.rho_abs", "level": "expert", "type": "float", "min": 0.01, "max": 1, "default": 0.2, "label": "Ambang |Spearman| lot vs hasil sebelumnya (sementara, E-15)"}
  ],
  "rules": [
    {"id": "horizon_trades_requires_per_trade", "severity": "error", "if": {"key": "question.horizon.unit", "op": "eq", "value": "trades"}, "then": {"key": "simulation.generator", "op": "eq", "value": "per_trade_comparison"}, "msg": "horizon dalam 'trades' hanya untuk mode pembanding per-trade (D-10)"},
    {"id": "custom_edge_requires_value", "severity": "error", "if": {"key": "edge.policy", "op": "eq", "value": "custom"}, "then": {"key": "edge.custom_mu", "op": "notnull"}, "msg": "kebijakan edge 'custom' wajib mengisi edge.custom_mu"},
    {"id": "server_time_fixed_requires_hours", "severity": "error", "if": {"key": "server_time.mode", "op": "eq", "value": "fixed"}, "then": {"key": "server_time.fixed_hours", "op": "notnull"}, "msg": "offset tetap wajib mengisi server_time.fixed_hours"},
    {"id": "server_time_zone_requires_name", "severity": "error", "if": {"key": "server_time.mode", "op": "eq", "value": "zone"}, "then": {"key": "server_time.zone", "op": "notnull"}, "msg": "mode zona wajib mengisi server_time.zone"},
    {"id": "floating_needs_daily_bucket", "severity": "error", "if": {"key": "floating.mode", "op": "ne", "value": "off"}, "then": {"key": "simulation.bucket", "op": "eq", "value": "1D"}, "msg": "estimasi/rekaman floating hanya mendukung blok 1D di v1; pakai floating.mode = off atau bucket 1D"},
    {"id": "dynamic_as_traded_tail_unreliable", "severity": "warning", "if": {"key": "sizing.dynamic_scope", "op": "eq", "value": "as_traded"}, "then": {"key": "sizing.mode", "op": "eq", "value": "FIX_LOT"}, "msg": "DYNAMIC LOT as-traded: ekor tidak andal untuk sizing state-dependent; gerbang akan WAIT"},
    {"id": "dynamic_counterfactual_not_passable", "severity": "warning", "if": {"key": "sizing.mode", "op": "eq", "value": "DYNAMIC_LOT"}, "then": {"key": "sizing.dynamic_scope", "op": "eq", "value": "as_traded"}, "msg": "counterfactual hanya menjawab risiko sinyal, bukan risiko EA asli; report berlabel dan gerbang tidak akan PASS"},
    {"id": "reference_capital_missing", "severity": "warning", "if": {"key": "account.reference_capital", "op": "isnull"}, "msg": "modal referensi kosong: engine memakai saran otomatis; bila jendela memuat pendanaan awal akun, isi manual"}
  ]
}
```

### 16.5 Aturan lintas-field

Aturan dinyatakan sebagai data (`if` → `then`), dievaluasi server di `validate_config` (17.26). `severity: error` menghalangi run; `warning` hanya tampil dan dicatat.

**Cara membaca:** bila kondisi **Jika** terpenuhi tetapi kondisi **Maka** *tidak* terpenuhi, pesan dikeluarkan. Karena itu dua aturan DYNAMIC LOT di bawah memberi peringatan tepat pada kasus yang berbahaya (as-traded: ekor tidak andal; counterfactual: bukan risiko EA asli), dan aturan `reference_capital_missing` (tanpa bagian Maka) memberi peringatan selama modal referensi kosong.

| ID | Tingkat | Jika | Maka harus berlaku | Pesan |
|---|---|---|---|---|
| `horizon_trades_requires_per_trade` | error | `question.horizon.unit` = `"trades"` | `simulation.generator` = `"per_trade_comparison"` | horizon dalam 'trades' hanya untuk mode pembanding per-trade (D-10) |
| `custom_edge_requires_value` | error | `edge.policy` = `"custom"` | `edge.custom_mu` terisi | kebijakan edge 'custom' wajib mengisi edge.custom_mu |
| `server_time_fixed_requires_hours` | error | `server_time.mode` = `"fixed"` | `server_time.fixed_hours` terisi | offset tetap wajib mengisi server_time.fixed_hours |
| `server_time_zone_requires_name` | error | `server_time.mode` = `"zone"` | `server_time.zone` terisi | mode zona wajib mengisi server_time.zone |
| `floating_needs_daily_bucket` | error | `floating.mode` ≠ `"off"` | `simulation.bucket` = `"1D"` | estimasi/rekaman floating hanya mendukung blok 1D di v1; pakai floating.mode = off atau bucket 1D |
| `dynamic_as_traded_tail_unreliable` | warning | `sizing.dynamic_scope` = `"as_traded"` | `sizing.mode` = `"FIX_LOT"` | DYNAMIC LOT as-traded: ekor tidak andal untuk sizing state-dependent; gerbang akan WAIT |
| `dynamic_counterfactual_not_passable` | warning | `sizing.mode` = `"DYNAMIC_LOT"` | `sizing.dynamic_scope` = `"as_traded"` | counterfactual hanya menjawab risiko sinyal, bukan risiko EA asli; report berlabel dan gerbang tidak akan PASS |
| `reference_capital_missing` | warning | `account.reference_capital` kosong | — | modal referensi kosong: engine memakai saran otomatis; bila jendela memuat pendanaan awal akun, isi manual |

### 16.6 Pagar keras vs peringatan (D-27, D-20)

| Hal | Perlakuan | Alasan |
|---|---|---|
| Lot manual < 0,01 atau bukan angka | **Error** | Satu-satunya pagar keras pada lot (D-27) |
| Lot manual besar (mis. 100 lot) | Diterima; **peringatan** bila ≥ 10, bila di bawah `volume_min`/bukan kelipatan `volume_step` broker, atau bila margin tak cukup | Pemilik proyek memutuskan tanpa batas atas; peringatan menjaga kewaspadaan tanpa membatasi |
| Simbol lebih dari satu (spasi/koma) | **Error** | Satu simbol per run (D-20); pola `[A-Za-z0-9._#+\-]{1,32}` |
| Horizon `trades` tanpa mode per-trade | **Error** | D-10/D-38 |
| `edge.policy = custom` tanpa `custom_mu` | **Error** | Nilai wajib |
| `floating.mode ≠ off` dengan bucket ≠ 1D | **Error** | v1 hanya 1D (D-42) |
| `edge.policy = retain`, `drift Mode P ≠ 0`, `blok = 1`, `B < 100`, `dist = normal` | **Peringatan** | Boleh, tetapi optimistis/kasar |
| DYNAMIC LOT | **Peringatan** (counterfactual tidak PASS; as-traded ekor tidak andal) | 7.12.4 |
| Modal referensi kosong | **Peringatan** (`suggest_reference_capital`; wajib manual bila jendela memuat pendanaan awal) | 7.13 |

### 16.7 API lokal, state job, telemetry, dan journal

| Endpoint | Metode | Fungsi | Kode |
|---|---|---|---|
| `/` | GET | Halaman panel (HTML/JS vanilla) | 200 |
| `/api/schema` | GET | Skema (form dibangkitkan dari sini) | 200 |
| `/api/status` | GET | `{state, job_id}` | 200 |
| `/api/journal` | GET | Isi journal JSONL (teks) | 200 |
| `/api/events` | GET | **SSE**: event telemetry job berjalan | 200 |
| `/api/validate` | POST | Validasi penuh di server: `{ok, errors, warnings, effective, changed_from_default, ignored_inactive}` | 200 |
| `/api/jobs` | POST | Validasi lalu mulai job | **202** diterima · **422** konfigurasi tidak valid · **409** sudah ada job berjalan |

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> RUNNING: POST /api/jobs valid
    RUNNING --> DONE: job selesai
    RUNNING --> FAILED: pengecualian (dicatat, tidak disembunyikan)
    DONE --> RUNNING: job baru
    FAILED --> RUNNING: job baru
    RUNNING --> RUNNING: POST /api/jobs ditolak 409
```

**Satu job pada satu waktu** (RAM 16 GB, worker 3): permintaan kedua saat `RUNNING` ditolak 409, bukan diantrekan diam-diam.

**Event telemetry** (satu objek JSON per event SSE):

```json
{"stage": "SIMULATING", "pct": 70, "msg": "draw 140/200"}
```

Tahap yang dipancarkan skeleton: `LOADING_DATA`, `ASSEMBLING`, `SIMULATING`, `REPORTING`, lalu `DONE` atau `FAILED` (dengan `msg`).

**Journal** (`runs/journal.jsonl`, satu baris per job, ditulis juga untuk job yang gagal):

```json
{"job_id": "job-1764842160123", "config_hash": "9f3c...", "symbol": "XAUUSD", "state": "DONE", "started_utc": "2026-12-04T09:16:00+00:00", "ended_utc": "2026-12-04T09:17:42+00:00"}
```

> Nilai di atas hanya contoh bentuk. **Belum dibangun di skeleton:** endpoint pembaca report untuk menampilkan ringkasan teks (fungsi `report_text_summary` sudah ada di 17.29), lencana deteksi lot, dan pengisian ulang kelas CSS "field tidak aktif" tanpa menekan Validasi.

### 16.8 Keamanan lokal

| Ancaman | Pagar | Diuji |
|---|---|---|
| Akses dari jaringan lain | Bind **hanya** `127.0.0.1` (port 8008, mencoba 8008..8018) | ✔ |
| DNS rebinding | Header `Host` harus `127.0.0.1` atau `localhost`, selain itu 403 | ✔ |
| CSRF dari halaman web lain | `POST` wajib header kustom `X-MC-Lab: 1` (tidak dapat dikirim lintas-origin tanpa preflight); tanpa itu 403 | ✔ |
| Eksekusi perintah dari form | Server tidak menjalankan shell; field hanya dimasukkan ke konfigurasi tervalidasi | desain |
| Path traversal | Skeleton tidak melayani berkas arbitrer (hanya route di tabel 16.7) | desain |

Ini keamanan **tingkat alat riset lokal**, bukan layanan produksi; tidak ada autentikasi karena hanya pemilik mesin yang dapat menjangkaunya.

### 16.9 Pencatatan dan anti-cherry-picking (P16)

1. **Hash konfigurasi** (`config_hash` atas konfigurasi efektif, 17.14) ditulis di report dan journal.
2. **`changed_from_default`** (daftar kunci yang diubah dari default) ikut di report (`config.changed_from_default`).
3. **Run log** mencatat setiap job (termasuk yang gagal), sehingga jumlah konfigurasi yang dicoba terlihat. Banyak run dengan konfigurasi berbeda pada data sama = risiko *multiple testing* (Bagian 20); koreksi dibahas di E-16.
4. **Seed induk** selalu dicatat; kosong berarti diacak lalu dicatat, bukan disembunyikan.
5. **Ambang beku** (`config.thresholds_frozen`, hash, tanggal) tidak dapat diubah dari panel setelah dibekukan (13.3).
6. Pengubahan **level** atau pagar skema = perubahan skema (`mc-params` versi baru) lewat change-control (21.4).

### 16.10 Contoh `config.json`

Satu konfigurasi FIX LOT untuk satu EA, **divalidasi terhadap skema di atas** saat dokumen dirakit (`ok = true`, tanpa error dan tanpa peringatan). Field yang tidak ditulis memakai default skema.

```json
{
  "symbol": "XAUUSD",
  "engine": {
    "mode": "ledger"
  },
  "timeframe": "M15",
  "history": {
    "lookback_days": 365
  },
  "connector": {
    "source": "mt5_api"
  },
  "account": {
    "mode": "auto",
    "reference_capital": 10000.0
  },
  "strategy": {
    "identity_source": "magic_number",
    "magics": [
      1001
    ],
    "version_tag": "v1",
    "version_from": "2026-01-15"
  },
  "sizing": {
    "mode": "FIX_LOT",
    "fix_lot": {
      "value": 0.7
    }
  },
  "question": {
    "x_pct": 20,
    "alpha": 0.05,
    "horizon": {
      "value": 120,
      "unit": "days"
    }
  },
  "simulation": {
    "generator": "time_block",
    "block_length": {
      "mode": "auto"
    },
    "n_paths_total": 200000,
    "outer_draws": 200,
    "bucket": "1D"
  },
  "floating": {
    "mode": "estimate_m15"
  },
  "server_time": {
    "mode": "auto"
  },
  "edge": {
    "policy": "shrink",
    "s0": 0.5
  },
  "compute": {
    "workers": 3,
    "dtype": "float32"
  },
  "seed": 20261203
}
```

### 16.11 Rentang valid pagar (OI-27) 🟦

Rentang pada skema (mis. `n_paths_total` 10.000–1.000.000, `outer_draws` 50–1.000, `horizon` 20–1.000, `s0` 0,1–2,0, `workers` 1–7) adalah **usulan awal yang terkunci sebagai pagar v1**, bukan klaim bahwa rentang itu optimal. Rentang diuji di **E-16** (apakah rentang menghasilkan hasil wajar dan apakah run log menangkap pencarian konfigurasi berlebihan) dan boleh berubah lewat change-control.

---

## 17. Contoh Kode (Python dan MQL5)

> **Status uji.** Cuplikan 17.1–17.10 dan 17.13–17.27, 17.29, 17.30 dijalankan di sandbox Linux pada **data sintetis / ledger tiruan** sebagai uji kewarasan (`Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5, arch 9.0.0`). Cuplikan bernomor 17.13 ke atas (kecuali 17.28) **diambil langsung dari berkas yang diuji**, jadi isi dokumen = isi kode yang dijalankan. Yang **tidak diuji**: 17.12 (ekstraksi MT5: butuh Windows + terminal) dan 17.28 (Recorder EA MQL5: **belum pernah dikompilasi**). Ini bukan hasil riset dan belum diuji pada data pemilik proyek. Cuplikan 17.6 adalah kerangka lama (digantikan 17.17).
>
> **Tata letak modul (usulan, 18.5).** Fungsi 17.13–17.26 disimpan sebagai satu modul `mclab.core` (di sandbox: satu berkas uji). Blok di bawah menampilkan fungsi **apa adanya**; `import` ditulis di awal tiap blok agar mudah disalin. Cuplikan 17.27, 17.29, dan 17.30 adalah berkas sendiri yang `import` dari modul itu.

### 17.1 RNG reproducible dan seed anak

```python
import numpy as np

root = np.random.SeedSequence(20261130)           # seed induk (dicatat di provenance)
rngs = [np.random.default_rng(s) for s in root.spawn(4)]   # satu RNG independen per worker/draw
rng = rngs[0]
```

### 17.2 Drawdown (vectorized)

```python
def max_drawdown_pct(equity):
    """equity: (n_paths, T+1), kolom 0 = modal awal. Return: fraksi (0.2 = 20%)."""
    peak = np.maximum.accumulate(equity, axis=1)
    return (1.0 - equity / peak).max(axis=1)

def max_drawdown_abs(equity):
    """Versi aditif (mode ledger): satuan sama dengan P&L."""
    peak = np.maximum.accumulate(equity, axis=1)
    return (peak - equity).max(axis=1)
```

### 17.3 Mode L: shuffle, iid bootstrap, stationary bootstrap

```python
def stationary_bootstrap_paths(x, n_paths, length, mean_block, rng):
    n = len(x)
    p = 1.0 / mean_block
    idx = np.empty((n_paths, length), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n, n_paths)
    restart = rng.random((n_paths, length)) < p
    jumps = rng.integers(0, n, (n_paths, length))
    for t in range(1, length):
        idx[:, t] = np.where(restart[:, t], jumps[:, t], (idx[:, t - 1] + 1) % n)
    return x[idx]

def simulate_ledger(pnl, n_sims, method, rng, mean_block=8):
    n = len(pnl)
    if method == "shuffle":
        trades = rng.permuted(np.tile(pnl, (n_sims, 1)), axis=1)
    elif method == "iid":
        trades = rng.choice(pnl, size=(n_sims, n), replace=True)
    elif method == "stationary":
        trades = stationary_bootstrap_paths(pnl, n_sims, n, mean_block, rng)
    else:
        raise ValueError(method)
    return np.concatenate([np.zeros((n_sims, 1)), np.cumsum(trades, axis=1)], axis=1)

# contoh pemakaian
pnl = rng.normal(0.1, 1.0, 300)                    # ganti dengan P&L / R-multiple nyata
for m in ["shuffle", "iid", "stationary"]:
    eq = simulate_ledger(pnl, 2000, m, rng)
    dd = max_drawdown_abs(eq)
    print(m, "final mean", round(eq[:, -1].mean(), 2), "DD p95", round(np.percentile(dd, 95), 2))
```

Catatan: pada `shuffle`, total profit **selalu identik** di semua path (penjumlahan tidak peduli urutan); ia hanya memberi informasi risiko jalur.

### 17.4 Kalibrasi GARCH-t dan FHS

```python
from arch import arch_model

def calibrate_garch(ret_pct):
    """ret_pct: log return dalam PERSEN (skala ini membantu konvergensi optimizer)."""
    am = arch_model(ret_pct, mean="Constant", vol="GARCH", p=1, q=1, dist="t")
    res = am.fit(disp="off")
    z = np.asarray(res.resid) / np.asarray(res.conditional_volatility)   # residual terstandarisasi
    return res, z

def simulate_fhs(res, z_sampler, horizon, n_paths, rng):
    """Return log-return (persen), shape (n_paths, horizon).
    z_sampler(size, rng) -> residual terstandarisasi (empiris atau EVT)."""
    p = res.params
    mu, omega, alpha, beta = p["mu"], p["omega"], p["alpha[1]"], p["beta[1]"]
    last_eps = np.asarray(res.resid)[-1]
    last_s2 = np.asarray(res.conditional_volatility)[-1] ** 2
    s2 = np.full(n_paths, omega + alpha * last_eps**2 + beta * last_s2)
    out = np.empty((n_paths, horizon))
    for t in range(horizon):
        eps = np.sqrt(s2) * z_sampler(n_paths, rng)
        out[:, t] = mu + eps
        s2 = omega + alpha * eps**2 + beta * s2
    return out

# contoh (res dan z_pool dari calibrate_garch pada return nyata)
# res, z_pool = calibrate_garch(ret_pct)
# emp_sampler = lambda size, rng: rng.choice(z_pool, size=size)
# paths_pct = simulate_fhs(res, emp_sampler, horizon=252, n_paths=5000, rng=rng)
```

### 17.5 Penghalus ekor EVT (GPD) sebagai sampler

```python
from scipy.stats import genpareto

def make_evt_sampler(z, tail_q=0.05):
    """Badan: empiris. Ekor kiri & kanan: GPD (Peaks-Over-Threshold)."""
    lo, hi = np.quantile(z, [tail_q, 1 - tail_q])
    body = z[(z > lo) & (z < hi)]
    xl = lo - z[z <= lo]                  # eksedan ekor kiri (positif)
    xr = z[z >= hi] - hi                  # eksedan ekor kanan
    cl = genpareto.fit(xl, floc=0)        # (shape, loc, scale)
    cr = genpareto.fit(xr, floc=0)

    def sample(size, rng):
        u = rng.random(size)
        out = np.empty(size)
        m_lo, m_hi = u < tail_q, u > 1 - tail_q
        m_b = ~(m_lo | m_hi)
        out[m_b] = rng.choice(body, m_b.sum())
        out[m_lo] = lo - genpareto.rvs(*cl, size=m_lo.sum(), random_state=rng)
        out[m_hi] = hi + genpareto.rvs(*cr, size=m_hi.sum(), random_state=rng)
        return out

    return sample, cl, cr

# evt_sampler, cl, cr = make_evt_sampler(z_pool)
# paths_pct = simulate_fhs(res, evt_sampler, 252, 5000, rng)
```

### 17.6 Parameter uncertainty (dua tingkat) — kerangka lama, **digantikan implementasi teruji di 17.17**

```python
def run_nested(data, B, M, horizon, root_seed, refit, simulate, metric):
    """Kerangka: refit(data, rng) -> theta ; simulate(theta, M, horizon, rng) -> paths ;
    metric(paths) -> vektor metrik per path."""
    child_seeds = np.random.SeedSequence(root_seed).spawn(B)
    per_draw = []
    for b in range(B):
        rng_b = np.random.default_rng(child_seeds[b])
        theta_b = refit(data, rng_b)                    # outer: ketidakpastian parameter
        paths_b = simulate(theta_b, M, horizon, rng_b)  # inner: randomness proses
        per_draw.append(metric(paths_b))                # simpan per draw -> batch means
    return per_draw                                     # list panjang B, tiap elemen vektor M
```

### 17.7 Estimasi beserta ketidakpastiannya

```python
from scipy.stats import binom

def prob_with_ci(flags, z=1.96):
    """Probabilitas + interval Wilson (asumsi path independen; untuk nested pakai batch means)."""
    n = flags.size
    p = flags.mean()
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return p, centre - half, centre + half

def quantile_ci(x, q, conf=0.95):
    """CI persentil lewat order statistics (distribution-free)."""
    xs = np.sort(x)
    n = len(xs)
    lo = int(binom.ppf((1 - conf) / 2, n, q))
    hi = int(binom.ppf(1 - (1 - conf) / 2, n, q))
    return xs[max(lo - 1, 0)], xs[min(hi, n - 1)]
```

### 17.8 Uji Kupiec (proportion of failures)

```python
from scipy.stats import chi2

def kupiec_pof(n_exceed, n_obs, p):
    """H0: laju pelanggaran sebenarnya = p. Return (LR, p-value)."""
    x, n = n_exceed, n_obs
    phat = x / n
    ll0 = (n - x) * np.log(1 - p) + x * np.log(p)
    ll1 = 0.0
    if x > 0:
        ll1 += x * np.log(phat)
    if x < n:
        ll1 += (n - x) * np.log(1 - phat)
    lr = -2 * (ll0 - ll1)
    return lr, chi2.sf(lr, 1)
```

### 17.9 Direction-blind (label-swap) test

> *Catatan v1.1.0:* uji ini memeriksa bahwa **generator Mode P tidak menyelundupkan informasi arah** (baseline bersih). Ia bukan pernyataan bahwa arah mustahil diprediksi; klaim arah dinilai oleh Mode F (Addendum A01).

```python
def first_hit(mask):
    any_ = mask.any(axis=1)
    return np.where(any_, mask.argmax(axis=1), mask.shape[1])

def p_tp_before_sl(logret, tp, sl, side):
    """side = +1 (long) atau -1 (short). Seri dianggap SL (konservatif).
    Catatan: path yang tidak menyentuh keduanya (timeout) tidak dihitung sebagai TP."""
    cum = np.cumsum(logret * side, axis=1)
    t_tp, t_sl = first_hit(cum >= tp), first_hit(cum <= -sl)
    return (t_tp < t_sl).mean()

zero_drift = rng.standard_normal((100_000, 500)) * 0.001
p_long = p_tp_before_sl(zero_drift, 0.02, 0.01, +1)
p_short = p_tp_before_sl(zero_drift, 0.02, 0.01, -1)
# harapan: p_long ≈ p_short (selisih dalam SE Monte Carlo). Rumus tertutup 0.01/0.03 ≈ 0.333
# berlaku untuk horizon tak terbatas; pada horizon 500 langkah sebagian path timeout.
```

### 17.10 Known-Truth Lab: apakah kalibrasi menemukan kembali kebenaran?

```python
def gen_garch_t(n, mu, omega, alpha, beta, nu, rng, burn=500):
    """Data sintetis GARCH(1,1)-t dengan parameter yang DIKETAHUI (dalam persen)."""
    total = n + burn
    z = rng.standard_t(nu, total) / np.sqrt(nu / (nu - 2))   # varians satuan
    r = np.empty(total)
    s2 = omega / (1 - alpha - beta)
    for t in range(total):
        eps = np.sqrt(s2) * z[t]
        r[t] = mu + eps
        s2 = omega + alpha * eps**2 + beta * s2
    return r[burn:]

TRUE = dict(mu=0.02, omega=0.02, alpha=0.08, beta=0.90, nu=6.0)
recovered = []
for _ in range(5):
    r = gen_garch_t(3000, rng=rng, **TRUE)
    rs, _ = calibrate_garch(r)
    recovered.append([rs.params["alpha[1]"], rs.params["beta[1]"], rs.params["nu"]])
print("rata-rata alpha/beta/nu hasil kalibrasi:", np.mean(recovered, axis=0).round(3))
```

> **Observasi awal dari uji sanity di sandbox (bukan kesimpulan riset):** pada data sintetis, α dan β ter-recover dekat dengan nilai sebenarnya, sedangkan ν (indeks ekor) paling noisy — satu fit pada 4.000 titik memberi ν ≈ 5,0 vs kebenaran 6,0, sementara rata-rata 5 replikasi ≈ 6,5. Ini selaras dengan peringatan bahwa parameter ekor sulit diestimasi, dan menjadi alasan H3 dan H4 dikalibrasi dengan hati-hati.


### 17.11 Catatan untuk logika stateful (Numba)

Bila aturan sistem di Mode P bergantung pada state sebelumnya (entry/exit berlapis), loop per langkah tidak bisa di-vectorize. Opsi: tulis ulang secara vectorized, atau JIT-compile dengan **Numba** (`@njit`, `prange` untuk paralel antar-path). Pada titik itu kecepatan ditentukan oleh kompleksitas logika, bukan jumlah path. (Tidak diuji di dokumen ini; masuk benchmark E-12.)

### 17.12 Ekstraksi dari MT5 (konektor E2 `mt5_api`) — **tidak diuji**

Butuh Windows + terminal MT5 + paket `MetaTrader5`. Nama kolom mengikuti dokumentasi `history_deals_get`; **belum diverifikasi pada terminal nyata** (E-15). Konektor **hanya membaca** (D-36): tidak ada `order_send`, tidak ada koneksi ke EA.

```python
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timezone

if not mt5.initialize():
    raise RuntimeError(f"initialize gagal: {mt5.last_error()}")

raw = mt5.history_deals_get(datetime(2025, 12, 1), datetime(2026, 12, 3))
if raw is None or len(raw) == 0:
    raise RuntimeError("riwayat kosong / tidak dimuat terminal")   # cek rentang riwayat broker
deals = pd.DataFrame(list(raw), columns=raw[0]._asdict().keys())
deals["time"] = pd.to_datetime(deals["time"], unit="s")            # WAKTU SERVER broker, bukan UTC murni (7.14)

rates = mt5.copy_rates_range("XAUUSD", mt5.TIMEFRAME_M15,
                             datetime(2025, 12, 1), datetime(2026, 12, 3))
bars = pd.DataFrame(rates)
bars["time"] = pd.to_datetime(bars["time"], unit="s")

# --- E2 -> E1: AccountInfo, SymbolSpec, ServerClock (7.17) ---
ai = mt5.account_info()
account = {"mode": {0: "demo", 1: "contest", 2: "live"}.get(ai.trade_mode, "unknown"),
           "currency": ai.currency, "leverage": ai.leverage, "balance": ai.balance}
si = mt5.symbol_info("XAUUSD")
spec = {"contract_size": si.trade_contract_size, "volume_min": si.volume_min,
        "volume_step": si.volume_step, "volume_max": si.volume_max, "digits": si.digits}
tick = mt5.symbol_info_tick("XAUUSD")            # tick.time = waktu SERVER (epoch); panggil saat pasar buka
server_clock = {"server_tick_epoch": tick.time,
                "utc_epoch": datetime.now(timezone.utc).timestamp()}
mt5.shutdown()
```

Hal yang harus dibuktikan di E-15 sebelum kode ini dipercaya: nama dan tipe kolom, nilai `trade_mode`, kelengkapan riwayat (broker bisa memotong), apakah `tick.time` memang waktu server pada broker itu, dan keberadaan deal tipe balance.

### 17.13 Perakitan ledger, diagnostik tumpang tindih, dan bucket waktu

Diuji pada ledger tiruan (240 posisi, 2 magic, hedging, deposit, posisi masih terbuka, posisi tanpa deal masuk): jumlah posisi/hitungan perakitan sesuai, total P&L posisi = total P&L deal terkait, dan total P&L bucket = total P&L posisi (selisih < 1e-9). Versi ini menambah `open_price` (untuk estimasi floating, 17.25) dan `value_col` pada `bucket_pnl` (untuk memilih `net_pnl` as-traded atau `pnl_per_lot`).

```python
import numpy as np
import pandas as pd

def assemble_positions(deals):
    """deals: DataFrame deal MT5 (kolom: time, type, entry, magic, position_id, volume, price,
    commission, swap, profit, fee, symbol, comment). Satu baris hasil = satu POSISI."""
    d = deals[(deals["symbol"] != "") & deals["entry"].isin([0, 1, 2, 3])].copy()
    d["net"] = d["profit"] + d["commission"] + d["swap"] + d["fee"]
    d = d.sort_values("time")
    g = d.groupby("position_id")
    entry = d[d["entry"] == 0].groupby("position_id").first()      # comment/magic dari deal MASUK
    closed = d[d["entry"].isin([1, 2, 3])].groupby("position_id")["time"].max()
    pos = pd.DataFrame({
        "open_time": entry["time"], "side": entry["type"], "volume": entry["volume"],
        "open_price": entry["price"], "magic": entry["magic"], "symbol": entry["symbol"],
        "comment": entry["comment"],
    })
    pos["close_time"] = closed
    pos["net_pnl"] = g["net"].sum()
    counts = {
        "positions_closed": int(pos["close_time"].notna().sum()),
        "positions_still_open": int(pos["close_time"].isna().sum()),
        "positions_dropped_no_entry_in_window": int(len(set(d["position_id"]) - set(entry.index))),
    }
    pos = pos.dropna(subset=["close_time"])
    pos["pnl_per_lot"] = pos["net_pnl"] / pos["volume"]
    return pos.reset_index(), counts


def overlap_diagnostics(pos):
    """Seberapa sering posisi tumpang tindih / saling hedge (hedging account)."""
    buy, sell = (pos["side"] == 0).astype(int), (pos["side"] == 1).astype(int)
    ev = pd.concat([
        pd.DataFrame({"t": pos["open_time"], "dn": 1, "dl": buy, "ds": sell}),
        pd.DataFrame({"t": pos["close_time"], "dn": -1, "dl": -buy, "ds": -sell}),
    ]).sort_values(["t", "dn"]).reset_index(drop=True)
    for c in ("dn", "dl", "ds"):
        ev[c] = ev[c].cumsum()
    dur = ev["t"].shift(-1).sub(ev["t"]).dt.total_seconds().fillna(0.0)
    active = dur[ev["dn"] >= 1].sum()
    if active == 0:
        return {"avg_concurrent_positions": 0.0, "pct_active_time_multi_position": 0.0,
                "hedge_fraction_of_active_time": 0.0}
    return {
        "avg_concurrent_positions": float((ev["dn"] * dur).sum() / active),
        "pct_active_time_multi_position": float(dur[ev["dn"] > 1].sum() / active),
        "hedge_fraction_of_active_time": float(dur[(ev["dl"] > 0) & (ev["ds"] > 0)].sum() / active),
    }


def bucket_pnl(pos, freq="1D", value_col="net_pnl"):
    """Agregasi P&L TERREALISASI per blok waktu (berdasarkan waktu close).
    value_col: "net_pnl" (mata uang akun, as-traded) atau "pnl_per_lot" (dinormalisasi per 1,0 lot).
    Close di Sabtu/Minggu digeser ke Senin supaya total P&L tidak hilang.
    Hari kerja tanpa aktivitas = bucket 0 (frekuensi trading adalah bagian dari prosesnya)."""
    t = pos["close_time"]
    shift_days = pd.Series(np.where(t.dt.dayofweek == 5, 2, np.where(t.dt.dayofweek == 6, 1, 0)),
                           index=t.index)
    t = t + pd.to_timedelta(shift_days, unit="D")
    s = pd.Series(pos[value_col].to_numpy(), index=pd.DatetimeIndex(t)).sort_index().resample(freq).sum()
    return s[s.index.dayofweek < 5]
```

### 17.14 Gate kecukupan, homogenitas, dan hash konfigurasi

```python
import hashlib
import json
from scipy.stats import ks_2samp

def sufficiency_tier(n_positions, n_buckets, thr):
    """-> 'REJECT' | 'LOW_CONFIDENCE' | 'NORMAL' | 'UNCALIBRATED'.
    thr = {'reject_below': {'positions': .., 'buckets': ..}, 'normal_from': {...}} atau None.
    Ambang BELUM dikalibrasi (OI-19 / eksperimen E-10); angka apa pun di sini sementara."""
    if thr is None:
        return "UNCALIBRATED"
    if n_positions < thr["reject_below"]["positions"] or n_buckets < thr["reject_below"]["buckets"]:
        return "REJECT"
    if n_positions < thr["normal_from"]["positions"] or n_buckets < thr["normal_from"]["buckets"]:
        return "LOW_CONFIDENCE"
    return "NORMAL"


def homogeneity_diagnostics(groups, p_warn=0.01):
    """groups: {strategy_id: array P&L per lot}. Hanya PERINGATAN, bukan larangan pooling."""
    ids = list(groups)
    pairs = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            ks = ks_2samp(groups[ids[i]], groups[ids[j]])
            pairs.append({"a": ids[i], "b": ids[j],
                          "ks_stat": float(ks.statistic), "p_value": float(ks.pvalue)})
    return {"pairs": pairs, "warning": any(p["p_value"] < p_warn for p in pairs), "p_warn": p_warn}


def config_hash(cfg):
    """Hash konfigurasi run (kunci diurutkan) untuk jejak audit semua setelan GUI."""
    blob = json.dumps(cfg, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
```

### 17.15 Panjang blok otomatis dan sensitivitas

```python
import numpy as np
from arch.bootstrap import optimal_block_length

def auto_block_length(x):
    """Panjang blok rata-rata otomatis (Politis-White, varian stationary bootstrap)."""
    obl = optimal_block_length(np.asarray(x))
    return max(1.0, float(obl["stationary"].iloc[0]))


def block_length_sensitivity(x, factors=(0.5, 1.0, 2.0)):
    """Uji sensitivitas: jalankan ulang analisis di tiap panjang blok ini."""
    b = auto_block_length(x)
    return {f: max(1.0, b * f) for f in factors}
```

### 17.16 Exposure analysis: P(DD > X%) vs k dan solve `k*`

Memakai `max_drawdown_pct` (17.2), `stationary_bootstrap_paths` (17.3), dan `prob_with_ci` (17.7). `solve_exposure_limit` mengembalikan `{k_star, status}` dengan status `OK`, `CAPPED_AT_K_HI`, atau `INFEASIBLE_AT_K_LO`.

```python
def simulate_cum_pnl(bucket_values, n_paths, horizon, mean_block, rng):
    """Block bootstrap pada aliran P&L per blok waktu. Return kumulatif (n_paths, horizon+1), kolom 0 = 0."""
    sims = stationary_bootstrap_paths(np.asarray(bucket_values, float), n_paths, horizon, mean_block, rng)
    return np.concatenate([np.zeros((n_paths, 1)), np.cumsum(sims, axis=1)], axis=1)


def exposure_curve(cum, capital, factors, x_pct):
    """P(max drawdown > x%) untuk tiap faktor eksposur k (kelipatan ukuran historis). cum dipakai ulang
    di semua k (common random numbers) -> kurva monoton dan perbandingan antar-k adil."""
    out = {}
    for k in factors:
        flags = max_drawdown_pct(capital + k * cum) > x_pct / 100.0
        p, lo, hi = prob_with_ci(flags)
        out[float(k)] = {"p": float(p), "ci95": [float(lo), float(hi)]}
    return out


def solve_exposure_limit(cum, capital, x_pct, alpha, k_lo=1e-3, k_hi=64.0, iters=40):
    """k terbesar dengan BATAS ATAS CI95 dari P(DD > x%) <= alpha (konservatif). Bisection di skala log."""
    def upper(k):
        return prob_with_ci(max_drawdown_pct(capital + k * cum) > x_pct / 100.0)[2]
    if upper(k_lo) > alpha:
        return {"k_star": 0.0, "status": "INFEASIBLE_AT_K_LO"}
    if upper(k_hi) <= alpha:
        return {"k_star": float(k_hi), "status": "CAPPED_AT_K_HI"}
    lo, hi = k_lo, k_hi
    for _ in range(iters):
        mid = float(np.sqrt(lo * hi))
        if upper(mid) <= alpha:
            lo = mid
        else:
            hi = mid
    return {"k_star": float(lo), "status": "OK"}

# contoh pemakaian
rng = np.random.default_rng(20261201)
pos, counts = assemble_positions(deals)                 # deals dari 17.12
vals = bucket_pnl(pos).to_numpy()
bl = auto_block_length(vals)
cum = simulate_cum_pnl(vals, 100_000, 120, bl, rng)     # 120 blok = 120 hari kerja
curve = exposure_curve(cum, 10_000.0, [0.5, 1.0, 1.5, 2.0, 3.0], x_pct=20)
k_star = {a: solve_exposure_limit(cum, 10_000.0, 20, a) for a in (0.01, 0.05, 0.10)}
```

Hasil uji di ledger tiruan: kurva `P(DD>x)` monoton naik terhadap k; `k*` yang dikembalikan memenuhi `batas atas CI <= α` dan 15% di atasnya melanggar. (Angka ledger tiruan tidak bermakna dan tidak dicantumkan.) **Catatan:** pada `bucket_pnl(pos)` default, satuan `k` = kelipatan lot historis (as-traded). Untuk `k` = ukuran lot lihat 17.22.

### 17.17 Nested loop paralel (multiprocessing) dan CI batch means

Mode L: outer draw = replikasi bootstrap dari dataset; inner = path dari replikasi itu. Diuji: hasil **identik** untuk 2 dan 3 worker pada seed yang sama (di Linux; perilaku `spawn` Windows **belum diuji**, E-21).

```python
from concurrent.futures import ProcessPoolExecutor
import numpy as np

def draw_task(args):
    """Satu outer draw (Mode L): replikasi dataset (ketidakpastian 'parameter' = distribusi empirisnya
    sendiri), lalu inner paths dari replikasi itu."""
    seed_seq, x, M, horizon, mean_block, dd_thr = args
    rng = np.random.default_rng(seed_seq)
    replicate = stationary_bootstrap_paths(x, 1, len(x), mean_block, rng)[0]
    paths = stationary_bootstrap_paths(replicate, M, horizon, mean_block, rng)
    eq = np.concatenate([np.zeros((M, 1)), np.cumsum(paths, axis=1)], axis=1)
    return float((max_drawdown_abs(eq) > dd_thr).mean())


def run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, root_seed, workers=3):
    """Wajib dipanggil dari dalam `if __name__ == "__main__":` (Windows memakai spawn)."""
    seeds = np.random.SeedSequence(root_seed).spawn(B)
    tasks = [(s, x, M, horizon, mean_block, dd_thr) for s in seeds]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return np.array(list(ex.map(draw_task, tasks, chunksize=1)))


def batch_means_ci(per_draw, z=1.96):
    """CI di level outer draw (path dalam satu draw berkorelasi, jadi jangan dianggap independen)."""
    m = per_draw.mean()
    se = per_draw.std(ddof=1) / np.sqrt(len(per_draw))
    return float(m), float(m - z * se), float(m + z * se)

if __name__ == "__main__":                 # WAJIB di Windows (spawn)
    per_draw = run_nested_parallel(vals, B=200, M=1000, horizon=120,
                                   mean_block=bl, dd_thr=1500.0,
                                   root_seed=20261201, workers=3)
    print(batch_means_ci(per_draw))
```

### 17.18 Kontes model volatilitas (Mode P) dan FHS lewat `arch`

```python
from arch import arch_model

VOL_SPECS = {
    "garch": dict(vol="GARCH", p=1, o=0, q=1),      # default baseline
    "gjr": dict(vol="GARCH", p=1, o=1, q=1),        # GJR-GARCH (asimetri)
    "egarch": dict(vol="EGARCH", p=1, o=1, q=1),    # EGARCH
}


def fit_vol_model(ret_pct, model="garch", dist="t"):
    """dist: 't' (default) | 'skewt' | 'normal'. ret_pct: log return dalam PERSEN."""
    am = arch_model(ret_pct, mean="Constant", dist=dist, **VOL_SPECS[model])
    return am.fit(disp="off")


def fhs_paths_arch(res, horizon, n_paths, seed):
    """FHS lewat arch: bootstrap residual terstandarisasi. Return (n_paths, horizon), persen."""
    f = res.forecast(horizon=horizon, method="bootstrap", simulations=n_paths,
                     random_state=np.random.RandomState(seed))
    return f.simulations.values[-1]

# contoh kontes (ret_pct = log return dalam PERSEN)
# for m in ("garch", "gjr", "egarch"):
#     res = fit_vol_model(ret_pct, m, "t")
#     paths = fhs_paths_arch(res, horizon=60, n_paths=2000, seed=5)
#     # JANGAN memilih pemenang dari res.aic saja: nilai dengan coverage out-of-sample (V3).
```

Uji: ketiga model dan opsi `skewt` ter-fit dan menghasilkan path berhingga berbentuk (n_paths, horizon) pada data sintetis GARCH-t. Tidak ada kesimpulan tentang model mana yang lebih baik; itu tugas validasi.

### 17.19 Penulis report JSON (multi-baris)

```python
import json
import numpy as np
import pandas as pd

def to_jsonable(o):
    if isinstance(o, dict):
        return {str(k): to_jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return to_jsonable(o.tolist())
    if isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, float) and not np.isfinite(o):
        return None
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%dT%H:%M:%SZ")
    return o


def write_report(report, path):
    """JSON multi-baris (indent=2) agar mudah diaudit manusia; NaN/Inf -> null."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(report), f, indent=2, ensure_ascii=False, allow_nan=False)
```

Diuji: tipe NumPy/pandas terserialisasi, NaN → `null`, `allow_nan=False` menjaga JSON valid.

### 17.20 Diagnostik sizing per magic dan klasifikasi (7.12)

`sizing_diagnostics(pos)` menerima `PositionLedger` (17.13) dan mengembalikan per magic: `distinct_lots`, `lot_cv`, korelasi Spearman antara lot dan hasil posisi **terakhir yang sudah ditutup**, rasio lot setelah rugi vs setelah untung, serta `classification`. Satu-satunya klasifikasi keras ialah **lot identik di semua posisi = `FIX_LOT`**; ambang lain (`SIZING_THR`) bersifat **sementara** 🟦 dan ditetapkan dari data nyata di E-15/E-18. Sampel kecil (< 30 posisi) menghasilkan `state_dependent = None` ("tak dapat ditentukan"), bukan `false`.

```python
import numpy as np
from scipy.stats import spearmanr

SIZING_THR = {"cv_near_fixed": 0.05, "rho_abs": 0.20, "rho_p": 0.01,
              "ratio_after_loss": 1.25, "min_positions": 30}


def classify_sizing(d, thr=SIZING_THR):
    """Satu-satunya klasifikasi keras: lot identik di semua posisi (FIX_LOT). Selebihnya memakai ambang sementara."""
    if d["distinct_lots"] == 1:
        return {"detected_mode": "FIX_LOT", "state_dependent": False, "direction": None}
    mode = "NEAR_FIXED" if d["lot_cv"] < thr["cv_near_fixed"] else "DYNAMIC_LOT"
    rho, p, ratio = d["spearman_lot_vs_prev_result"], d["spearman_p_value"], d["after_loss_vs_after_win_lot_ratio"]
    if d["n_positions"] < thr["min_positions"] or (rho is None and ratio is None):
        return {"detected_mode": mode, "state_dependent": None, "direction": None}   # tak dapat ditentukan
    by_rho = rho is not None and abs(rho) >= thr["rho_abs"] and p is not None and p < thr["rho_p"]
    by_ratio = ratio is not None and (ratio >= thr["ratio_after_loss"] or ratio <= 1.0 / thr["ratio_after_loss"])
    flag = bool(by_rho or by_ratio)
    direction = None
    if flag:
        up_after_loss = (rho is not None and rho < 0) if by_rho else (ratio is not None and ratio > 1.0)
        direction = "up_after_loss" if up_after_loss else "up_after_win"
    return {"detected_mode": mode, "state_dependent": flag, "direction": direction}


def sizing_diagnostics(pos, thr=SIZING_THR):
    """Per magic: apakah lot tetap, dan apakah lot bergantung pada hasil sebelumnya?
    'Hasil sebelumnya' = P&L posisi terakhir yang sudah ditutup (close <= waktu buka) pada magic yang sama.
    Basket yang ditutup serentak: urutan antar-posisi pada detik yang sama tak terdefinisi (keterbatasan)."""
    out = {}
    for magic, g in pos.groupby("magic"):
        g = g.sort_values("open_time")
        lots = g["volume"].to_numpy(float)
        d = {"n_positions": int(len(g)),
             "distinct_lots": int(np.unique(np.round(lots, 8)).size),
             "lot_min": float(lots.min()), "lot_median": float(np.median(lots)), "lot_max": float(lots.max()),
             "lot_cv": float(lots.std() / lots.mean())}
        by_close = g.sort_values("close_time")
        ct, cp, cid = by_close["close_time"].to_numpy(), by_close["net_pnl"].to_numpy(float), by_close["position_id"].to_numpy()
        idx = np.searchsorted(ct, g["open_time"].to_numpy(), side="right") - 1
        safe = np.clip(idx, 0, None)
        idx = np.where((idx >= 0) & (cid[safe] == g["position_id"].to_numpy()), idx - 1, idx)   # bukan dirinya sendiri
        prev = np.where(idx >= 0, cp[np.clip(idx, 0, None)], np.nan)
        ok = ~np.isnan(prev)
        rho = p = ratio = None
        if ok.sum() >= 10 and d["distinct_lots"] > 1:
            r = spearmanr(lots[ok], prev[ok])
            rho, p = float(r.statistic), float(r.pvalue)
        loss, win = ok & (prev < 0), ok & (prev > 0)
        if loss.sum() >= 5 and win.sum() >= 5:
            ratio = float(np.median(lots[loss]) / np.median(lots[win]))
        d.update(spearman_lot_vs_prev_result=rho, spearman_p_value=p, after_loss_vs_after_win_lot_ratio=ratio)
        d["classification"] = classify_sizing(d, thr)
        out[int(magic)] = d
    return out


def sizing_mismatch(declared, detected_mode, state_dependent):
    """Peringatan bila deklarasi pengguna bertentangan dengan data. Hanya peringatan, tidak pernah menolak."""
    w = []
    if declared == "FIX_LOT" and detected_mode == "DYNAMIC_LOT":
        w.append("declared_fix_lot_but_data_shows_dynamic_lot")
    if declared == "FIX_LOT" and state_dependent:
        w.append("declared_fix_lot_but_lot_depends_on_previous_result")
    if declared == "DYNAMIC_LOT" and detected_mode == "FIX_LOT":
        w.append("declared_dynamic_lot_but_data_shows_fix_lot")
    return w

# contoh pemakaian
sd = sizing_diagnostics(pos)                          # pos dari assemble_positions (17.13)
for magic, d in sd.items():
    warn = sizing_mismatch("FIX_LOT", d["classification"]["detected_mode"],
                           d["classification"]["state_dependent"])
```

Diuji dengan tiga fixture sintetis: lot tetap → `FIX_LOT`; lot acak independen dari hasil → `DYNAMIC_LOT` dengan `state_dependent = false`; martingale (lot naik setelah rugi) → `DYNAMIC_LOT`, `state_dependent = true`, arah `up_after_loss`; dan sampel kecil → `None`. **Keterbatasan:** basket yang ditutup serentak membuat urutan antar-posisi pada detik yang sama tak terdefinisi.

### 17.21 Kebijakan edge, statistik shrinkage, dan `k*` per kebijakan (10.4)

```python
import numpy as np

EDGE_POLICIES = ("retain", "shrink", "shrink_point", "zero", "custom")


def edge_stats(x, mean_block, rng, s0=0.5, n_boot=400, periods_per_year=252):
    """Statistik shrinkage satu arah. x: P&L per blok waktu. s0 = prior skeptis (skala Sharpe tahunan)."""
    x = np.asarray(x, float)
    mu_hat, sigma = float(x.mean()), float(x.std(ddof=1))
    reps = stationary_bootstrap_paths(x, n_boot, len(x), mean_block, rng).mean(axis=1)
    se = float(reps.std(ddof=1))
    tau = s0 * sigma / np.sqrt(periods_per_year)
    denom = tau**2 + se**2
    lam = float(tau**2 / denom) if denom > 0 else 0.0
    mu_shrunk = min(lam * mu_hat, mu_hat)                  # hanya boleh MENURUNKAN nilai pusat
    return {"mu_hat": mu_hat, "sigma": sigma, "se": se, "tau": float(tau), "lambda": lam,
            "mu_shrunk": float(mu_shrunk), "post_sd": float(np.sqrt(lam) * se), "s0": s0}


def edge_target_mean(st, policy, custom_mu=None):
    mu_hat = st["mu_hat"]
    if policy == "retain":
        return mu_hat
    if policy in ("shrink", "shrink_point"):
        return st["mu_shrunk"]
    if policy == "zero":                                   # hilangkan edge POSITIF; edge negatif tidak dinaikkan
        return min(mu_hat, 0.0)
    if policy == "custom":
        return float(custom_mu)
    raise ValueError(policy)


def apply_edge_policy(cum, st, policy, rng=None, custom_mu=None, points_per_bucket=1):
    """Geser kumulatif P&L: cum + delta * t. Drift per blok = mean target; 'shrink' juga menarik drift
    per-path dari posterior N(mu_shrunk, post_sd^2) (ketidakpastian edge ikut disimulasikan)."""
    if policy == "retain":
        return cum
    t = np.arange(cum.shape[1]) / points_per_bucket
    target = edge_target_mean(st, policy, custom_mu)
    if policy == "shrink":
        if rng is None:
            raise ValueError("policy 'shrink' butuh rng")
        delta = rng.normal(target, st["post_sd"], size=(cum.shape[0], 1)) - st["mu_hat"]
    else:
        delta = target - st["mu_hat"]
    return cum + delta * t


def exposure_limits_by_policy(cum, capital, x_pct, alpha, st, seed,
                              policies=("retain", "shrink", "shrink_point", "zero"), points_per_bucket=1):
    """k* untuk tiap kebijakan edge pada kumpulan path yang SAMA (common random numbers)."""
    out = {}
    for pol in policies:
        shifted = apply_edge_policy(cum, st, pol, np.random.default_rng(seed), points_per_bucket=points_per_bucket)
        out[pol] = solve_exposure_limit(shifted, capital, x_pct, alpha)
    return out


def edge_dependence(k_live, ks):
    """ks = {'zero':..., 'shrink_point':..., 'retain':...} (k* pada alpha yang sama). Memakai varian TITIK karena
    hanya varian titik yang dijamin terurut zero <= shrink_point <= retain; varian 'shrink' (draw posterior) tidak."""
    if k_live <= ks["zero"]:
        return "NONE"                      # aman bahkan tanpa mengandalkan edge
    if k_live <= ks["shrink_point"]:
        return "PARTIAL"                   # aman hanya bila sebagian edge bertahan
    if k_live <= ks["retain"]:
        return "RETAIN_ONLY"               # aman hanya bila edge historis bertahan penuh
    return "EXCEEDS_ALL"

# contoh pemakaian (P&L per lot per hari; k = ukuran lot)
rng = np.random.default_rng(3)
x = rng.normal(30.0, 300.0, 250)                       # 250 hari, mean positif kecil
bl = max(auto_block_length(x), 1.0)
st = edge_stats(x, bl, rng, s0=0.5)                    # mu_hat, se, lambda, mu_shrunk, post_sd
cum = simulate_cum_pnl(x, 20_000, 120, bl, rng)
ks = exposure_limits_by_policy(cum, 10_000.0, 20, 0.05, st, seed=11)
dep = edge_dependence(0.4, {p: ks[p]["k_star"] for p in ("zero", "shrink_point", "retain")})
# keluaran sandbox (data sintetis, seed 3; angka tidak bermakna): mu_hat = 32,4 · lambda = 0,21
#   k*: zero 0,296 <= shrink_point 0,326 <= retain 0,478 ; shrink (draw) 0,315 ; edge_dependence(0,4) = RETAIN_ONLY
```

Diuji: (a) perpindahan drift `cum + δ·t` **monoton pathwise** (menurunkan drift menaikkan drawdown di setiap path; tiga pasangan drift, 40.000 path); (b) `k*_zero ≤ k*_shrink_point ≤ k*_retain` pada 14 dataset sintetis; (c) bila `μ̂ ≤ 0`, semua varian titik **identik**; (d) `shrink` (dengan draw) **tidak** dijamin terurut terhadap `zero` (6 dari 14 dataset lebih kecil; 10.4) dan itu **dilaporkan**, bukan disembunyikan.

### 17.22 Konversi lot ↔ `k` dan validasi lot manual (D-27, D-28)

```python
import numpy as np

LOT_MIN = 0.01


def floor_to_step(x, step=0.01):
    return round(float(np.floor(x / step + 1e-9)) * step, 8)


def k_to_lot(k_star, reference_lot=1.0, step=0.01):
    """lot* = floor_to_step(k* x reference_lot). Pada data yang dinormalisasi per lot, reference_lot = 1,0."""
    return floor_to_step(k_star * reference_lot, step)


def lot_to_k(lot, reference_lot=1.0):
    return float(lot) / float(reference_lot)


def validate_lot(lot, spec=None, large_lot_warn=10.0):
    """Minimum 0,01 (error keras); selain itu hanya PERINGATAN. spec (opsional, dari broker/akun):
    volume_min, volume_step, volume_max, margin_per_lot, free_margin."""
    try:
        v = float(lot)
    except (TypeError, ValueError):
        return {"ok": False, "lot": None, "errors": ["lot_not_a_number"], "warnings": []}
    if not np.isfinite(v):
        return {"ok": False, "lot": None, "errors": ["lot_not_finite"], "warnings": []}
    if v < LOT_MIN:
        return {"ok": False, "lot": v, "errors": ["lot_below_minimum_0.01"], "warnings": []}
    spec, w = spec or {}, []
    step = spec.get("volume_step", 0.01)
    if abs(v / step - round(v / step)) > 1e-6:
        w.append("lot_not_multiple_of_step")
    if v >= large_lot_warn:
        w.append("large_lot")
    if "volume_min" in spec and v < spec["volume_min"] - 1e-12:
        w.append("below_broker_volume_min")
    if "volume_max" in spec and v > spec["volume_max"] + 1e-12:
        w.append("above_broker_volume_max")
    if "margin_per_lot" in spec and "free_margin" in spec and v * spec["margin_per_lot"] > spec["free_margin"]:
        w.append("margin_insufficient_for_lot")
    return {"ok": True, "lot": v, "errors": [], "warnings": w}

# contoh pemakaian
k_to_lot(0.83)                                         # 0.83 lot (reference_lot = 1.0, data per lot)
k_to_lot(1.7, reference_lot=0.1)                       # 0.17 lot (as-traded, lot historis median 0,1)
validate_lot(100)                                      # ok, peringatan 'large_lot' (tanpa batas atas)
validate_lot(0.005)                                    # tidak ok: lot_below_minimum_0.01
```

Diuji: `0,009` ditolak; `0,01` dan `100` diterima; `100` memberi peringatan `large_lot` tetapi tidak error; peringatan broker (`volume_step`, `volume_min`, `volume_max`, margin) tidak pernah menjadi error; `NaN`, teks, dan `None` ditolak.

### 17.23 Operasi balance dan modal referensi (7.13)

```python
import numpy as np

def balance_operations(deals):
    """Ringkas deposit/withdrawal (DEAL_TYPE_BALANCE = 2). Semuanya DIKELUARKAN dari P&L."""
    b = deals[deals["type"] == 2]
    dep, wd = b[b["profit"] > 0], b[b["profit"] < 0]
    return {"n_deposits": int(len(dep)), "total_deposits": float(dep["profit"].sum()),
            "n_withdrawals": int(len(wd)), "total_withdrawals": float(-wd["profit"].sum()),
            "excluded_from_pnl": True}


def suggest_reference_capital(balance_now, deals):
    """Saran modal referensi = saldo sekarang dikurangi semua mutasi dalam jendela (trading + balance).
    Bila jendela memuat pendanaan awal akun, hasilnya <= 0 -> tidak ada saran; pengguna wajib mengisi manual."""
    moved = float(deals[["profit", "commission", "swap", "fee"]].sum().sum())
    cap = float(balance_now) - moved
    if cap <= 0:
        return {"value": None, "reason": "window_includes_account_funding_set_manually"}
    return {"value": cap, "reason": "balance_now_minus_movements_in_window"}

# contoh pemakaian
ops = balance_operations(deals)                        # deal type == 2 (DEAL_TYPE_BALANCE)
cap = suggest_reference_capital(balance_now=12_480.0, deals=deals)   # None bila jendela memuat pendanaan awal
```

Diuji: deposit/withdrawal dihitung terpisah dan **tidak** masuk P&L posisi; saran modal = saldo sekarang − semua mutasi dalam jendela; bila hasilnya ≤ 0 (jendela memuat pendanaan awal) tidak ada saran dan pengguna wajib mengisi manual.

### 17.24 Waktu server → UTC (7.14)

```python
import pandas as pd

def detect_server_offset_hours(server_tick_epoch, utc_epoch):
    """Selisih waktu server terhadap UTC (jam), dibulatkan ke 30 menit. Panggil saat pasar buka."""
    return round((float(server_tick_epoch) - float(utc_epoch)) / 1800.0) * 0.5


def server_to_utc(ts_server, rule):
    """ts_server: Series datetime NAIF (waktu server). rule:
    {"type": "fixed", "hours": 2} | {"type": "zone", "name": "Europe/Athens"} | {"type": "ny_close_plus7"}.
    ny_close_plus7 = server GMT+2 musim dingin / GMT+3 musim panas dengan tanggal DST AS (umum di broker forex)."""
    s = pd.Series(pd.to_datetime(ts_server))
    kind = rule["type"]
    if kind == "fixed":
        return s - pd.to_timedelta(rule["hours"], unit="h")
    if kind == "zone":
        return s.dt.tz_localize(rule["name"], ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None)
    if kind == "ny_close_plus7":
        local = s - pd.Timedelta(hours=7)
        return local.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None)
    raise ValueError(kind)

# contoh pemakaian
off = detect_server_offset_hours(server_tick_epoch=1_765_000_000 + 7200, utc_epoch=1_765_000_000)   # 2.0 jam
utc = server_to_utc(deals["time"], {"type": "ny_close_plus7"})
# aturan lain: {"type": "fixed", "hours": 3} | {"type": "zone", "name": "Europe/Athens"}
```

Diuji termasuk **perbedaan DST**: aturan `ny_close_plus7` (DST mengikuti tanggal AS) dan zona `Europe/Athens` (DST mengikuti tanggal Eropa) memberi hasil berbeda pada tanggal di antara dua jadwal DST (mis. 15 Maret 2026). Karena itu broker harus dicocokkan dengan **aturan yang benar**, bukan sekadar offset sekarang (E-15). Waktu ambigu/tak ada saat peralihan DST ditangani (`NaT`/geser maju) dan harus dihitung di `data_quality`.

### 17.25 Estimasi drawdown mengambang: `floating_series`, `mtm_bucket`, `simulate_cum_mtm` (7.15, 10.6)

```python
import numpy as np
import pandas as pd

def floating_series(pos, bars, contract_size, fx_to_account=1.0):
    """ESTIMASI ekuitas intraposisi (P&L relatif terhadap awal jendela) dari bar OHLC.
    Konvensi: bar b memuat waktu t bila waktu_bar[b] <= t < waktu_bar[b+1] (searchsorted 'right' - 1).
    Posisi dibuka di bar i0 dan ditutup di bar i1:
      floating_close[b] = posisi terbuka pada PENUTUPAN bar b   -> b in [i0, i1-1]
      floating_worst[b] = harga terburuk di dalam bar b         -> b in [i0, i1]   (konservatif di bar buka/tutup)
      realized      masuk di bar i1 (tepat sekali, tanpa hitung ganda dengan floating)
    equity_close[b] = realized_cum[b]   + floating_close[b]
    equity_worst[b] = realized_cum[b-1] + floating_worst[b]
    Asumsi: kurs profit->akun = fx_to_account (konstan); komisi/swap hanya masuk saat close (via net_pnl)."""
    tb = bars["time"].to_numpy(dtype="datetime64[ns]")
    hi, lo, cl = (bars[c].to_numpy(float) for c in ("high", "low", "close"))
    n = len(tb)
    i0 = np.searchsorted(tb, pos["open_time"].to_numpy(dtype="datetime64[ns]"), side="right") - 1
    i1 = np.searchsorted(tb, pos["close_time"].to_numpy(dtype="datetime64[ns]"), side="right") - 1
    fl_close, fl_worst, real_at = np.zeros(n), np.zeros(n), np.zeros(n)
    for a, b, side, vol, px, pnl in zip(i0, i1, pos["side"].to_numpy(), pos["volume"].to_numpy(float),
                                         pos["open_price"].to_numpy(float), pos["net_pnl"].to_numpy(float)):
        if b < 0:
            continue                                   # ditutup sebelum data bar dimulai
        a = max(int(a), 0)
        b = min(int(b), n - 1)
        sign = 1.0 if side == 0 else -1.0              # 0 = buy, 1 = sell
        mult = sign * vol * contract_size * fx_to_account
        worst = lo if side == 0 else hi
        if b > a:
            fl_close[a:b] += mult * (cl[a:b] - px)
        fl_worst[a:b + 1] += mult * (worst[a:b + 1] - px)
        real_at[b] += pnl
    real_cum = np.cumsum(real_at)
    prev_cum = np.concatenate([[0.0], real_cum[:-1]])
    return pd.DataFrame({"realized_cum": real_cum, "floating_close": fl_close, "floating_worst": fl_worst,
                         "equity_close": real_cum + fl_close, "equity_worst": prev_cum + fl_worst},
                        index=pd.DatetimeIndex(bars["time"]))


def mtm_bucket(fs):
    """Blok harian dari estimasi ekuitas: delta = perubahan equity_close akhir blok; trough = titik terendah
    intrablok relatif terhadap akhir blok sebelumnya (selalu <= min(delta, 0)). Bar Sabtu/Minggu digeser ke Senin
    (sama seperti bucket_pnl) sehingga sum(delta) = equity_close terakhir."""
    t = fs.index.to_series()
    shift = np.where(t.dt.dayofweek == 5, 2, np.where(t.dt.dayofweek == 6, 1, 0))
    key = (t + pd.to_timedelta(shift, unit="D")).dt.normalize()
    g = fs.groupby(key.to_numpy())
    end, low = g["equity_close"].last(), g["equity_worst"].min()
    days = pd.bdate_range(end.index.min(), end.index.max())
    end = end.reindex(days).ffill()
    low = low.reindex(days)
    prev_end = end.shift(1).fillna(0.0)
    delta = end - prev_end
    low = low.fillna(end)
    trough = np.minimum(np.minimum(low - prev_end, delta), 0.0)
    return pd.DataFrame({"delta": delta, "trough": trough})


def simulate_cum_mtm(delta, trough, n_paths, horizon, mean_block, rng):
    """Block bootstrap atas PASANGAN (delta, trough) per blok. Kembalikan kumulatif 'berselang-seling':
    [0, dip_1, akhir_1, dip_2, akhir_2, ...] berbentuk (n_paths, 2*horizon+1) sehingga drawdown intrablok ikut terhitung.
    Pakai dengan exposure_curve / solve_exposure_limit seperti biasa; untuk kebijakan edge beri points_per_bucket=2."""
    pair = np.column_stack([np.asarray(delta, float), np.asarray(trough, float)])
    sims = stationary_bootstrap_paths(pair, n_paths, horizon, mean_block, rng)
    d, tr = sims[..., 0], sims[..., 1]
    cum = np.concatenate([np.zeros((n_paths, 1)), np.cumsum(d, axis=1)], axis=1)
    out = np.empty((n_paths, 2 * horizon + 1))
    out[:, 0] = 0.0
    out[:, 1::2] = cum[:, :-1] + tr
    out[:, 2::2] = cum[:, 1:]
    return out

# contoh pemakaian
fs = floating_series(pos, bars, contract_size=100.0)       # ESTIMASI dari bar; berlabel di report
mtm = mtm_bucket(fs)                                       # kolom delta, trough (harian)
cum_mtm = simulate_cum_mtm(mtm["delta"], mtm["trough"], 20_000, 120, bl, rng)   # (n, 2*120+1)
k_mtm = solve_exposure_limit(cum_mtm, 10_000.0, 20, 0.05)
```

Diuji: konvensi indeks dengan **angka hitung tangan** dan **brute force** (600 bar × 60 posisi); `Σ delta` = equity akhir (P&L akhir pekan tidak hilang); drawdown pada jalur berselang-seling **tidak pernah lebih kecil** daripada tanpa dip (5.000 path); `k*` dengan MTM tidak lebih longgar daripada tanpa MTM. **Belum direkonsiliasi dengan equity nyata** (E-17).

### 17.26 Validator konfigurasi berbasis skema tunggal (Bagian 16)

`validate_config(cfg, schema)` adalah **satu-satunya** validator: dipakai CLI dan server WebUI. Ia mengembalikan `ok`, `errors`, `warnings`, `effective` (default terisi), `changed_from_default`, dan `ignored_inactive`.

```python
import math
import re

def _get(cfg, key, default=None):
    cur = cfg
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _set(cfg, key, value):
    cur = cfg
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _leaves(cfg, prefix=""):
    for k, v in cfg.items():
        path = f"{prefix}{k}"
        if isinstance(v, dict):
            yield from _leaves(v, path + ".")
        else:
            yield path, v


def _test(op, a, b=None):
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    if op == "in":
        return a in b
    if op == "isnull":
        return a is None
    if op == "notnull":
        return a is not None
    if a is None:
        return False
    return {"lt": a < b, "le": a <= b, "gt": a > b, "ge": a >= b}[op] if isinstance(a, (int, float)) else False


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _type_ok(p, v):
    t = p["type"]
    if t == "int":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "float":
        return _is_num(v)
    if t == "bool":
        return isinstance(v, bool)
    if t == "str":
        return isinstance(v, str)
    if t == "enum":
        return v in p["choices"]
    if t == "float_list":
        return isinstance(v, list) and all(_is_num(i) for i in v)
    if t == "int_list":
        return isinstance(v, list) and all(isinstance(i, int) and not isinstance(i, bool) for i in v)
    raise ValueError(t)


def validate_config(cfg, schema):
    """Validasi di SISI SERVER terhadap skema tunggal (form WebUI dibangkitkan dari skema yang sama).
    Hanya pelanggaran kontrak/rentang yang menjadi ERROR; prinsip yang dilanggar (mis. block length = 1) = PERINGATAN."""
    errors, warnings, ignored = [], [], []
    params = {p["key"]: p for p in schema["params"]}
    for path, _ in _leaves(cfg):
        if path not in params:
            errors.append({"key": path, "code": "unknown_parameter", "msg": "parameter tidak ada di skema"})
    eff = {}
    for key, p in params.items():
        req = p.get("requires")
        active = req is None or _test("in", _get(cfg, req["key"], params[req["key"]]["default"]), req["in"])
        given = _get(cfg, key, "__missing__")
        if not active:
            if given != "__missing__":
                ignored.append(key)
            _set(eff, key, p["default"])
            continue
        v = p["default"] if given == "__missing__" else given
        _set(eff, key, v)
        if v is None:
            if p.get("required"):
                errors.append({"key": key, "code": "required", "msg": "wajib diisi"})
            continue
        if not _type_ok(p, v):
            errors.append({"key": key, "code": "invalid_type_or_choice", "msg": f"harus bertipe {p['type']}" + (f" dari {p['choices']}" if p["type"] == "enum" else "")})
            continue
        if p["type"] == "str" and p.get("pattern") and not re.fullmatch(p["pattern"], v):
            errors.append({"key": key, "code": "pattern", "msg": p.get("pattern_msg", "format tidak valid")})
            continue
        items = v if isinstance(v, list) else [v]
        if p["type"] in ("int", "float", "float_list", "int_list"):
            for it in items:
                if "min" in p and it < p["min"]:
                    errors.append({"key": key, "code": "below_min", "msg": f"minimum {p['min']}"})
                    break
                if "max" in p and it > p["max"]:
                    errors.append({"key": key, "code": "above_max", "msg": f"maksimum {p['max']}"})
                    break
                if p.get("exclusive_min") is not None and it <= p["exclusive_min"]:
                    errors.append({"key": key, "code": "not_above_exclusive_min", "msg": f"harus > {p['exclusive_min']}"})
                    break
        for w in p.get("warn", []):
            if _test(w["op"], v, w.get("value")):
                warnings.append({"key": key, "msg": w["msg"]})
    for r in schema.get("rules", []):
        c = r["if"]
        if not _test(c["op"], _get(eff, c["key"]), c.get("value")):
            continue
        th = r.get("then")
        if th is None or not _test(th["op"], _get(eff, th["key"]), th.get("value")):
            (errors if r["severity"] == "error" else warnings).append({"key": r["id"], "code": r["id"], "msg": r["msg"]})
    changed = [k for k in params if _get(eff, k) != params[k]["default"]]
    return {"ok": not errors, "errors": errors, "warnings": warnings, "effective": eff,
            "changed_from_default": changed, "ignored_inactive": ignored}

# contoh pemakaian
schema = json.load(open("param_schema.json", encoding="utf-8"))
cfg = json.load(open("config.json", encoding="utf-8"))          # contoh 16.10
res = validate_config(cfg, schema)
assert res["ok"], res["errors"]
```

Diuji: 47 parameter; lot < 0,01 ditolak sedangkan 0,01 / 100 diterima; dua simbol ditolak; kedelapan aturan lintas-field; field tidak aktif diabaikan; tipe, rentang, dan `exclusive_min`. Ini uji kewarasan terhadap skema yang sama dengan di 16.4.

### 17.27 Kerangka server WebUI (E3), stdlib murni

Server `ThreadingHTTPServer` + HTML/JS vanilla (satu berkas), tanpa dependensi. Bind hanya `127.0.0.1`; cek `Host`; `POST` wajib header `X-MC-Lab: 1`; satu job pada satu waktu. `job_fn(cfg, emit)` adalah fungsi yang menjalankan pipeline (17.29) dan memanggil `emit({...})` untuk telemetry.

```python
import json
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INDEX_HTML = r"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><title>MC Lab - panel kontrol</title>
<style>
 body{font:14px/1.4 system-ui,sans-serif;margin:16px;max-width:980px}
 fieldset{margin:8px 0;padding:8px 12px} label{display:block;margin:6px 0}
 label span{display:inline-block;min-width:330px} .err{color:#b00020} .warn{color:#9a6700}
 .inactive{opacity:.45} pre{background:#f4f4f4;padding:8px;max-height:220px;overflow:auto}
 button{margin-right:8px;padding:4px 12px}
</style></head><body>
<h2>Monte Carlo Lab - panel kontrol</h2>
<p>Level: <select id="level"><option>basic</option><option>advanced</option><option>expert</option></select>
 <button id="btn-validate">Validasi</button><button id="btn-run">Jalankan</button><button id="btn-journal">Journal</button></p>
<form id="form" onsubmit="return false"></form>
<h3>Hasil validasi</h3><ul id="issues"></ul>
<h3>Telemetry</h3><pre id="log"></pre>
<h3>Journal</h3><pre id="journal"></pre>
<script>
const H = {"Content-Type": "application/json", "X-MC-Lab": "1"};
const RANK = {basic: 0, advanced: 1, expert: 2};
let SCHEMA = null;
const el = (t, p = {}) => Object.assign(document.createElement(t), p);

function control(p) {
  let c;
  if (p.type === "enum") { c = el("select"); c.append(el("option", {value: "", textContent: "(default)"}));
    p.choices.forEach(v => c.append(el("option", {value: v, textContent: v}))); }
  else if (p.type === "bool") { c = el("input", {type: "checkbox"}); }
  else if (p.type === "int" || p.type === "float") { c = el("input", {type: "number", step: "any"}); }
  else { c = el("input", {type: "text"}); }
  c.dataset.key = p.key; c.dataset.type = p.type; return c;
}
function build() {
  const form = document.getElementById("form"); form.innerHTML = "";
  SCHEMA.params.forEach(p => {
    const lab = el("label"); lab.dataset.level = p.level; lab.dataset.key = p.key;
    lab.append(el("span", {textContent: p.label + " [" + p.key + "]"}), control(p));
    form.append(lab);
  });
  applyLevel();
}
function applyLevel() {
  const lv = RANK[document.getElementById("level").value];
  document.querySelectorAll("#form label").forEach(l => { l.style.display = RANK[l.dataset.level] <= lv ? "" : "none"; });
}
function collect() {
  const cfg = {};
  document.querySelectorAll("#form [data-key]").forEach(c => {
    if (c.tagName === "LABEL") return;
    const t = c.dataset.type; let v;
    if (t === "bool") { if (!c.checked) return; v = true; }
    else { if (c.value.trim() === "") return;
      if (t === "int") v = parseInt(c.value, 10); else if (t === "float") v = parseFloat(c.value);
      else if (t === "float_list" || t === "int_list") v = c.value.split(",").map(s => Number(s.trim()));
      else v = c.value.trim(); }
    let cur = cfg; const parts = c.dataset.key.split(".");
    parts.slice(0, -1).forEach(k => { cur = cur[k] = cur[k] || {}; }); cur[parts[parts.length - 1]] = v;
  });
  return cfg;
}
async function post(url, body) {
  const r = await fetch(url, {method: "POST", headers: H, body: JSON.stringify(body)});
  return {status: r.status, data: await r.json()};
}
function show(res) {
  const ul = document.getElementById("issues"); ul.innerHTML = "";
  document.querySelectorAll("#form label").forEach(l => l.classList.remove("inactive"));
  (res.ignored_inactive || []).forEach(k => { const l = document.querySelector('label[data-key="' + k + '"]'); if (l) l.classList.add("inactive"); });
  (res.errors || []).forEach(e => ul.append(el("li", {className: "err", textContent: "ERROR " + e.key + ": " + e.msg})));
  (res.warnings || []).forEach(w => ul.append(el("li", {className: "warn", textContent: "PERINGATAN " + w.key + ": " + w.msg})));
  if (!(res.errors || []).length) ul.append(el("li", {id: "ok", textContent: "OK: konfigurasi valid"}));
}
document.getElementById("level").onchange = applyLevel;
document.getElementById("btn-validate").onclick = async () => show((await post("/api/validate", collect())).data);
document.getElementById("btn-run").onclick = async () => {
  const log = document.getElementById("log"); log.textContent = "";
  const r = await post("/api/jobs", collect());
  if (r.status !== 202) { show(r.data); log.textContent = "ditolak: HTTP " + r.status + " " + (r.data.error || ""); return; }
  const es = new EventSource("/api/events");
  es.onmessage = m => { const e = JSON.parse(m.data); log.textContent += e.stage + " " + (e.pct ?? "") + "% " + (e.msg || "") + "\n"; if (e.stage === "DONE" || e.stage === "FAILED") es.close(); };
};
document.getElementById("btn-journal").onclick = async () => {
  document.getElementById("journal").textContent = await (await fetch("/api/journal")).text();
};
fetch("/api/schema").then(r => r.json()).then(s => { SCHEMA = s; build(); });
</script></body></html>"""


def make_server(schema, validate_fn, hash_fn, job_fn, journal_path, host="127.0.0.1", ports=range(8008, 8019)):
    """Server stdlib murni. Bind HANYA ke 127.0.0.1; coba port 8008..8018. job_fn(cfg, emit) berjalan di thread."""
    state = {"state": "IDLE", "job_id": None, "events": [], "lock": threading.Lock()}

    def emit(ev):
        with state["lock"]:
            state["events"].append(ev)

    def run_job(job_id, cfg, cfg_hash):
        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        final = "DONE"
        try:
            job_fn(cfg, emit)
            emit({"stage": "DONE", "pct": 100})
        except Exception as e:                                   # kegagalan dicatat, bukan disembunyikan
            final = "FAILED"
            emit({"stage": "FAILED", "msg": repr(e)})
        with state["lock"]:
            state["state"] = final
        rec = {"job_id": job_id, "config_hash": cfg_hash, "symbol": cfg.get("symbol"), "state": final,
               "started_utc": started, "ended_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        with open(journal_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            raw = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _host_ok(self):                                      # tolak DNS rebinding
            return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, {"error": "bad_host"})
            if self.path == "/":
                return self._send(200, INDEX_HTML, "text/html")
            if self.path == "/api/schema":
                return self._send(200, schema)
            if self.path == "/api/status":
                with state["lock"]:
                    return self._send(200, {"state": state["state"], "job_id": state["job_id"]})
            if self.path == "/api/journal":
                try:
                    return self._send(200, open(journal_path, encoding="utf-8").read(), "text/plain")
                except FileNotFoundError:
                    return self._send(200, "", "text/plain")
            if self.path == "/api/events":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                i = 0
                while True:
                    with state["lock"]:
                        evs, running = state["events"][i:], state["state"] == "RUNNING"
                    for ev in evs:
                        self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    i += len(evs)
                    if not running and not evs:
                        return
                    time.sleep(0.05)
            return self._send(404, {"error": "not_found"})

        def do_POST(self):
            if not self._host_ok() or self.headers.get("X-MC-Lab") != "1":   # tolak lintas-origin / CSRF
                return self._send(403, {"error": "forbidden"})
            n = int(self.headers.get("Content-Length", 0))
            try:
                cfg = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "bad_json"})
            res = validate_fn(cfg, schema)
            if self.path == "/api/validate":
                return self._send(200, res)
            if self.path == "/api/jobs":
                if not res["ok"]:
                    return self._send(422, {**res, "error": "invalid_config"})
                with state["lock"]:
                    if state["state"] == "RUNNING":
                        return self._send(409, {"error": "job_already_running", "job_id": state["job_id"]})
                    state.update(state="RUNNING", job_id=f"job-{int(time.time() * 1000)}", events=[])
                    job_id = state["job_id"]
                h = hash_fn(res["effective"])
                threading.Thread(target=run_job, args=(job_id, res["effective"], h), daemon=True).start()
                return self._send(202, {"job_id": job_id, "config_hash": h})
            return self._send(404, {"error": "not_found"})

    for port in ports:
        try:
            return ThreadingHTTPServer((host, port), Handler), port
        except OSError:
            continue
    raise RuntimeError("tidak ada port bebas di rentang yang diminta")
```

Cara pakai (skeleton):

```python
from webui_server import make_server
from mclab.core import validate_config, config_hash

schema = json.load(open("param_schema.json", encoding="utf-8"))

def job_fn(cfg, emit):                       # hubungkan ke pipeline 17.29
    emit({"stage": "LOADING_DATA", "pct": 10})
    ...

srv, port = make_server(schema, validate_config, config_hash, job_fn, "runs/journal.jsonl")
print(f"panel di http://127.0.0.1:{port}")
srv.serve_forever()
```

Diuji di Linux: HTTP (200/202/403/409/422), SSE, journal (termasuk job gagal), dan **Chromium headless** (form dibangkitkan dari skema, filter level, validasi, jalankan, telemetry, journal). **Belum diuji:** Windows, peramban non-Chromium, job pipeline sungguhan, dan lencana deteksi lot.

### 17.28 Recorder EA (MQL5) — kerangka pasif, **belum pernah dikompilasi**

EA ini milik pemilik proyek, **pasif**: hanya membaca `Account*` dan `Position*` lalu menulis dua berkas CSV (format di 7.17). Tidak ada `#include <Trade\...>`, tidak ada `OrderSend`/`CTrade`, tidak ada `OnTick` yang bekerja. Ia dipasang pada satu chart dan merekam **seluruh akun** (semua simbol), sehingga drawdown mengambang **nyata** tersedia dari saat ia mulai merekam (bukan dari masa lalu).

> ⚠ **Belum dikompilasi dan belum dijalankan di terminal mana pun.** Sintaks dan perilaku I/O file (`FILE_SHARE_*`, penanganan `FileSeek`, `Common` vs `MQL5\Files`) harus dibuktikan di E-21. Perlakukan sebagai spesifikasi yang dapat dibaca, bukan kode siap pakai.

```cpp
//+------------------------------------------------------------------+
//| MCLabRecorder.mq5 — Recorder pasif untuk Monte Carlo Lab          |
//| BELUM DIKOMPILASI. Tidak boleh mengirim order. Tidak ada Trade.mqh|
//+------------------------------------------------------------------+
#property strict
#property version "0.1"

input int  InpIntervalSec  = 60;     // jeda snapshot (detik, minimum 5)
input bool InpLogPositions = true;   // tulis berkas posisi terbuka juga

string g_eq_file;
string g_pos_file;

void EnsureHeader(const string name, const string header)
  {
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ);
   if(h == INVALID_HANDLE) { Print("MCLab: gagal membuka ", name, " err=", GetLastError()); return; }
   if(FileSize(h) == 0) FileWriteString(h, header + "\r\n");
   FileClose(h);
  }

void AppendLine(const string name, const string line)
  {
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ);
   if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, line + "\r\n");
   FileClose(h);
  }

int OnInit()
  {
   string login = (string)AccountInfoInteger(ACCOUNT_LOGIN);
   g_eq_file  = "mclab_equity_"    + login + ".csv";
   g_pos_file = "mclab_positions_" + login + ".csv";
   EnsureHeader(g_eq_file,  "time_server;balance;equity;margin;free_margin;positions");
   EnsureHeader(g_pos_file, "time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap");
   if(!EventSetTimer(MathMax(InpIntervalSec, 5))) return INIT_FAILED;
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason) { EventKillTimer(); }

void OnTick() { }   // sengaja kosong: tidak bereaksi pada harga

void OnTimer()
  {
   long   t   = (long)TimeTradeServer();             // epoch detik versi SERVER (konvensi sama dengan kolom time deal)
   int    n   = PositionsTotal();
   string eq  = StringFormat("%I64d;%.2f;%.2f;%.2f;%.2f;%d", t,
                  AccountInfoDouble(ACCOUNT_BALANCE), AccountInfoDouble(ACCOUNT_EQUITY),
                  AccountInfoDouble(ACCOUNT_MARGIN),  AccountInfoDouble(ACCOUNT_MARGIN_FREE), n);
   AppendLine(g_eq_file, eq);
   if(!InpLogPositions) return;
   for(int i = 0; i < n; i++)
     {
      ulong ticket = PositionGetTicket(i);           // memilih posisi ke-i
      if(ticket == 0) continue;
      string line = StringFormat("%I64d;%I64u;%s;%I64d;%d;%.2f;%.5f;%.5f;%.2f;%.2f", t, ticket,
                      PositionGetString(POSITION_SYMBOL), PositionGetInteger(POSITION_MAGIC),
                      (int)PositionGetInteger(POSITION_TYPE), PositionGetDouble(POSITION_VOLUME),
                      PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_PRICE_CURRENT),
                      PositionGetDouble(POSITION_PROFIT), PositionGetDouble(POSITION_SWAP));
      AppendLine(g_pos_file, line);
     }
  }
//+------------------------------------------------------------------+
```

Yang **belum** ada: pembaca rekaman di E1 (`floating.mode = recorder` terdaftar di skema tetapi pembacanya ⏸), rotasi/pemangkasan berkas, dan jaminan perilaku saat terminal tertutup (snapshot hilang selama itu; celah harus dilaporkan, bukan diisi).

### 17.29 Pipeline Mode L end-to-end dan CLI

Satu proses, satu lapis simulasi (tanpa nested loop paralel 17.17 dan tanpa V1/V3). Urutan: validasi config → ledger (S0b) → sizing (S0c) → blok waktu (± MTM) → statistik edge (S1b) → `k*` untuk empat kebijakan (S5b) → report v0.3 → ringkasan teks. Di sandbox, `from snip_final import *` adalah `from mclab.core import *` (modul 17.13–17.26).

```python
import argparse
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from mclab.core import *            # modul 17.13-17.26 (di sandbox: snip_final)


def load_deals_csv(path):
    """Impor file (E2, sumber 'file_import'): kolom sama dengan history_deals_get."""
    return pd.read_csv(path, parse_dates=["time"])


def load_bars_csv(path):
    return pd.read_csv(path, parse_dates=["time"])


def _headline_policy(eff, state_dependent):
    pol = eff["edge"]["policy"]
    if state_dependent and pol == "shrink":
        return "zero", "sizing_state_dependent_auto_switch_to_zero"
    return pol, "default" if pol == "shrink" else "user_selected"


def run_ledger_pipeline(deals, bars, cfg, schema, n_paths=20_000, balance_now=None):
    """Mode L end-to-end: deal -> posisi -> sizing -> blok waktu -> edge policy -> k* per kebijakan -> report v0.3.
    Mengembalikan dict report (belum ditulis). Tidak menyentuh jaringan/broker."""
    v = validate_config(cfg, schema)
    if not v["ok"]:
        raise ValueError(v["errors"])
    eff = v["effective"]
    symbol, x_pct = eff["symbol"], eff["question"]["x_pct"]
    horizon, grid = eff["question"]["horizon"]["value"], eff["simulation"]["factor_grid"]
    alphas = [0.01, eff["question"]["alpha"], 0.10]
    alphas = sorted(set(alphas))
    seed = eff["seed"] if eff["seed"] is not None else 20261204

    # S0b: ledger
    pos, counts = assemble_positions(deals)
    pos = pos[pos["symbol"] == symbol]
    if eff["strategy"]["magics"]:
        pos = pos[pos["magic"].isin(eff["strategy"]["magics"])]
    if eff["strategy"]["version_from"]:
        pos = pos[pos["open_time"] >= pd.Timestamp(eff["strategy"]["version_from"])]
    bal = balance_operations(deals)

    # S0c: sizing per strategi (magic)
    sd = sizing_diagnostics(pos, {**SIZING_THR, "cv_near_fixed": eff["sizing"]["detect"]["cv_near_fixed"],
                                  "rho_abs": eff["sizing"]["detect"]["rho_abs"]})
    declared = eff["sizing"]["mode"]
    state_dep = any(d["classification"]["state_dependent"] for d in sd.values())
    per_strategy = {}
    for magic, d in sd.items():
        c = d["classification"]
        per_strategy[f"magic={magic}|{symbol}"] = {
            **{k: d[k] for k in ("n_positions", "distinct_lots", "lot_median", "lot_cv",
                                  "spearman_lot_vs_prev_result", "after_loss_vs_after_win_lot_ratio")},
            "detected_mode": c["detected_mode"], "state_dependent": c["state_dependent"], "direction": c["direction"],
            "mismatch_warnings": sizing_mismatch(declared, c["detected_mode"], c["state_dependent"])}
    as_traded = declared == "DYNAMIC_LOT" and eff["sizing"]["dynamic_scope"] == "as_traded"
    risk_scope = "signal_only_counterfactual" if (declared == "DYNAMIC_LOT" and not as_traded) else "as_traded"
    tail_unreliable = declared == "DYNAMIC_LOT" and as_traded and state_dep
    hist_lot = float(pos["volume"].median())
    value_col, unit, ref_lot = ("net_pnl", "x_historical_median_lot", hist_lot) if as_traded else ("pnl_per_lot", "lot", 1.0)
    eval_lot = eff["sizing"]["fix_lot"]["value"] if declared == "FIX_LOT" and eff["sizing"]["fix_lot"]["value"] else hist_lot
    k_eval = lot_to_k(eval_lot, ref_lot)

    # modal referensi (OI-21)
    cap_cfg = eff["account"]["reference_capital"]
    sug = suggest_reference_capital(balance_now, deals) if balance_now is not None else {"value": None, "reason": "balance_now_not_given"}
    capital = cap_cfg if cap_cfg else sug["value"]
    if capital is None:
        raise ValueError("modal referensi wajib diisi manual (jendela memuat pendanaan awal atau saldo tak diketahui)")

    # S1/S3: blok waktu (+ estimasi floating bila tersedia)
    rng = np.random.default_rng(seed)
    use_float = eff["floating"]["mode"] == "estimate_m15" and bars is not None
    if use_float:
        unit_pos = pos.copy()
        if value_col == "pnl_per_lot":
            unit_pos["volume"], unit_pos["net_pnl"] = 1.0, pos["pnl_per_lot"]
        fs = floating_series(unit_pos, bars, eff["floating"]["contract_size"] or 100.0)
        mb = mtm_bucket(fs)
        stream, ppb = mb["delta"].to_numpy(), 2
    else:
        stream, ppb = bucket_pnl(pos, eff["simulation"]["bucket"], value_col).to_numpy(), 1
    bl = auto_block_length(stream)
    cum = (simulate_cum_mtm(mb["delta"].to_numpy(), mb["trough"].to_numpy(), n_paths, horizon, bl, rng)
           if use_float else simulate_cum_pnl(stream, n_paths, horizon, bl, rng))
    st = edge_stats(stream, bl, np.random.default_rng(seed + 1), s0=eff["edge"]["s0"])

    # S5b: k* per kebijakan edge
    pols = ["retain", "shrink", "shrink_point", "zero"] + (["custom"] if eff["edge"]["policy"] == "custom" else [])
    by_policy = {p: {} for p in pols}
    for a in alphas:
        for p, sol in exposure_limits_by_policy(cum, capital, x_pct, a, st, seed + 2, pols, ppb).items():
            by_policy[p][f"alpha_{a}"] = {"k_star": sol["k_star"], "lot_star": k_to_lot(sol["k_star"], ref_lot), "status": sol["status"]}
    headline, why = _headline_policy(eff, state_dep)
    head_cum = apply_edge_policy(cum, st, headline, np.random.default_rng(seed + 2), eff["edge"]["custom_mu"], ppb)
    curve = exposure_curve(head_cum, capital, grid, x_pct)
    dd = max_drawdown_pct(capital + k_eval * head_cum)
    q = {f"p{int(p * 100)}": float(np.quantile(dd, p)) for p in (0.5, 0.9, 0.95, 0.99)}
    ak = f"alpha_{eff['question']['alpha']}"
    ordered = all(by_policy["zero"][a]["k_star"] <= by_policy["shrink_point"][a]["k_star"] * (1 + 1e-6)
                  and by_policy["shrink_point"][a]["k_star"] <= by_policy["retain"][a]["k_star"] * (1 + 1e-6) for a in by_policy["zero"])

    # S7: integritas ledger
    deal_total = deals[deals["position_id"].isin(pos["position_id"]) & (deals["symbol"] != "")][["profit", "commission", "swap", "fee"]].sum().sum()
    chk_pos = abs(pos["net_pnl"].sum() - deal_total) < 1e-9 * (1 + abs(deal_total))
    chk_bkt = abs(bucket_pnl(pos).sum() - pos["net_pnl"].sum()) < 1e-9 * (1 + abs(deal_total))
    return {
        "schema_version": "mc-report/0.3.0", "illustrative_placeholder": False,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": {"single_symbol": True, "symbol": symbol, "timeframe": eff["timeframe"], "account_type": "hedging",
                  "account_mode": eff["account"]["mode"], "risk_scope": risk_scope, "covers_other_symbols": False},
        "config": {"config_hash": config_hash(eff), "changed_from_default": v["changed_from_default"]},
        "question": {"x_pct": x_pct, "alpha_levels": alphas, "horizon": eff["question"]["horizon"]},
        "ledger": {"data_origin": "real", "unit_of_resampling": f"time_block_{eff['simulation']['bucket']}", "pnl_unit": value_col,
                   "assembly_counts": counts, "balance_operations": {**bal, "reference_capital": {"value": capital, "source": "user" if cap_cfg else sug["reason"]}},
                   "overlap_diagnostics": overlap_diagnostics(pos),
                   "data_sufficiency": {"tier": "UNCALIBRATED", "n_positions": int(len(pos)), "n_buckets": int(len(stream)), "thresholds_status": "not_calibrated (OI-19)"},
                   "floating_pnl": {"included": bool(use_float), "label": "ESTIMATE" if use_float else None}},
        "sizing": {"declared_mode": declared, "dynamic_scope": eff["sizing"]["dynamic_scope"] if declared == "DYNAMIC_LOT" else None,
                   "evaluation_lot": eval_lot, "reference_lot": ref_lot, "unit": unit, "per_strategy": per_strategy,
                   "thresholds_status": "provisional (E-15)", "tail_reliability": "UNRELIABLE" if tail_unreliable else "RELIABLE"},
        "assumptions": {"mode": "ledger_time_block", "block_length": {"method": "politis_white_auto", "value": bl},
                        "edge_policy": {"policy": eff["edge"]["policy"], "one_sided": True, "s0_annual_sharpe_prior": st["s0"],
                                        "mu_hat": st["mu_hat"], "se_of_mean": st["se"], "lambda": st["lambda"],
                                        "mu_used": st["mu_shrunk"], "posterior_sd": st["post_sd"]},
                        "capital": {"initial": capital, "peak_includes_initial_capital": True}},
        "results": {"n_paths_total": n_paths,
                    "metrics": {"at_exposure_k": k_eval, "max_drawdown_pct": {"quantiles": q}},
                    "exposure_analysis": {"x_pct": x_pct, "unit": unit, "reference_lot": ref_lot, "factor_grid": grid,
                                          "headline_policy": headline, "p_dd_gt_x": {str(k): c for k, c in curve.items()},
                                          "exposure_limit": {"headline_policy": headline, "headline_policy_reason": why, "by_policy": by_policy},
                                          "edge_dependence": {"point_variants_ordered": bool(ordered),
                                                              "headline_below_k_zero": bool(by_policy[headline][ak]["k_star"] < by_policy["zero"][ak]["k_star"] - 1e-9)}}},
        "validation": {"ledger_integrity": {"status": "PASS" if (chk_pos and chk_bkt) else "FAIL",
                                            "checks": ["sum_positions_equals_sum_deals", "sum_buckets_equals_sum_positions", "balance_ops_excluded"]},
                       "edge_policy_ordering": {"status": "PASS" if ordered else "FAIL"},
                       "coverage_test": {"status": "NOT_RUN"}},
        "validity": {"status": "FRESH"},
    }


def report_text_summary(rep):
    """Ringkasan TEKS untuk panel kontrol (tanpa chart). Hanya membaca field kontrak report v0.3."""
    sc, sz = rep["scope"], rep["sizing"]
    el = rep["results"]["exposure_analysis"]["exposure_limit"]
    lines = [f"{sc['symbol']} | akun {sc['account_mode']} | risk_scope {sc['risk_scope']}",
             f"lot evaluasi {sz['evaluation_lot']} | headline {el['headline_policy']} ({el['headline_policy_reason']}) | ekor {sz['tail_reliability']}"]
    pols = el["by_policy"]
    for a in sorted(next(iter(pols.values()))):
        cells = [f"{p} k*={v[a]['k_star']:.3f} (lot {v[a]['lot_star']})" for p, v in pols.items()]
        lines.append(f"  {a}: " + " | ".join(cells))
    val = ", ".join(f"{k}={v['status']}" for k, v in rep["validation"].items())
    lines.append("validasi: " + val)
    warn = [w for d in sz["per_strategy"].values() for w in d["mismatch_warnings"]]
    if warn:
        lines.append("peringatan sizing: " + "; ".join(warn))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mclab")
    ap.add_argument("config")
    ap.add_argument("--deals", required=True)
    ap.add_argument("--bars")
    ap.add_argument("--schema", default="param_schema.json")
    ap.add_argument("--out", default="report.json")
    ap.add_argument("--paths", type=int, default=20_000)
    ap.add_argument("--balance-now", type=float)
    a = ap.parse_args(argv)
    schema = json.load(open(a.schema, encoding="utf-8"))
    cfg = json.load(open(a.config, encoding="utf-8"))
    rep = run_ledger_pipeline(load_deals_csv(a.deals), load_bars_csv(a.bars) if a.bars else None, cfg, schema, a.paths, a.balance_now)
    write_report(rep, a.out)
    return rep


if __name__ == "__main__":
    main()
```

Cara pakai (CLI, `file_import`):

```
python pipeline.py config.json --deals deals.csv --bars bars.csv --out runs/report.json --paths 20000
```

Diuji end-to-end pada ledger tiruan (CSV) → `report.json` multi-baris, valid terhadap kontrak yang dibaca gerbang (Bagian 14.7), dan dibaca gerbang v0.3 (Bagian 15). **Bukan** hasil pada data nyata.

### 17.30 Demo mainan: martingale dan ekor yang diremehkan (10.5)

Reproduksi ilustrasi Known-Truth di 10.5: kebenaran = aturan lot dijalankan ulang pada path segar; bandingkan dengan bootstrap as-traded mentah dan counterfactual lot tetap.

```python
import numpy as np

from mclab.core import max_drawdown_pct, simulate_cum_pnl, auto_block_length   # di sandbox: snip_final


def martingale_days(r_per_lot, base_lot=0.1, cap_steps=5):
    """EA mainan: lot = base x 2^(hari rugi beruntun), dibatasi cap_steps. r_per_lot: P&L per 1,0 lot per hari.
    Mengembalikan (pnl_as_traded, lot_per_hari)."""
    n = len(r_per_lot)
    pnl, lots, streak = np.empty(n), np.empty(n), 0
    for t in range(n):
        lots[t] = base_lot * 2 ** min(streak, cap_steps)
        pnl[t] = lots[t] * r_per_lot[t]
        streak = streak + 1 if pnl[t] < 0 else 0
    return pnl, lots


def run_demo(seed=1, n_hist=150, hist_days=250, horizon=120, capital=10_000.0, x=0.20, n_paths=3000, mu=30.0, sd=300.0):
    rng = np.random.default_rng(seed)
    # KEBENARAN: aturan lot dijalankan ulang pada path segar (bukan bootstrap)
    fresh = rng.normal(mu, sd, (20_000, horizon))
    eq = np.empty((20_000, horizon + 1)); eq[:, 0] = capital
    for i in range(20_000):
        p, _ = martingale_days(fresh[i])
        eq[i, 1:] = capital + np.cumsum(p)
    truth = float((max_drawdown_pct(eq) > x).mean())
    asr, cfr = [], []
    for h in range(n_hist):
        r = rng.normal(mu, sd, hist_days)
        pnl, lots = martingale_days(r)
        bl = max(auto_block_length(pnl), 1.0)
        c = simulate_cum_pnl(pnl, n_paths, horizon, bl, rng)                 # as-traded mentah
        asr.append((max_drawdown_pct(capital + c) > x).mean())
        pl = pnl / lots                                                       # normalisasi per lot
        cf = simulate_cum_pnl(pl, n_paths, horizon, max(auto_block_length(pl), 1.0), rng)
        cfr.append((max_drawdown_pct(capital + 0.1 * cf) > x).mean())        # counterfactual: lot tetap 0,1
    return truth, float(np.mean(asr)), float(np.mean(cfr)), float(np.mean(np.array(asr) < truth * 0.5))


if __name__ == "__main__":
    t, a, c, frac = run_demo()
    print(f"P(DD>20%) kebenaran (aturan lot di-replay)   : {t:.4f}")
    print(f"bootstrap as-traded mentah (rata-rata 150 riwayat): {a:.4f}")
    print(f"counterfactual lot tetap 0,1                  : {c:.4f}")
    print(f"fraksi riwayat dengan estimasi < separuh kebenaran: {frac:.2f}")
```

Keluaran sandbox (satu konfigurasi sintetis, `seed=1`): kebenaran 0,220 · as-traded mentah 0,179 · counterfactual ≈ 0,000 · fraksi riwayat dengan estimasi < separuh kebenaran 0,55. Ini **ilustrasi**, bukan klaim umum.

---

## 18. Catatan Engineering dan Performa

### 18.1 Perangkat target (D-17)

| Komponen | Spesifikasi | Implikasi |
|---|---|---|
| CPU | Intel i3-10105 (4 core fisik / 8 thread) | Percepatan multiproses realistis ±2,5–3,5× (bukan 8×); worker awal 3 |
| RAM | 16 GB | Chunk + `float32`; worker menggandakan memori data yang dikirim |
| GPU | RTX 2060 (6 GB VRAM) | Tidak prioritas di 10⁴–10⁵ path (overhead transfer); masuk benchmark E-12 |
| OS | Windows (MT5) | Multiprocessing memakai `spawn`; wajib guard `if __name__ == "__main__":` |
| Peramban | Chrome / Edge / Chromium terbaru | WebUI vanilla (E3); diuji di Chromium headless pada Linux |

### 18.2 Orde besar memori (matriks ekuitas N × T)

| Jumlah path | float64, 252 langkah | float32, 121 langkah (default horizon 120 blok) |
|---|---|---|
| 10.000 | ≈ 20 MB | ≈ 4,8 MB |
| 100.000 | ≈ 200 MB | ≈ 48 MB |
| 1.000.000 | ≈ 2 GB | ≈ 480 MB |

Pecah ke **chunk**, hitung metrik per chunk, buang matriksnya. Pada exposure analysis, matriks kumulatif `cum` dipakai ulang untuk semua k (satu salinan, bukan satu per k).

### 18.3 Prinsip performa

| Topik | Panduan |
|---|---|
| Vectorization | Vectorize atas path; loop atas waktu hanya untuk rekursi (GARCH, bootstrap blok) |
| Paralel | **Multiprocessing / joblib**, bukan threading (GIL). Pecah per **outer draw**; seed anak dari `SeedSequence.spawn(B)` |
| Reproducibility lintas worker | Seed per draw (bukan per worker) → hasil identik untuk jumlah worker berbeda (diuji di Linux; Windows belum) |
| Numba | Untuk aturan stateful Mode P (`prange`); hindari objek Python di loop panas |
| GPU | Hanya layak di jutaan path |
| Determinisme | Catat versi NumPy/SciPy/pandas/arch; hasil bisa berbeda antar versi |
| Penyimpanan raw | `.npy`/Parquet/Zarr, `float32`, di luar JSON |
| Worker | Batasi (usul 3), sisakan 1 core untuk sistem |
| WebUI | Satu job pada satu waktu (409 bila ada job berjalan); telemetry lewat SSE; server bind `127.0.0.1` saja |

> Perkiraan waktu bergantung hardware; **jangan dijadikan angka acuan sebelum di-benchmark** (E-12).

### 18.4 Sanity bound pada path sintetis

Simulasi GARCH dengan ekor tebal dan persistensi tinggi bisa menghasilkan lonjakan tidak realistis. Dalam uji sanity di sandbox (data sintetis GARCH-t, 5.000 path × 252 langkah) muncul satu langkah sekitar −48%. Rekomendasi: pasang batas kewarasan return per langkah, **hitung dan laporkan** jumlah path yang melanggar, jangan hapus diam-diam.

### 18.5 Struktur repositori (usulan)

```
mc_lab/
├─ data/
│  ├─ raw/                 # deal & bar mentah (tidak diubah)
│  └─ processed/           # ledger, bucket, return + manifest
├─ schema/
│  ├─ param_schema.json    # SATU skema parameter (mc-params/0.3.0): sumber form, validator, CLI
│  └─ report_contract.md   # kontrak report v0.3 (Bagian 14)
├─ src/mclab/
│  ├─ connector/           # E2: mt5_api, file_import, recorder_reader (pembaca ⏸)
│  ├─ ledger/              # perakitan posisi, bucket, overlap, balance_ops, sufficiency, homogenitas
│  ├─ sizing/              # sizing_diagnostics, klasifikasi, mismatch, konversi lot<->k
│  ├─ calibrate/           # block length, edge_stats, GARCH/GJR/EGARCH, EVT, biaya, server_time
│  ├─ generators/          # gbm, bootstrap (blok waktu/trade), mtm, fhs, regime
│  ├─ rules/               # state & aturan (sizing, biaya) untuk Mode P
│  ├─ metrics/             # drawdown, streak, ruin, VaR/ES, exposure analysis, kebijakan edge
│  ├─ uncertainty/         # CI, batch means, nested loop paralel
│  ├─ validation/          # V1..V12
│  ├─ config/              # validate_config, hash, run log, pagar
│  ├─ report/              # builder report.json (multi-baris), ringkasan teks
│  ├─ pipeline.py          # E1: run_ledger_pipeline + CLI `mclab`
│  └─ core.py              # re-export fungsi 17.13-17.26 (di sandbox: satu modul uji)
├─ webui/
│  └─ server.py            # E3: server stdlib + HTML/JS vanilla (17.27)
├─ recorder/
│  └─ MCLabRecorder.mq5    # EA pasif (17.28; belum dikompilasi)
├─ consumers/              # gate_consumer.py (di luar lab; membaca report)
├─ experiments/            # skrip/notebook per eksperimen (E-xx)
├─ runs/                   # journal.jsonl + satu folder per run (14.5)
└─ tests/                  # uji unit (seed, invarian, metrik, ledger, sizing, edge, skema, webui, gerbang)
```

### 18.6 Uji invarian (unit test)

| Invarian | Harapan |
|---|---|
| Shuffle mempertahankan total | Final equity identik di semua path |
| Seed sama → hasil identik | Bit-identik pada versi library yang sama |
| Seed sama, jumlah worker beda | Hasil identik (outer draw punya seed sendiri) |
| Drawdown ∈ [0, ∞) (mode pct; > 1 berarti ekuitas ≤ 0) | Selalu ≥ 0 |
| Σ P&L posisi = Σ P&L deal terkait | Selisih < 1e-9 |
| Σ P&L bucket = Σ P&L posisi | Selisih < 1e-9 (P&L akhir pekan tidak hilang) |
| `P(DD>x)` nondecreasing di k (common random numbers) | Selalu |
| `k*` konsisten | batas atas CI di `k*` ≤ α dan di `k*·1,15` > α |
| GBM zero drift → median < mean | Volatility drag terdeteksi |
| Label-swap (Mode P) | Report tidak berubah (dalam SE) |
| JSON report valid | Parse tanpa error; tanpa NaN/Inf |
| Drift pathwise monoton | Menurunkan drift menaikkan drawdown pada **setiap** path |
| Urutan `k*` varian titik | `zero ≤ shrink_point ≤ retain` (kumpulan path sama) |
| `μ̂ ≤ 0` | Semua varian titik identik |
| Lot manual | `< 0,01` ditolak; `≥ 0,01` (termasuk 100) diterima |
| `Σ delta` MTM | = equity akhir (P&L akhir pekan tidak hilang) |
| DD jalur berselang-seling | ≥ DD jalur tanpa dip, selalu |
| Counterfactual | Gerbang tidak pernah PASS pada `risk_scope = signal_only_counterfactual` |
| Form vs validator | Form dibangkitkan dari skema yang sama dengan validator |

---

## 19. Roadmap dan Katalog Eksperimen

### 19.1 Fase (Mode L dan Mode P paralel pada backbone bersama)

```mermaid
flowchart LR
    F0["Fase 0: Kontrak dan keputusan"] --> F1["Fase 1: Backbone + Known-Truth Lab + Mode L di ledger"]
    F1 --> F2["Fase 2: Sensitivitas input dan benchmark"]
    F2 --> F3["Fase 3: Hybrid bertahap, ablation"]
    F3 --> F4["Fase 4: Data nyata, walk-forward, ambang beku"]
    F4 --> F5["Fase 5: Finalisasi kontrak output dan gerbang"]
```

| Fase | Fokus | Pertanyaan kunci | Exit criteria |
|---|---|---|---|
| **0** | Kontrak & keputusan | Pertanyaan bisnis, metrik, skema JSON, aturan data | OI-01..27 diputuskan (✅/🟦/⏸); dokumen FINAL = baseline desain |
| **1** | Backbone + Known-Truth Lab (Mode P) + Mode L di ledger nyata | Dapatkah metode sederhana menemukan kebenaran? Apakah ledger MT5 dirakit dengan benar? | E-01..E-05, E-07, E-15, E-18, E-21 selesai; null test & integritas ledger lolos; ambang validasi **ditetapkan** |
| **2** | Sensitivitas & komputasi | Seberapa jauh hasil bergeser? Berapa anggaran komputasi? | E-04, E-06, E-10, E-12, E-14, E-17, E-20; tornado chart; ambang kecukupan data |
| **3** | Hybrid bertahap | Komponen mana yang memperbaiki kalibrasi? | Ablation C0→C5 (E-09), E-11, E-13, E-16, E-19; keputusan per komponen |
| **4** | Data nyata | Lolos walk-forward coverage dengan ambang **beku**? | Coverage & Kupiec sesuai kriteria beku |
| **5** | Finalisasi | Kontrak JSON stabil, validity & gerbang bekerja? | Skema v1.0; uji invarian lengkap; gerbang diuji out-of-sample |

Prinsip kerja: **satu fokus per waktu** walau mode paralel.

### 19.2 Katalog eksperimen

| ID | Eksperimen | Tujuan | Fase |
|---|---|---|---|
| **E-01** | Konvergensi 1/√N (estimasi π, plot log-log slope ≈ −0,5) | Merasakan hukum konvergensi | 1 |
| **E-02** | GBM null + volatility drag (mean vs median) | Memahami null hypothesis | 1 |
| **E-03** | Shuffle vs iid bootstrap vs stationary bootstrap | Efek dependensi pada drawdown | 1 |
| **E-04** | **"Input > N"**: P(DD>20%) pada N = 10k vs 1M, σ ±20%, normal vs Student-t | Input error ≫ sampling error | 2 |
| **E-05** | Known-Truth recovery (GARCH-t sintetis) | Apakah kalibrasi menemukan kebenaran? | 1 |
| **E-06** | Estimasi ekor: N untuk persentil 99/99,9 stabil | Jujur soal ekor | 2 |
| **E-07** | Direction-blind (label-swap) + P(TP/SL/timeout), Mode P | Bukti P3 (baseline drift-nol bersih) | 1 |
| **E-08** | Efek parameter uncertainty (outer loop) pada lebar pita | Menguji H4 | 3 |
| **E-09** | Ablation C0→C5 pada coverage walk-forward | Aturan "bayar tiket" | 3 |
| **E-10** | Edge kecil yang ditanam: berapa data untuk membuktikannya? **Dipakai menentukan ambang kecukupan data (OI-19)** | Kebutuhan sampel | 2 |
| **E-11** | Ensemble disagreement antar-generator | Model risk | 3 |
| **E-12** | Benchmark kecepatan: 10k/100k/1M path; loop vs vectorized vs Numba; 1/2/3/4 worker; GPU sebagai pembanding | Anggaran komputasi di i3-10105 / 16 GB / RTX 2060 | 2 |
| **E-13** | **Per-trade vs blok waktu** pada ledger hedging nyata: seberapa jauh per-trade meremehkan P(DD>X%) | Membuktikan keputusan D-19 | 3 |
| **E-14** | **Stabilitas `k*`** terhadap N, panjang blok (×0,5/×1/×2), panjang riwayat (1 vs 3–5 tahun), frekuensi bucket | Seberapa kokoh jawaban bisnis #1 | 2 |
| **E-15** | **Audit ekstraksi MT5**: rekonsiliasi ledger rakitan dengan laporan terminal (jumlah posisi, total P&L, komisi/swap), cek kelengkapan riwayat, offset/DST waktu server, nilai `trade_mode`, deal tipe balance, dan **distribusi lot per magic** (bahan definisi "fix lot") | Membuktikan Bagian 7.4, 7.12–7.14 pada data nyata. **Dikerjakan paling dulu** | 1 |
| **E-16** | Uji pagar panel: apakah rentang valid (16.4) menghasilkan hasil wajar, dan apakah run log menangkap pencarian konfigurasi berlebihan | Finalisasi OI-27 | 3 |
| **E-17** | **Estimasi floating vs kenyataan**: bandingkan `equity_close`/`equity_worst` estimasi dengan equity terminal atau rekaman Recorder pada periode yang sama; ukur bias drawdown maksimum | OI-13, OI-25; toleransi dibekukan setelahnya | 2 |
| **E-18** | **Deteksi sizing pada ledger nyata**: distribusi `lot_cv`, Spearman, rasio setelah rugi/untung per magic; tetapkan definisi operasional "fix lot" dan ambang; stabilitas klasifikasi antar-jendela | OI-11 | 1 |
| **E-19** | **Counterfactual vs as-traded pada EA nyata**: untuk magic DYNAMIC, bandingkan `k*` counterfactual dan as-traded (dan hasil kemudian bila ada); putuskan apakah replay aturan lot perlu dibuka | OI-11 | 3 |
| **E-20** | **Kebijakan edge**: sensitivitas `s0` (0,25 / 0,5 / 1,0), urutan `k*` pada ledger nyata, kalibrasi `shrink` pada walk-forward | OI-26 | 2 |
| **E-21** | **End-to-end di Windows**: `spawn` multiprocessing identik antar jumlah worker, MT5 API, WebUI di peramban sungguhan, kompilasi dan uji Recorder EA, pembaca rekaman | — | 1–2 |

---

## 20. Risiko dan Failure Modes

| Risiko | Gejala | Mitigasi |
|---|---|---|
| **Garbage in** | Hasil presisi tapi salah | P2; sensitivitas (V5); ensemble (V6) |
| **Feedback loop / overfit halus** | Hasil simulasi dipakai menyetel strategi lalu disimulasi ulang di data sama | P10; pisahkan data kalibrasi vs evaluasi |
| **Multiple testing** | Banyak kondisi/konfigurasi dicoba, sebagian tampak bagus kebetulan | Run log + hash konfigurasi; validasi out-of-sample; koreksi |
| **Cherry-picking via GUI** | Tombol diputar sampai report enak | 3 level, pagar, pencatatan otomatis, ambang terkunci (P16) |
| **Ambang digeser setelah melihat hasil** | Validasi/gerbang kehilangan makna | Pembekuan beserta hash dan tanggal (13.3, P14) |
| **Non-stasioneritas** | Parameter berubah; model basi | Status validity; walk-forward; deteksi rezim |
| **Look-ahead dalam kalibrasi** | Coverage terlihat bagus palsu | Kalibrasi hanya data sebelum titik forecast |
| **Edge in-sample overstated (Mode L)** | `k*` terlalu optimistis karena mean historis ikut terbawa | Kebijakan edge tiga lapis (10.4); `k*` per kebijakan + `edge_dependence`; headline `shrink`/`zero` |
| **Per-trade bootstrap meremehkan risiko** | Drawdown lebih rendah dari nyata pada ledger tumpang tindih | Blok waktu default; E-13 |
| **Drawdown mengambang tak tertangkap** | Ekuitas intraposisi lebih dalam dari P&L tertutup | Estimasi MTM dari bar berlabel `ESTIMATE` (7.15); Recorder EA ke depan; rekonsiliasi di E-17 |
| **Pencampuran strategi/versi** | Kolam bootstrap tidak homogen | `strategy_id`, segmentasi versi (OI-23), diagnostik homogenitas |
| **Ledger sintetis dianggap bukti** | False precision | `data_origin`, tidak dicampur, gerbang WAIT |
| **Kontaminasi operasi balance** | Deposit/withdrawal terhitung P&L | Deal tipe balance dikeluarkan dan dicatat; modal referensi eksplisit (7.13) |
| **Riwayat terpotong broker** | Sampel lebih sedikit dari dikira | Cek rentang aktual; flag di report |
| **Waktu server MT5 / DST** | Batas hari bucket bergeser; akhir pekan salah | Auto-detect + override; tiga aturan termasuk DST (7.14); E-15 |
| **Nonlinearitas eksposur** | `k` linier tidak berlaku (lot minimum, slippage, margin) | Peringatan; lot manual tanpa batas atas dengan peringatan broker/margin/lot besar (D-27); OI-22 |
| **Sampel terlalu sedikit** | Bootstrap tak representatif | Gate kecukupan bertingkat per strategi |
| **Ekor diremehkan** | Persentil 99 noisy / optimis | EVT; N besar; rare-event; laporkan sampel ekor |
| **Lonjakan tidak realistis (vol explosion)** | Langkah ekstrem tak masuk akal | Sanity bound + hitung pelanggaran (18.4) |
| **False precision** | CI sempit menutupi model error | `warnings`; CI ≠ model error (12.3) |
| **Cherry-picking seed** | Memilih seed enak | Seed dicatat; laporkan multi-seed |
| **Salah baca sebagai sinyal** | Report dipakai menebak arah | `usage_scope`; gerbang = izin risiko (15) |
| **Intrabar ambiguity** | SL/TP mana duluan tak diketahui | Tick atau asumsi eksplisit (OI-13) |
| **Nondeterminisme multiproses** | Hasil beda antar jumlah worker | Seed per draw; uji reproducibility (Windows: belum diuji) |
| **Kompleksitas berlebih** | Banyak parameter → input error naik | Ablation (10.3) |
| **Risiko akun total tak terwakili** | Simbol lain dan margin bersama diabaikan | `scope.covers_other_symbols = false` ditulis eksplisit |
| **EA menaikkan lot setelah rugi** | Bootstrap mentah meremehkan ekor; taksiran per riwayat tidak stabil | `sizing_diagnostics`; headline → `zero`; `tail_reliability`; counterfactual berlabel dan tidak boleh PASS (7.12, 10.5) |
| **Counterfactual dibaca sebagai risiko EA** | `k*` kecil tampak aman padahal hanya risiko sinyal | `scope.risk_scope` di report; gerbang WAIT (D-26) |
| **Salah klasifikasi sizing** | Ambang sementara (🟦) keliru pada EA tertentu | Deklarasi pengguna dicek terhadap bukti; mismatch = peringatan; E-15/E-18 |
| **Bias estimasi floating** | Bar M15 tidak memuat urutan intrabar; kurs/contract size keliru | Konservatif di bar buka/tutup; label `ESTIMATE`; E-17 |
| **Recorder EA mengganggu terminal** | Berkas membesar, I/O saat terminal sibuk | Pasif, interval ≥ 5 detik, tanpa order; **belum dikompilasi** (E-21) |
| **Panel WebUI disalahgunakan** | Akses dari jaringan atau halaman web lain | Bind `127.0.0.1`; cek `Host`; header `X-MC-Lab`; satu job (16.8) |
| **"FINAL" dibaca sebagai "terbukti"** | Angka default dianggap tervalidasi | Catatan kejujuran, penanda 🟦, change-control (21.4) |
| **Parameter menyimpang antar komponen** | Form, validator, dan CLI tidak sinkron | Satu skema (P20, Bagian 16) |
| **Pipeline ringkas dikira penuh** | Hasil end-to-end dianggap sudah lolos V1/V3 | 17.29 tertulis tanpa nested loop paralel dan tanpa V1/V3 (8.3) |

---

## 21. Open Items dan Change-Control

### 21.1 Status ringkas

| Status | Item |
|---|---|
| ✅ Terkunci (desain selesai) | OI-01..OI-10, OI-11, OI-15, OI-16, OI-17, OI-20, OI-21, OI-23, OI-26 |
| 🟦 Terkunci, **nilai angka menunggu eksperimen** | OI-12, OI-13, OI-18, OI-19, OI-22, OI-24, OI-25, OI-27 (+ `s0` dan ambang deteksi sizing di bawah OI-26 / OI-11) |
| ⏸ Ditunda dengan pemicu | OI-14 (penanganan rezim); replay aturan lot (bagian dari OI-11) |

Tidak ada Open Item yang berstatus "terbuka tanpa arah". Yang tersisa adalah **angka** (🟦) atau **fitur yang sengaja belum dibangun** (⏸), masing-masing dengan eksperimen atau pemicu yang tertulis.

### 21.2 Apa yang masih menunggu, dibuktikan oleh apa, dan kapan dibuka ulang

| Item | Yang menunggu | Dibuktikan oleh | Fase | Pemicu buka-ulang |
|---|---|---|---|---|
| OI-11 | Ambang deteksi sizing (`cv_near_fixed` 0,05 · `rho_abs` 0,20 · `rho_p` 0,01 · rasio 1,25 · `min_positions` 30) dan definisi operasional "fix lot" dari data nyata | **E-15, E-18** | 1 | Klasifikasi tidak stabil pada ledger nyata |
| OI-11 | Replay aturan lot EA (rekonstruksi martingale) ⏸ | **E-19** | 3+ | Counterfactual terbukti terlalu optimistis atau as-traded terlalu tidak stabil |
| OI-12 | Granularitas kondisioning biaya; cost-hurdle (Mode P) | Eksperimen Mode P (H5) | 3 | Biaya demo ≠ live sehingga satu model tak cukup |
| OI-13 | Seberapa konservatif asumsi intrabar (`floating_worst`) | **E-17** | 2 | Bias estimasi melampaui toleransi beku |
| OI-14 ⏸ | HMM / bucket volatilitas | V3 | 4 | Walk-forward coverage gagal terkonsentrasi di satu rezim |
| OI-18 | Seberapa besar perbaikan kalibrasi cukup (ablation) | **E-09** (setelah Fase 1–2) | 3 | Dibekukan sebelum Fase 4 |
| OI-19 | Ambang gate kecukupan data (REJECT / LOW_CONFIDENCE / NORMAL) | **E-10, E-14** | 2 | — (ditetapkan, bukan ditebak) |
| OI-20 | Kecocokan offset/DST broker dengan aturan | **E-15** | 1 | Tidak cocok dengan satu pun aturan |
| OI-22 | Batas peringatan lot besar; rentang `k` wajar; linearitas P&L per lot | **E-14** | 2 | P&L per lot tidak berskala linier |
| OI-24 | Pengaruh frekuensi bucket (1H/4H) | **E-14** | 2 | Sensitivitas besar terhadap bucket |
| OI-25 | Bias estimasi floating terhadap equity nyata | **E-17** | 2 | Bias melampaui toleransi beku |
| OI-26 | `s0` (prior skeptis) dan kalibrasi `shrink` | **E-20** | 2–3 | `shrink` salah kalibrasi sistematis pada walk-forward |
| OI-27 | Rentang pagar panel | **E-16** | 3 | Rentang menghasilkan hasil tak wajar |
| Teknis | Perilaku `spawn` Windows, MT5 API, WebUI, Recorder EA nyata | **E-21** | 1–2 | Kegagalan pada Windows/terminal |

### 21.3 Kondisi yang sudah tertutup dan dipakai oleh item lain

- OI-15 (multi-instrumen): **tidak dibuka**, satu simbol per run (D-20).
- "Ledger dari satu atau beberapa strategi": **beberapa strategi**, lewat `strategy_id`, blok waktu pada aliran satu simbol, dan atribusi per strategi (Bagian 7). Per magic, sizing dideteksi sendiri (7.12).
- Lab **tidak pernah terhubung ke EA pihak ketiga** (D-36): semua keputusan yang membutuhkan "kendali EA" berada di luar lingkup selamanya, bukan ditunda.
- Horizon default = hari (D-38) mengunci D-10.
- Mode lot manual: minimum 0,01, **tanpa maksimum** (D-27).
- Keputusan lapisan Forecast (D-43 dst.) dan Open Items OI-28 dst. berada di **Addendum A01**; register Bagian 2 dan 21 dokumen ini sengaja **tidak diperluas** agar baseline FINAL tetap utuh.

### 21.4 Change-control: bagaimana keputusan terkunci boleh berubah

"Final" di dokumen ini berarti **desain terkunci**, bukan **terbukti**. Kunci tetap dapat dibuka, tetapi hanya lewat jalur di bawah, agar perubahan didorong **bukti baru**, bukan selera atau hasil yang kebetulan enak.

**Tiga kelas perubahan.**

| Kelas | Contoh | Syarat | Versi |
|---|---|---|---|
| **A — Pengisian nilai 🟦** | Menetapkan `s0`, ambang deteksi sizing, ambang kecukupan data setelah eksperimennya selesai | Hasil eksperimen terlampir; **tercatat sebelum** evaluasi data nyata Fase 4 | Patch dokumen (`1.0.x`) |
| **B — Buka ulang keputusan terkunci** | Mengganti kebijakan headline, mengubah aturan gerbang, mengubah definisi `k*` | **Pemicu tertulis** (21.2 atau yang baru) **dan** bukti baru (eksperimen/uji yang gagal) | Minor (`1.x.0`) + catatan keputusan |
| **C — Ubah kontrak** | Menghapus/mengubah arti field report atau parameter skema | Kelas B **ditambah** migrasi konsumen | Skema mayor (`mc-report/1.0`) dan dokumen mayor |

**Aturan yang tidak boleh dilanggar (turunan P14).**

1. **Ambang yang sudah dibekukan** (validasi, gerbang) **tidak boleh digeser setelah melihat hasil**. Bila perlu berubah, buat **versi ambang baru** dan evaluasi di **data baru**; versi lama tidak dihapus.
2. **Dilarang membuka ulang karena hasil tidak enak.** "`k*` terlalu kecil" bukan pemicu; "walk-forward menunjukkan `k*` terlalu optimistis" adalah pemicu.
3. Setiap pembukaan kunci menghasilkan **catatan keputusan** (ADR singkat): tanggal, ID keputusan, pemicu, bukti, alternatif yang ditolak, dampak pada skema/kode/uji.
4. Perubahan skema `mc-params` atau `mc-report` mengikuti aturan stabilitas (14.7): menambah field = minor; menghapus/mengubah arti = mayor.
5. Perubahan kode yang menyentuh invarian (18.6) wajib menjalankan ulang uji invarian dan V7–V12.
6. Pemilik proyek yang memutuskan; Claude atau kolaborator lain **mengusulkan** dengan bukti.

**Format catatan keputusan (usulan).**

```
ADR-NNN  <judul>
Tanggal  : YYYY-MM-DD
Mengubah : D-xx / OI-xx / bagian dokumen
Pemicu   : <kutip pemicu di 21.2 atau tulis pemicu baru>
Bukti    : <eksperimen / uji / run-id, hash konfigurasi>
Ditolak  : <alternatif dan alasan>
Dampak   : <skema | kode | uji | konsumen>
Status   : DIUSULKAN | DISETUJUI | DITOLAK
```

---

## 22. Glosarium

| Istilah | Arti |
|---|---|
| **Path / scenario / trajectory** | Satu realisasi simulasi dari awal sampai akhir horizon |
| **Monte Carlo (MC)** | Estimasi lewat sampling acak berulang |
| **PRNG / Seed** | Generator pseudo-acak deterministik / nilai awalnya (menentukan reproducibility) |
| **LLN / CLT** | Law of Large Numbers / Central Limit Theorem |
| **Sampling error** | Error karena jumlah path terbatas (turun dengan N) |
| **Model / input error** | Error karena asumsi/data salah (tidak turun dengan N) |
| **Bootstrap / Block bootstrap** | Resample dengan pengembalian / resample potongan berurutan |
| **Stationary bootstrap** | Block bootstrap dengan panjang blok geometrik acak |
| **Deal vs posisi** | Deal = satu transaksi di riwayat MT5; posisi = deal masuk + deal(-deal) keluar dengan `position_id` yang sama |
| **Magic number** | Identitas numerik EA/strategi pada order MT5 (0 = manual) |
| **Hedging account** | Tipe akun MT5 yang mengizinkan posisi berlawanan terbuka bersamaan di satu simbol |
| **`strategy_id`** | Identitas teknis strategi: magic number (+ simbol) (+ versi) |
| **Blok waktu (time bucket)** | Interval waktu (default 1 hari) tempat P&L terealisasi diagregasi; unit resample default Mode L |
| **Faktor eksposur `k`** | Ukuran eksposur dalam simulasi: **= ukuran lot** pada data per lot (`reference_lot = 1,0`); kelipatan lot median historis pada as-traded (7.12.5) |
| **`k*`** | Faktor eksposur terbesar dengan batas atas CI P(DD > X%) ≤ α |
| **Common random numbers** | Memakai kumpulan path acak yang sama untuk membandingkan beberapa konfigurasi |
| **Data origin** | Penanda asal ledger: `real` atau `synthetic` |
| **Sufficiency tier** | Tingkat kecukupan data: REJECT / LOW_CONFIDENCE / NORMAL (atau UNCALIBRATED) |
| **MAE/MFE** | Max adverse / favorable excursion: pergerakan paling merugikan / menguntungkan selama posisi terbuka |
| **FHS** | Filtered Historical Simulation: model volatilitas + bootstrap residual terstandarisasi |
| **GARCH / GJR / EGARCH** | Keluarga model volatilitas bersyarat; GJR dan EGARCH menambah asimetri |
| **Student-t / skewed-t** | Distribusi ekor tebal / ekor tebal + miring |
| **EVT / POT / GPD** | Extreme Value Theory / Peaks-Over-Threshold / Generalized Pareto Distribution |
| **VaR / ES (CVaR)** | Value at Risk / Expected Shortfall |
| **Parameter uncertainty** | Ketidakpastian pada parameter/data hasil kalibrasi (outer loop) |
| **Batch means** | CI dihitung dari rata-rata per outer draw agar korelasi dalam draw tidak diabaikan |
| **Model risk** | Risiko model salah; diukur dari selisih antar-model/konfigurasi |
| **Coverage / PIT / Kupiec POF** | Proporsi realisasi dalam pita / probability integral transform / uji proportion-of-failures |
| **Known-Truth Lab** | Lingkungan sintetis dengan kebenaran diketahui untuk menguji metode |
| **Ablation** | Menguji kontribusi komponen dengan menambah/menghapusnya satu per satu |
| **Gerbang izin risiko** | Script konsumen yang menurunkan PASS/WAIT dari report (v0.3); izin risiko, bukan sinyal arah. Gerbang v0.4 (Addendum A01) menambah LONG/SHORT di atasnya |
| **Pembekuan ambang** | Menetapkan ambang validasi/gerbang sebelum melihat hasil dan mengunci perubahannya |
| **Direction-blind (baseline)** | Hasil tak bergantung pada arah posisi bila drift nol; dipakai sebagai null hypothesis bagi klaim arah |
| **Mode F** | Lapisan Forecast (Addendum A01): probabilitas arah terkalibrasi, EV per setup, audit arah EA; dinilai terhadap baseline drift-nol |
| **Volatility drag** | Penurunan pertumbuhan median akibat volatilitas (−σ²/2) |
| **GIL / spawn** | Global Interpreter Lock Python (membatasi threading CPU-bound) / metode pembuatan proses di Windows |
| **FIX LOT / DYNAMIC LOT** | Mode lot per `strategy_id`: lot tetap vs lot berubah; pilihan pengguna dicek terhadap bukti data (7.12) |
| **As-traded / counterfactual** | Sub-pilihan DYNAMIC LOT: P&L apa adanya vs P&L per lot dengan lot tetap; counterfactual hanya menjawab risiko sinyal |
| **`risk_scope`** | Cakupan jawaban report: risiko EA asli vs `signal_only_counterfactual`; counterfactual tidak boleh PASS |
| **`tail_reliability`** | RELIABLE / UNRELIABLE: apakah ekor `k*` dapat dipercaya untuk sizing yang ada |
| **`reference_lot`** | Lot yang sesuai `k = 1`; 1,0 pada data per lot, lot median historis pada as-traded |
| **Kebijakan edge** | `retain` / `shrink` / `shrink_point` / `zero` / `custom`: bagaimana rata-rata P&L in-sample diperlakukan di Mode L (10.4) |
| **Shrinkage satu arah** | Penarikan rata-rata ke nol menurut kuatnya bukti, hanya boleh menurunkan nilai pusat |
| **`edge_dependence`** | NONE / PARTIAL / RETAIN_ONLY / EXCEEDS_ALL: seberapa bergantung keamanan eksposur live pada edge historis |
| **Operasi balance** | Deposit/withdrawal (deal tipe balance); dikeluarkan dari P&L |
| **Modal referensi** | Basis modal eksplisit untuk menghitung drawdown persen |
| **`account_mode`** | demo / live; terpisah dari `data_origin` (real / synthetic) |
| **Waktu server** | Zona waktu broker (offset/DST); bucket harian mengikuti hari server (7.14) |
| **Drawdown mengambang** | Rugi belum terealisasi selama posisi terbuka; diestimasi dari bar M15 atau direkam Recorder EA |
| **MTM (mark-to-market)** | Penilaian posisi terbuka pada harga pasar; dasar estimasi floating |
| **Recorder EA** | EA pasif milik pemilik proyek yang merekam equity/posisi ke berkas; tidak pernah mengirim order |
| **E1 / E2 / E3** | Lab Core (engine + CLI) / Data Connector (membaca riwayat) / WebUI panel kontrol (8.0) |
| **Panel kontrol** | WebUI vanilla di `127.0.0.1`: tombol, field, telemetry log, journal; tanpa chart |
| **SSE** | Server-Sent Events: aliran telemetry satu arah dari server ke peramban |
| **Journal** | `journal.jsonl`: satu baris per job, termasuk yang gagal |
| **Change-control** | Aturan kapan dan bagaimana keputusan terkunci boleh dibuka ulang (21.4) |
| **🟦** | Desain terkunci, nilai angka menunggu eksperimen |

---

## 23. Referensi Konsep

Daftar nama dan tahun untuk membantu pencarian lanjutan (**verifikasi sebelum dikutip secara formal**):

- Metropolis & Ulam (1949) — "The Monte Carlo Method".
- Efron (1979) — bootstrap; Künsch (1989) — block bootstrap.
- Politis & Romano (1994) — stationary bootstrap; Politis & White (2004) — pemilihan panjang blok otomatis.
- Bollerslev (1986) — GARCH; Glosten–Jagannathan–Runkle (1993) — GJR-GARCH; Nelson (1991) — EGARCH; Hansen (1994) — skewed-t.
- Barone-Adesi, Giannopoulos & Vosper (1999) — Filtered Historical Simulation.
- Pickands; Balkema & de Haan — dasar teorema Peaks-Over-Threshold/GPD.
- Parkinson (1980); Garman & Klass (1980) — estimator volatilitas berbasis range/OHLC.
- Kupiec (1995); Christoffersen (1998) — uji coverage/independence untuk VaR.
- Wilson (1927) — interval kepercayaan untuk proporsi.
- Sobol — urutan low-discrepancy (Quasi-Monte Carlo).
- Patton, Politis & White (2009) — koreksi pada pemilihan panjang blok otomatis.
- James & Stein (1961); Efron & Morris (1975) — shrinkage ke nol (dasar gagasan di 10.4).
- Jensen (1906) — pertidaksamaan Jensen (efek varians drift pada ekor, 10.4).
- Bailey & López de Prado (2014) — Deflated Sharpe Ratio (multiple testing pada evaluasi strategi).

---

## 24. Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| v1.1.0 | 2026-12-07 | **Errata pembingkaian (kelas A, tanpa mengubah isi lapisan risiko).** (1) "Direction-blind" dan "drift nol" dibaca ulang sebagai **baseline / null hypothesis**, bukan larangan atau "sengaja dikosongkan" (P3, 3.1, 3.2, 7.8, 10.4, glosarium). (2) Prediksi arah **bukan lagi non-goal absolut**: dipindah ke lapisan Forecast (Mode F) di Addendum A01 (0, 1.3, D-01, D-24). (3) Penunjuk ke Addendum A01 di header, daftar isi, 14, 15, 17.9, 21.3. (4) Catatan kejujuran butir 7. Tidak ada perubahan kode, skema, ambang, atau angka. |
| v1.0.0 | 2026-12-04 | **FINAL (baseline desain).** (1) Register keputusan diperluas: D-25..D-42 dan kesimpulan final **OI-11..OI-27** dengan status ✅/🟦/⏸ dan pemicu buka-ulang (Bagian 2, 21). (2) **Sizing per strategi**: FIX LOT / DYNAMIC LOT, `sizing_diagnostics`, `risk_scope`, `tail_reliability`, lot manual min 0,01 tanpa maksimum, `k` = lot via normalisasi per lot (7.12, 17.20, 17.22). (3) **Operasi balance**, **waktu server** (auto-detect + override + DST), **estimasi drawdown mengambang** dari M15 + Recorder EA pasif, **mode akun demo/live** (7.13–7.16). (4) **Tiga ekosistem** E1/E2/E3 dengan kontrak berkas (8.0, 7.17). (5) **Kebijakan edge tiga lapis** dengan shrinkage satu arah, `k*` per kebijakan, `edge_dependence` (10.4) + temuan: `shrink` dengan draw tidak dijamin terurut terhadap `zero`. (6) Ilustrasi Known-Truth sizing (10.5) dan jalur MTM berselang-seling (10.6). (7) **Report JSON v0.3** dan **gerbang v0.3** (11 skenario + uji lot→k) (Bagian 14–15). (8) **Panel kontrol WebUI** vanilla berbasis **skema parameter tunggal** + validator server + keamanan lokal (Bagian 16). (9) Kode baru teruji: sizing, edge, lot↔k, balance, waktu server, floating/MTM, validator, server WebUI, pipeline end-to-end + CLI, demo martingale; kerangka Recorder EA MQL5 (**belum dikompilasi**) (Bagian 17). (10) Validasi V8–V12, eksperimen E-17..E-21, risiko baru, glosarium, dan **change-control** (Bagian 13, 19–22, 21.4). (11) **Koreksi dari pengujian:** invarian urutan `k*` hanya berlaku untuk varian titik (didokumentasikan, bukan diperbaiki); uji WebUI sempat flaky karena elemen hasil lama dan diperbaiki di skrip uji; asumsi `suggest_reference_capital` diuji pada kasus jendela memuat pendanaan awal. |
| v0.2.0-draft | 2026-12-01 | **DRAFT 02.** (1) Tambah **Register Keputusan** OI-01..OI-10 dan kesimpulan per item (Bagian 2). (2) Bagian **Arsitektur Data dan Ledger** baru: ekstraksi MT5, `strategy_id`, tag, pooling, perakitan deal→posisi, blok waktu untuk akun hedging/multi-posisi, gate kecukupan bertingkat, aturan ledger sintetis, lingkup satu simbol (Bagian 7). (3) Mode L dan P **paralel dengan backbone bersama** (Bagian 6). (4) Model volatilitas default GARCH(1,1) + dropdown GJR/EGARCH + opsi skewed-t; panjang blok otomatis + sensitivitas (Bagian 9). (5) **Exposure analysis dan `k*`** sebagai jawaban pertanyaan bisnis #1 (Bagian 10–11). (6) Skema JSON **v0.2** multi-baris dengan blok `scope`, `config`, `ledger`, `exposure_analysis` (Bagian 14). (7) Bagian baru **Konsumen Report: Gerbang Izin Risiko** dan **Parameter GUI** (Bagian 15–16). (8) Kode baru yang teruji: block length, kontes model, perakitan ledger, overlap, bucket, sufficiency, homogenitas, exposure curve + solver `k*`, nested paralel, hash konfigurasi, penulis JSON, gate (Bagian 17). (9) Roadmap, eksperimen (E-13..E-16), risiko, dan Open Items diperbarui; OI-01..10 dan OI-15 tertutup, OI-19..OI-27 baru (Bagian 19–21). (10) **Koreksi bug** dari pengujian: agregasi bucket sempat membuang P&L akhir pekan; diperbaiki (geser ke Senin) dan dijaga uji invarian. |
| v0.1.0-draft | 2026-11-30 | Draft awal: fondasi, input, pipeline, metodologi Smart Hybrid H-1, validasi, kontrak JSON, kode contoh, roadmap, risiko, open items |

*Dokumen ini adalah baseline desain FINAL v1.1.0: lengkap dan terkunci, **bukan terbukti**. Angka bertanda 🟦 menunggu eksperimen; perubahan hanya lewat change-control (Bagian 21.4).*
