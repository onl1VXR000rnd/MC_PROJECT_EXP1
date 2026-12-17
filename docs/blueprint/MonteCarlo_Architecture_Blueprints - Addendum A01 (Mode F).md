# Monte Carlo Simulation Lab — Addendum A01: Lapisan Forecast (Mode F)

| Field | Nilai |
|---|---|
| Dokumen | `MonteCarlo_Architecture_Blueprints - Addendum A01 (Mode F).md` |
| Versi | **A01 v1.0.0** (pendamping `MonteCarlo_Architecture_Blueprints (FINAL).md` **v1.1.0**) |
| Tanggal | 2026-12-07 |
| Status | **Desain lapisan Forecast yang dibekukan sebagai baseline, bukan terbukti.** Keputusan D-43..D-58 disetujui pemilik proyek 2026-12-07. Angka bertanda 🟦 menunggu eksperimen E-22..E-28 dan dibekukan sebelum Fase 4. **Belum ada eksperimen pada data nyata.** |
| Hubungan dengan FINAL | **Menambah** (lapisan 2: ramalan arah), **tidak membongkar** lapisan 1 (risk engine). Bila ada pertentangan teks, **Addendum A01 menang** (A1) |
| Ruang lingkup | Murni R&D Python. Tidak ada integrasi ke TradingOS atau sistem lain; tidak ada pengiriman order dari lab (D-36 tetap) |
| Bahasa | Indonesia; istilah teknis tetap dalam bahasa Inggris |
| Skema | Report `mc-report/0.4.0` (aditif atas 0.3.0) · Parameter `mc-params/0.4.0` (24 parameter tambahan, kompatibel mundur) · Blok `forecast/0.1.0` |
| Kode teruji | Python 3.13, numpy, scipy, pandas pada **data sintetis** (A9). Bukan hasil riset dan bukan bukti pada data nyata |

> **Catatan kejujuran dokumen ini.** Baca sebelum memakai angka atau kode apa pun di sini.
> 1. **"Disetujui" ≠ "terbukti".** Desain Mode F lengkap dan terkunci, tetapi *belum pernah melihat data milik pemilik proyek*. Semua ambang 🟦 adalah titik awal yang harus ditetapkan oleh E-22..E-28 dan dibekukan sebelum Fase 4.
> 2. **Hasil yang paling mungkin untuk sebagian besar EA dan model sederhana adalah `NOT_DEMONSTRATED`.** Itu bukan kegagalan sistem; itu pembacaan jujur bahwa belum ada bukti arah. Sebuah lab yang selalu menjawab "ada edge" justru yang rusak.
> 3. **Uji dengan 27 EA = 27 hipotesis sekaligus.** Tanpa koreksi *multiple testing* (A7.4) beberapa EA pasti tampak "berbakat" karena kebetulan. Koreksi FDR bukan opsional.
> 4. **Daya statistik terbatas.** Dengan ~600 entri per EA (~±400 independen), hit-rate 58% terdeteksi hampir pasti, 56% sekitar 70%, 54% hanya sekitar 22% (A7.5, simulasi sintetis). Edge kecil memang tidak akan terlihat; itu batas matematika, bukan kelemahan implementasi.
> 5. **Belum diuji:** perilaku pada data MT5 nyata (E-22), fitur indikator (belum dirancang, OI-30), model GARCH-FHS untuk probabilitas arah, kalibrasi kipas pada data nyata (E-27), dan seluruh jalur *shadow forward* (E-25).
> 6. **Aturan emas lapisan ini:** ramalan arah **tidak pernah** melonggarkan batas risiko `k*`. Arah hanya boleh menambah keputusan, tidak pernah mengurangi pagar (A6, invarian I-1).
> 7. Semua angka pada contoh JSON adalah **placeholder ilustrasi**.

**Legenda status:** sama dengan FINAL — `[DECIDED]` · ✅ terkunci · 🟦 desain terkunci, **angka menunggu eksperimen** · ⏸ ditunda dengan **pemicu** · `[PROPOSED]` usulan yang masih dapat diubah lewat change-control (FINAL 21.4).

---

## Daftar Isi

- A0. Ringkasan Eksekutif
- A1. Aturan Prioritas, Cakupan, dan Versi
- A2. Register Keputusan Baru (D-43 s/d D-58) dan Open Items (OI-28 s/d OI-35)
- A3. Fondasi: Baseline, Sumber Drift, Kalibrasi, dan Bukti
- A4. Desain Mode F: Pipeline, Fitur, Walk-forward, Kipas, EV per Setup, Biaya
- A5. Kontrak: Report `mc-report/0.4.0`, `usage_scope`, dan Parameter
- A6. Gerbang v0.4: LONG / SHORT / WAIT
- A7. Audit Arah EA dari Riwayat Deal
- A8. Status Skill, Bukti Forward, dan Pencabutan
- A9. Contoh Kode (teruji pada data sintetis)
- A10. Roadmap Mode F dan Katalog Eksperimen E-22..E-28
- A11. Risiko dan Failure Modes Tambahan
- A12. Open Items: Status, Pembuktian, Pemicu
- A13. Catatan Menuju PRD (ditunda)
- A14. Glosarium Tambahan
- A15. Changelog

---

## A0. Ringkasan Eksekutif

**Apa ini.** Tambahan desain yang menjadikan Monte Carlo Lab **dua lapis**:

| Lapis | Pertanyaan | Status |
|---|---|---|
| **1. Risk layer** (FINAL v1.1.0) | *Berapa lot maksimum supaya P(DD > X%) ≤ α?* | Terkunci, terdesain dan kodenya teruji (sintetis) |
| **2. Forecast layer / Mode F** (dokumen ini) | *Seberapa besar peluang harga naik atau turun, dan **apakah itu lebih baik dari baseline drift-nol**?* | Desain terkunci; **dibangun setelah risk engine**; slot di report dan gerbang dicadangkan sekarang |

**Mengapa ada.** Pemilik proyek menolak mesin yang hanya "memberi batas" tanpa pernah berani bicara arah. Pembingkaian FINAL v1.0.0 ("direction-blind", "sengaja dikosongkan") ternyata mencampur fakta matematis dengan larangan desain. Addendum ini memisahkan keduanya:

- **Fakta tetap:** tanpa drift, P(TP sebelum SL) hanya bergantung geometri jarak. Itu **baseline / null hypothesis**, bukan larangan.
- **Larangan dicabut:** lab boleh (dan akan) meramal arah, **dengan satu syarat**: setiap klaim arah harus mengalahkan baseline itu **di luar sampel**, dengan probabilitas yang **terkalibrasi**. Standar kita adalah **kalibrasi, bukan validitas 100%**. Tidak ada ramalan yang 100% valid; yang ada ialah ramalan yang jujur soal seberapa sering ia benar.

**Apa yang dihasilkan Mode F (rancangan):**

| Keluaran | Isi |
|---|---|
| Kipas jalur (fan) | Kuantil return untuk horizon 1/3/5 hari (GARCH-t / FHS), dengan cakupan out-of-sample |
| `P(naik)` dan `P(sentuh level)` | Selalu dengan **sumber drift eksplisit**: `zero`, `shrunk_historical`, `signal_conditional`, atau `scenario` (stres, tidak dipakai gerbang) |
| EV per setup | `P(TP dulu)`, EV kotor, EV bersih setelah biaya, **break-even cost**, jalur kontrol zero-drift |
| Audit arah EA | Dari riwayat deal 27 EA: apakah *sisi* entri EA memprediksi gerak harga lebih baik dari kebetulan (permutasi + FDR) |
| Status `directional_skill` | `INSUFFICIENT_DATA` · `NOT_DEMONSTRATED` · `HISTORICALLY_SUPPORTED` · `DEMONSTRATED` · `REVOKED` |
| Gerbang v0.4 | **LONG / SHORT / WAIT**; arah hanya keluar bila skill `DEMONSTRATED` **dan** izin risiko PASS **dan** ramalan segar **dan** EV bersih positif setelah biaya stres |

**Keputusan yang paling berat pengaruhnya (D-50).** Pemilik proyek menyetujui bahwa LONG/SHORT **boleh memengaruhi keputusan live**. Dijaga oleh tiga pagar: syarat `DEMONSTRATED` (bukti out-of-sample + bukti forward demo), izin risiko lapis 1 yang tidak pernah dilonggarkan, dan prinsip bahwa **lab tidak pernah mengirim order** (skrip konsumen atau proyek utama yang membaca report).

**Urutan kerja.**

```mermaid
flowchart LR
    R["Risk engine (FINAL, Fase 0-5)"] --> F0["F0: slot skema (sekarang)"]
    F0 --> F1["F1: Audit arah EA (E-22)"]
    F1 --> F2["F2: Baseline statistik (E-24)"]
    F2 --> F3["F3: Indikator (OI-30)"]
    F3 --> F4["F4: Shadow forward (E-25)"]
    F4 --> F5["F5: Gerbang v0.4 aktif di demo"]
```

---

## A1. Aturan Prioritas, Cakupan, dan Versi

### A1.1 Aturan prioritas

1. **Addendum A01 menang** bila bertentangan dengan FINAL pada hal yang **diubah secara eksplisit** di A2 (tabel "Mengubah").
2. Hal yang **tidak** disebut di A2 tetap diatur FINAL. Addendum tidak membuka ulang keputusan FINAL (`k*`, kebijakan edge, sizing, ledger, waktu server, WebUI, tiga ekosistem).
3. FINAL v1.1.0 hanya **menunjuk** ke Addendum dan mengoreksi pembingkaian; semua nomor bagian FINAL tetap.
4. Penomoran lanjut: keputusan **D-43..D-58**, open items **OI-28..OI-35**, eksperimen **E-22..E-28**, bagian dokumen ini diawali **A**. Rujukan ke FINAL ditulis "FINAL x.y".

### A1.2 Yang berubah dan yang tidak

| Area | Status |
|---|---|
| Metodologi risk layer (bootstrap blok waktu, kebijakan edge, EVT, floating, sizing) | **Tidak berubah** |
| Gerbang v0.3 (izin risiko) | **Tidak berubah**; menjadi lapisan 1 di gerbang v0.4 |
| Report `mc-report/0.3.0` | **Diperluas aditif** → `0.4.0` (FINAL 14.7: menambah field = minor) |
| Parameter `mc-params/0.3.0` | **Diperluas aditif** → `0.4.0`; config lama tetap valid |
| Pembingkaian "direction-blind", "sengaja dikosongkan" | **Dikoreksi** (FINAL v1.1.0 dan D-44, D-45) |
| Non-goal "prediksi arah" | **Dicabut** untuk lapisan Forecast (D-44); tetap benar untuk risk layer |
| D-36 (lab tidak terhubung ke EA, tidak mengirim order) | **Tetap penuh** (D-52, D-50) |

### A1.3 Hubungan dengan fase FINAL

Mode F **dibangun setelah risk engine** (D-54). Satu-satunya pekerjaan yang boleh lebih awal adalah **F0 (slot skema)** dan **audit arah EA (F1)**, karena F1 hanya memakai ekstraksi deal dan bar yang sudah divalidasi E-15 dan tidak menyentuh pipeline risiko.


---

## A2. Register Keputusan Baru (D-43 s/d D-58) dan Open Items (OI-28 s/d OI-35)

### A2.1 Tabel keputusan

Kolom **Asal**: *User* = diputuskan pemilik proyek · *Delegasi* = diputuskan Claude atas delegasi pemilik proyek, lalu disetujui · *Usulan* = titik awal yang diterima. Kolom **Mengubah** menandai teks FINAL yang digantikan.

| ID | Keputusan | Mengubah | Status | Asal |
|---|---|---|---|---|
| D-43 | Mesin = **dua lapis**: **Risk layer** (FINAL) dan **Forecast layer / Mode F** (dokumen ini). Lapisan 2 tidak mengubah lapisan 1; keluarannya masuk blok `forecast` di report dan field arah di gerbang | FINAL 0, 3.1 | ✅ `[DECIDED]` | User |
| D-44 | Standar ramalan = **kalibrasi, bukan validitas 100%**. Prediksi arah **bukan non-goal** untuk lapisan Forecast. D-01 dibaca: lapisan risiko = audit/risk engine; ramalan arah = lapisan terpisah yang wajib **membuktikan diri**. Pengambilan risiko besar sah; **α adalah dial selera risiko pemilik proyek** | D-01, FINAL 1.3, P3 | ✅ `[DECIDED]` | User |
| D-45 | **Drift nol = baseline / null hypothesis**, bukan "sengaja dikosongkan". Setiap klaim arah wajib mengalahkan baseline drift-nol **di luar sampel**. Mode L tetap mempertahankan edge lewat kebijakan `retain/shrink/zero` (FINAL 10.4) | FINAL P3, 3.1, 7.8, 10.4 | ✅ `[DECIDED]` | User |
| D-46 | Setiap `P(naik)` dan `P(sentuh level)` membawa **`drift_source` eksplisit**: `zero` · `shrunk_historical` · `signal_conditional` · `scenario` (**stres**, diberi label, **ditolak** gerbang sebagai dasar keputusan) | — | ✅ `[DECIDED]` | User + Delegasi |
| D-47 | **Urutan sumber sinyal yang dievaluasi:** (1) **audit arah EA** dari riwayat deal 27 EA; (2) **model baseline statistik** sederhana; (3) **indikator** (OI-30). Tiap sumber melewati standar bukti yang sama (D-49) | — | ✅ urutan · ⏸ indikator | User (delegasi urutan) |
| D-48 | **Horizon:** harian (1D) utama dengan 1/3/5 hari; audit EA mengikuti **median lama posisi** tiap EA (`median_holding`); intraday (<1D) ditunda (OI-35) | — | ✅ `[DECIDED]` | Delegasi |
| D-49 | **Metrik bukti** (🟦 dibekukan sebelum Fase 4): **BSS terhadap baseline drift-nol dan frekuensi dasar, out-of-sample, batas bawah CI95 > 0**; **kalibrasi** slope ≈ 0,8–1,2 + tabel reliabilitas; **uji permutasi + koreksi FDR** lintas hipotesis; **sampel efektif** (`n_eff`) setelah tumpang tindih horizon. Acuan daya: ≈ 600 independen untuk 55% vs 50% (daya 80%, satu sisi 5%), ≈ 1.700 untuk 53% | — | ✅ desain · 🟦 ambang | User (delegasi detail) |
| D-50 | **LONG/SHORT boleh langsung memengaruhi keputusan live**, lewat **gerbang v0.4**: arah hanya keluar bila `directional_skill = DEMONSTRATED` ∧ izin risiko lapis 1 = PASS (eksposur ≤ `k*`) ∧ ramalan segar ∧ EV bersih setelah biaya stres > batas; selain itu **WAIT**. **Lab tidak pernah mengirim order** (D-36): skrip konsumen atau proyek utama yang membaca report. **Periode forward di akun demo dihitung sebagai bukti kalibrasi** | FINAL D-24 (diperluas), 3.2 | ✅ `[DECIDED]` | User |
| D-51 | **Biaya:** spread dari kolom `spread` bar MT5; komisi dan swap diamati dari deal; slippage = parameter + **pengali stres** (awal ×1,5 🟦); `account_mode` demo dilabeli; report memuat **break-even cost** | FINAL D-40 (diperinci) | ✅ desain · 🟦 angka | Delegasi (disetujui) |
| D-52 | **Audit arah EA tidak menghubungkan lab ke EA.** Lab hanya membaca riwayat deal (magic, sisi, waktu buka) dan bar harga; D-36 berlaku penuh. Yang diukur: *apakah sisi entri EA membawa informasi arah*, bukan perintah apa pun ke EA | — | ✅ `[DECIDED]` | User + Delegasi |
| D-53 | **Status klaim arah** `directional_skill`: `INSUFFICIENT_DATA` · `NOT_DEMONSTRATED` · `HISTORICALLY_SUPPORTED` (lolos uji historis, forward belum cukup) · `DEMONSTRATED` (lolos + forward ≥ `forward_n_min` tidak memburuk) · `REVOKED` (forward terbukti memburuk). Hanya `DEMONSTRATED` yang lolos gerbang | — | ✅ desain · 🟦 ambang | Delegasi (disetujui) |
| D-54 | Mode F **dibangun setelah risk engine**. Sekarang hanya **slot yang dicadangkan**: blok `forecast` di report (`NOT_AVAILABLE` bila belum ada) dan field arah di gerbang. Audit EA (F1) boleh lebih awal karena hanya membaca deal dan bar | — | ✅ `[DECIDED]` | User |
| D-55 | **EV per setup memakai jalur kontrol drift-nol** pada grid dan bilangan acak yang sama (*common random numbers*); `ev_excess = ev_kotor − ev_kontrol` membuang bias diskretisasi dan fill. SL diisi di harga bar pertama yang menembus (gap merugikan ikut), TP diisi di level (gap menguntungkan diabaikan) | — | ✅ `[DECIDED]` | Delegasi |
| D-56 | **OOP hibrid:** dataclass untuk data, **fungsi murni** untuk komputasi, Protocol/abstract class **hanya** untuk `Connector`, `Generator`, `EdgePolicy` (dan `SignalSource` untuk Mode F). Tidak ada hierarki kelas dalam | FINAL 8 (catatan) | ✅ `[DECIDED]` | User + Delegasi |
| D-57 | **WebUI** tetap vanilla (HTML/CSS/JS, tanpa library, tanpa chart), tampilan boleh **tema gelap modern yang bersih**; panel Forecast hanya teks: status skill, `p_up`, `ev_net_r_stress`, alasan WAIT | FINAL D-37 (visual) | ✅ `[DECIDED]` | User |
| D-58 | **PRD ditunda** dan nanti **per-milestone**; basis kode tidak diserahkan ke coding agent sekaligus. Urutan milestone (usulan): M1 Lab Core + CLI + skema + validator + gerbang pada `file_import` → M2 WebUI terhubung → M3 Connector MT5 + E-15 → M4 Recorder EA → M5 fase eksperimen → M6 Mode F (A13) | — | ⏸ `[PROPOSED]` | User (menunda) + Delegasi |

### A2.2 Catatan keputusan perubahan (ADR) atas FINAL

```
ADR-001  Pembingkaian arah: dari "larangan" menjadi "baseline yang harus dikalahkan"
Tanggal  : 2026-12-07
Mengubah : D-01 (pembacaan), FINAL 1.3 (non-goal prediksi arah), P3, 3.1, 3.2, 7.8 butir 6, 10.4, glosarium
Pemicu   : Pemilik proyek menunjukkan bahwa kalimat "sengaja dikosongkan / buta arah" menyiratkan larangan desain,
           padahal fakta matematisnya hanya "tanpa drift tidak ada keunggulan arah" (baseline). Ini kelas A (pembingkaian).
Bukti    : Logika P(TP dulu) = d_SL/(d_TP+d_SL) tetap benar; yang salah adalah kesimpulan "lab dilarang bicara arah".
Ditolak  : (1) Membiarkan teks lama dan menambah addendum saja: pembaca baru akan membaca larangan.
           (2) Mengubah Mode P agar default drift != 0: melanggar P4 (baseline harus bersih).
Dampak   : Teks FINAL (errata v1.1.0). Tidak ada perubahan skema, kode, ambang, atau angka.
Status   : DISETUJUI
```

```
ADR-002  Gerbang diperluas: v0.3 (izin risiko) menjadi lapisan 1 dari v0.4 (arah)
Tanggal  : 2026-12-07
Mengubah : D-24 (PASS/WAIT = izin risiko, bukan sinyal) -> diperluas, bukan dihapus
Pemicu   : Keputusan pemilik proyek D-50: LONG/SHORT boleh memengaruhi keputusan live.
Bukti    : Uji gerbang v0.4 F1-F12 (A6.4) + invarian: lapisan arah tidak pernah melonggarkan lapisan risiko.
Ditolak  : (1) Menaruh teks LONG/SHORT di dalam report: melanggar P15 (report bebas keputusan).
           (2) Mengizinkan LONG/SHORT tanpa status DEMONSTRATED: membuka jalan ilusi edge.
Dampak   : Skrip gerbang baru (v0.4) membungkus v0.3; report 0.4.0 (aditif); konsumen v0.3 tetap berjalan.
Status   : DISETUJUI
```

### A2.3 Kesimpulan per Open Item baru

#### OI-28 — Ambang skill arah 🟦
- **Isi:** `bss_ci_low_min` 0,0 · `slope` 0,8–1,2 · `fdr_q` 0,10 · `n_eff_min` 600 (model) · `n_eff_min_ea` 250 · `forward_n_min` 100.
- **Dibuktikan oleh:** E-22 (distribusi n_eff dan daya pada EA nyata), E-23 (kebenaran-diketahui: daya dan false-positive), E-24.
- **Dibekukan:** sebelum Fase 4, bersama ambang FINAL (P14). Setelah itu hanya versi ambang baru pada data baru.

#### OI-29 — Harga entry dan horizon audit EA 🟦
- **Isi:** harga entry = bar M15 yang memuat waktu buka posisi (tidak melihat bar sesudahnya); horizon = `median_holding` per EA (konversi ke bar M15), alternatif `fixed`.
- **Dibuktikan oleh:** E-22 (stabilitas hasil terhadap horizon ×0,5/×1/×2).
- **Pemicu buka-ulang:** kesimpulan audit berbalik hanya karena pilihan horizon.

#### OI-30 — Fitur model baseline dan kelas indikator ⏸/🟦
- **Isi:** model baseline = regresi logistik ridge pada fitur return lampau dan volatilitas realisasi yang **dibekukan** sebelum evaluasi; indikator teknikal = kelas fitur yang ditambahkan **belakangan** dan dinilai dengan standar sama.
- **Aturan:** himpunan fitur dibekukan dan dicatat (hash) sebelum melihat hasil OOS; mencoba banyak fitur = *multiple testing* yang dihitung (A11).
- **Pemicu:** E-22 selesai dan baseline E-24 punya hasil.

#### OI-31 — Aturan gerbang arah 🟦
- **Isi:** `min_p_edge` 0,03 · `min_ev_net_r_stress` 0,0 · `max_forecast_age_min` 1440.
- **Dibuktikan oleh:** E-25 (shadow forward: apakah keputusan LONG/SHORT historis menghasilkan EV bersih positif).

#### OI-32 — Slippage dan pengali stres 🟦
- **Isi:** slippage awal 0 (dilabeli optimistis) + pengali stres ×1,5; diganti nilai teramati dari deal.
- **Dibuktikan oleh:** E-26.

#### OI-33 — Kalibrasi kipas 🟦
- **Isi:** cakupan out-of-sample kuantil GARCH-t/FHS untuk 1/3/5 hari; kriteria: cakupan nominal 90% jatuh dalam pita yang ditetapkan setelah E-27.
- **Dibuktikan oleh:** E-27.

#### OI-34 — Aturan bukti forward ⏸
- **Isi:** berapa lama periode forward, apakah bukti akun demo berlaku untuk live, kapan `REVOKED` dibuka kembali.
- **Pemicu:** E-25 mengumpulkan ≥ 100 ramalan forward, atau akun live dipakai.

#### OI-35 — Horizon intraday dan lainnya ⏸
- **Isi:** horizon < 1D, > 5D, multi-simbol (tetap D-20), pembobotan antar-EA.
- **Pemicu:** Mode F harian mencapai `DEMONSTRATED` pada ≥ 1 sumber.


---

## A3. Fondasi: Baseline, Sumber Drift, Kalibrasi, dan Bukti

### A3.1 Baseline drift-nol: titik acuan, bukan larangan

Untuk harga dengan drift nol dan monitoring kontinu (FINAL 3.1):

$$P(\text{TP duluan}) = \frac{d_{SL}}{d_{TP} + d_{SL}}, \qquad \mathbb{E}[\text{P\&L}] = 0 \;(\text{sebelum biaya})$$

Artinya, **jika tidak ada informasi tambahan**, BUY dan SELL identik dan tidak ada keunggulan. Itu persis definisi *null hypothesis*. Konsekuensinya bukan "jangan meramal", melainkan:

> **Keunggulan arah hanya bisa berasal dari drift atau sinyal yang terbukti.** Maka setiap ramalan diukur terhadap baseline ini, dan klaim "ada edge" harus lolos uji yang bisa gagal.

Dua pembanding dipakai (keduanya dilaporkan):

| Pembanding | Definisi | Mengapa |
|---|---|---|
| **Drift-nol murni** | `P(naik) = 0,5` untuk horizon pendek | Null hypothesis teoretis |
| **Frekuensi dasar (klimatologi)** | Proporsi hari naik pada jendela latih | Lebih jujur: sudah memuat drift historis (emas yang naik bertahun-tahun akan menang melawan 0,5 tanpa informasi apa pun) |

`skill_status` mensyaratkan batas bawah CI BSS **> 0 terhadap keduanya** (`bss_ci` dan `bss_ci_drift_zero`, A9.2).

### A3.2 Sumber drift: setiap angka wajib berlabel

Satu ramalan selalu menyatakan dari mana drift yang dipakainya:

| `drift_source` | Arti | Boleh jadi dasar keputusan gerbang? |
|---|---|---|
| `zero` | Baseline. Kipas simetris; `P(naik)≈0,5` | Tidak ada informasi arah → arah tidak keluar |
| `shrunk_historical` | Rata-rata historis yang disusutkan satu arah ke nol (prinsip FINAL 10.4) | Hanya bila skill `DEMONSTRATED` |
| `signal_conditional` | Drift dikondisikan pada sinyal model/EA yang lolos bukti | Ya, bila `DEMONSTRATED` |
| `scenario` | "Bagaimana jika drift = +x" untuk uji stres | **Tidak.** Label `scenario` ditolak gerbang (`drift_source_scenario`) |

Skenario berguna untuk bertanya "seberapa sensitif EV terhadap drift?", tetapi tidak boleh menyamar sebagai ramalan.

### A3.3 Kalibrasi, bukan validitas 100%

Tidak ada ramalan yang selalu benar. Standar yang masuk akal ialah **kalibrasi**: dari semua kejadian yang diberi peluang 60%, sekitar 60% benar-benar terjadi. Analogi prakiraan cuaca: "hujan 70%" tidak salah ketika hari itu cerah; ia salah bila **dari semua hari berprediksi 70%, hujannya jauh dari 70%**.

Untuk pemilik proyek yang berselera risiko tinggi: kalibrasi **justru** yang memungkinkan mengambil risiko besar dengan sadar. Probabilitas yang jujur ("55%, bukan 80%") menentukan lot yang masuk akal; probabilitas yang membengkak membunuh akun. α (batas P(DD>X%)) adalah dial selera risiko, bukan hukum alam (FINAL D-07); Mode F memberi dial itu masukan yang jujur.

**Tiga pertanyaan** yang harus dijawab bukti, secara terpisah:

| Pertanyaan | Alat | Lolos bila |
|---|---|---|
| Apakah ramalan **lebih baik dari baseline**? | Brier Skill Score (BSS) out-of-sample | Batas bawah CI95 > 0 |
| Apakah ramalan **jujur soal seberapa yakin**? | Kemiringan dan intersep kalibrasi, tabel reliabilitas | Kemiringan dalam 0,8–1,2 (🟦) |
| Apakah hasilnya **bukan kebetulan** dari banyak percobaan? | Uji permutasi + FDR, `n_eff` | `p_adj ≤ q` dan `n_eff ≥ minimum` |

### A3.4 Metrik

**Brier score** (galat kuadrat probabilitas) dan **Brier Skill Score** terhadap pembanding `p_ref`:

$$B = \frac{1}{n}\sum_{i}(p_i - y_i)^2, \qquad \text{BSS} = 1 - \frac{B_{\text{model}}}{B_{\text{ref}}}$$

BSS > 0: model mengalahkan pembanding. Dengan `p_ref = 0,5`, `B_ref = 0,25`. **Skor yang proper** dipilih karena memberi insentif melaporkan probabilitas yang jujur (berbeda dengan akurasi arah mentah).

**Kalibrasi logistik** (rekalibrasi Cox):

$$\text{logit}\,P(y=1) = a + b\cdot \text{logit}(p)$$

Terkalibrasi sempurna: `a = 0`, `b = 1`. `b < 1`: terlalu percaya diri; `b > 1`: terlalu ragu. Sanity test (A9.8): `b = 1,03` untuk probabilitas terkalibrasi, `b = 0,52` bila logit dilipatgandakan (overconfident).

**Tabel reliabilitas** (contoh bentuk keluaran; angka ilustrasi):

```
 bin       n    p_mean  freq
 0.4-0.5   210  0.46    0.47
 0.5-0.6   530  0.54    0.54
 0.6-0.7   160  0.63    0.61
```

**CI untuk BSS** memakai *moving-block bootstrap* dengan panjang blok ≥ horizon, supaya ketergantungan akibat hasil yang tumpang tindih ikut terbawa.

### A3.5 Sampel efektif dan daya

Hasil harian dengan horizon `h` hari **tumpang tindih**: ramalan hari ke-t dan t+1 berbagi hampir seluruh hasilnya. Jumlah observasi **independen** kira-kira `n / h`, bukan `n`. Untuk audit EA, `n_eff` = jumlah blok horizon berbeda yang memuat entri (A9.4).

Ukuran sampel independen untuk mendeteksi hit-rate `p₁` terhadap `p₀` (satu sisi, galat tipe I `α`, daya `1−β`, pendekatan normal):

$$n = \left(\frac{z_{1-\alpha}\sqrt{p_0 q_0} + z_{1-\beta}\sqrt{p_1 q_1}}{p_1 - p_0}\right)^2$$

| Hit-rate sebenarnya | `n` independen (α = 5% satu sisi, daya 80%, `p₀ = 0,5`) |
|---|---|
| 55% | **617** (teruji A9.8) |
| 53% | **1.716** |

Pada ~500–1000 posisi/tahun per portofolio (dan jauh lebih sedikit per EA), **edge kecil memang tidak terdeteksi dalam setahun**. Itu sebabnya `INSUFFICIENT_DATA` adalah status resmi, bukan kegagalan.

### A3.6 Uji permutasi dan koreksi banyak hipotesis

Untuk audit arah EA: statistik uji = rata-rata (sisi × return maju) atas semua entri. Dua *null* dipakai, `p` = yang **lebih besar** (konservatif):

1. **Acak sisi** antar-entri pada waktu entri yang sama (memutus hubungan sisi–gerak, mempertahankan waktu).
2. **Geser waktu** melingkar dengan sisi sama (memutus hubungan waktu–harga, mempertahankan pengelompokan sisi dan proporsi BUY/SELL).

Karena ada 27 EA × beberapa horizon, `p` dikoreksi dengan **Benjamini–Hochberg** (FDR `q = 0,10` 🟦). Contoh uji (A9.8, sintetis): lima EA acak murni dan satu EA berketerampilan 58% → hanya yang terakhir ditolak setelah koreksi (`p_adj = 0,03`); false-positive empiris pada α = 5% terukur 6% (200 EA acak).

### A3.7 Tiga lapis bukti

```mermaid
flowchart LR
    H["Historis out-of-sample: BSS, kalibrasi, permutasi, FDR"] --> HS["HISTORICALLY_SUPPORTED"]
    HS --> F["Forward (demo): >= forward_n_min ramalan tanpa pemburukan"]
    F --> D["DEMONSTRATED"]
    D --> L["Live: bukti tambahan (OI-34)"]
```

Lolos historis **tidak cukup** untuk gerbang: ia hanya `HISTORICALLY_SUPPORTED`. Bukti forward (D-50: periode demo dihitung) adalah penentu, karena memutus kemungkinan bahwa seluruh pencarian historis (fitur, horizon, EA) kebetulan menemukan pola.


---

## A4. Desain Mode F: Pipeline, Fitur, Walk-forward, Kipas, EV per Setup, Biaya

### A4.1 Pipeline

```mermaid
flowchart TB
    D1["Bar M15 (spread) + riwayat deal (FINAL 7)"] --> AGG["Agregasi ke bar harian menurut hari server (D-32)"]
    AGG --> LAB["Label: arah return maju h hari"]
    AGG --> FEA["Fitur beku (hash dicatat)"]
    FEA --> WF["Walk-forward + purge + embargo (A4.4)"]
    LAB --> WF
    WF --> P["P(naik) OOS + p_ref"]
    P --> SC["Skor: BSS, kalibrasi, CI blok"]
    D1 --> EA["Audit arah EA (A7)"]
    SC --> ST["skill_status (A8)"]
    EA --> ST
    P --> FAN["Kipas + P(sentuh) + EV per setup (A4.5-A4.6)"]
    ST --> FC["Blok forecast di report 0.4.0 (A5)"]
    FAN --> FC
    FC --> G["Gerbang v0.4 (A6)"]
```

### A4.2 Data, label, dan aturan anti-bocoran

| Hal | Aturan |
|---|---|
| Sumber | Bar M15 yang sama dengan lapisan risiko (FINAL 7); agregasi harian menurut **hari server** (D-32) |
| Label `y` (model) | `y = 1` bila return maju dari **open bar berikutnya** sampai **close akhir horizon** > 0. Horizon `h` ∈ {1, 3, 5} hari (D-48) |
| Informasi | Fitur pada waktu `t` hanya memakai data **sampai close `t`**. Tidak ada fitur yang dihitung dari bar setelah `t` |
| Waktu keputusan | Ramalan dibuat setelah close `t`, berlaku untuk open `t+1` (menghindari "membeli di harga yang sudah lewat") |
| Biaya | Dihitung di langkah EV (A4.6), **bukan** di label |
| Kontaminasi | Data uji tidak pernah dipakai memilih fitur, horizon, atau ambang. Pemilihan dilakukan di data latih; evaluasi sekali pada uji (P14) |

### A4.3 Model baseline

Sengaja **sederhana**: regresi logistik dengan penalti ridge pada beberapa fitur bergulir, distandardisasi memakai statistik **data latih saja**.

| Item | Nilai awal | Status |
|---|---|---|
| Fitur | `ret_1d`, rata-rata `ret` 5 hari, rasio volatilitas realisasi 5/20 hari | 🟦 dibekukan sebelum evaluasi, di-hash ke `signal.features_hash` |
| Penalti ridge `l2` | 1,0 | 🟦 |
| Pembanding `p_ref` | Frekuensi dasar jendela latih (dan 0,5 terpisah) | ✅ |
| Kelas lain (indikator, GARCH-FHS untuk arah) | Belakangan, **dengan standar bukti yang sama** | ⏸ OI-30 |

Model sederhana dipilih karena (a) edge harian sangat kecil sehingga model kaya hanya menambah *overfit*, dan (b) bila model sederhana pun tidak mengalahkan baseline, model kompleks tidak berhak dicoba (P6: kompleksitas harus membayar tiket).

### A4.4 Walk-forward dengan purge dan embargo

Label horizon `h` pada sampel latih `i` memakai harga sampai `i+h`. Jika `i+h` jatuh di periode uji, label latih sudah "melihat" masa uji. Maka latih berhenti lebih awal:

```
waktu  ->  0 .................. s-h-e ........ s ................ s+step
           [ latih: i <= s-h-e ][ purge h ][ emb e ][ uji: s .. s+step ]
```

- **Purge** = `h` hari terakhir sebelum uji dibuang dari latih.
- **Embargo** = `e` hari tambahan (`forecast.walk_forward.embargo_days`, awal 1) sebagai pengaman fitur bergulir.
- Latih **melebar** (expanding), uji maju `step` hari (awal 20); latih minimum 500 hari (🟦).
- Hanya ramalan **out-of-sample** yang masuk skor. Pada uji sanity (A9.8): model tanpa sinyal pada `h = 5` memberi BSS CI mencakup nol; fitur yang disuap label maju sengaja (*canary*) memberi BSS > 0,5, membuktikan uji memang bisa menangkap bocoran.

### A4.5 Kipas jalur dan P(sentuh level)

| Elemen | Metode | Catatan |
|---|---|---|
| Kuantil return 1/3/5 hari | GARCH(1,1) Student-t + FHS (FINAL 10) pada Mode P | Kipas = ketidakpastian harga, **bukan** klaim arah |
| `P(sentuh level)` | Simulasi jalur (A4.6) dengan `drift_source` eksplisit | Dengan `zero` hasilnya simetris |
| Kalibrasi kipas | Cakupan OOS kuantil (E-27) | Disimpan di `fan.coverage_oos` |

Kipas berguna sendirian (menyadari lebar ketidakpastian dan menetapkan SL/TP realistis) walau skill arah belum terbukti.

### A4.6 EV per setup: dari jalur ke angka yang bisa dipakai

Setup = `(entry, TP, SL, sisi)`. Dari jalur log-return simulasi dihitung:

- `p_tp`, `p_sl`, `p_timeout` (TP dan SL pada bar yang sama dianggap **SL dulu**).
- **Fill:** TP diisi di level (gap menguntungkan diabaikan); SL diisi di **harga bar pertama yang menembus** (gap merugikan ikut). Konservatif secara sengaja.
- **Jalur kontrol:** jalur drift-nol pada grid **dan bilangan acak yang sama** (*common random numbers*). `ev_excess = ev_kotor − ev_kontrol` membuang bias diskretisasi (pada uji sintetis: bias grid mentah −0,0386 satuan harga untuk TP 2 / SL 1, jadi bukan nol meski drift nol).
- `ev_net = ev_excess − cost`; `ev_net_stress = ev_excess − cost × stress` (awal ×1,5); `ev_net_r = ev_net / SL` (satuan R).
- **`break_even_cost = ev_excess`**: biaya round-turn tertinggi yang masih menyisakan EV ≥ 0. Report menampilkannya supaya pemilik proyek menilai sendiri (biaya demo ≠ live).

Hasil uji sintetis (A9.8): tanpa drift, `ev_excess` BUY dan SELL ≈ 0 (galat Monte Carlo ≈ ±0,04); dengan drift positif kecil `3·10⁻⁵` per langkah, BUY `+0,179`, SELL `−0,171`; biaya besar membuat EV bersih negatif walau `break_even_cost` positif. Itu perilaku yang diharapkan: **arah tanpa drift tidak menghasilkan EV, dan biaya bisa menelan edge kecil**.

### A4.7 Biaya

| Komponen | Sumber | Catatan |
|---|---|---|
| Spread | Kolom `spread` bar MT5 (kondisional sesi bila perlu) | Berubah-ubah; bukan konstanta |
| Komisi | Diamati dari deal (FINAL D-22) | Per lot, round-turn |
| Swap | Diamati dari deal | Relevan untuk horizon > 1 hari |
| Slippage | Parameter `forecast.costs.slippage_price`, awal 0 (**dilabeli optimistis**), diganti nilai teramati (E-26) | |
| Stres | `stress_multiplier` awal 1,5 (🟦) | Gerbang memakai `ev_net_r_stress` |
| `account_mode` | `demo`/`live` dilabeli di blok `costs` | Biaya demo belum tentu sama dengan live (D-34) |

### A4.8 Sumber sinyal: antarmuka OOP hibrid

Mode F memakai satu antarmuka kecil (D-56): `SignalSource` menerima data dan mengembalikan **bukti** (struktur yang sama: `n_eff`, BSS/CI atau `mean_signed_return`, `p_adj`, kalibrasi bila ada) lalu fungsi murni `skill_status` / `ea_skill_status` menurunkan status. Implementasi awal: `EaAuditSource` (A7) dan `ModelSource` (A4.3). Indikator kelak menjadi `SignalSource` ketiga tanpa mengubah gerbang.


---

## A5. Kontrak: Report `mc-report/0.4.0`, `usage_scope`, dan Parameter

### A5.1 Prinsip perluasan (mengikuti FINAL 14.7)

- **Aditif:** `mc-report/0.4.0` = 0.3.0 + blok `forecast` + perubahan isi `usage_scope`. Tidak ada field lama yang dihapus atau berubah arti. Konsumen v0.3 (gerbang lapis 1) **tetap berjalan** dan mengabaikan blok baru.
- **Report tetap bebas keputusan (P15):** tidak ada teks LONG/SHORT/WAIT di report. Blok `forecast` memuat angka dan status bukti; keputusan diturunkan skrip gerbang (A6).
- **Slot selalu ada:** bila Mode F tidak dijalankan, `forecast = {"status": "NOT_AVAILABLE", "reason": "mode_f_not_enabled"}`. Gerbang membacanya sebagai `forecast_missing` → WAIT.

### A5.2 Field yang berubah di luar blok `forecast`

```json
{
  "schema_version": "mc-report/0.4.0",
  "usage_scope": {
    "intended_use": [
      "risk_estimation",
      "exposure_bounds",
      "robustness_audit",
      "direction_forecast"
    ],
    "not_for": [
      "order_execution",
      "unvalidated_direction_claims"
    ],
    "direction_information": "model",
    "_note": "direction_forecast hanya sah bila forecast.directional_skill.status = DEMONSTRATED. Selain itu isi 'intended_use' TANPA direction_forecast, isi 'not_for' dengan 'direction_prediction' dan 'entry_signal', dan direction_information = 'none' atau 'ea_audit'."
  }
}
```

**Aturan `usage_scope`:**

| Kondisi | `intended_use` | `not_for` | `direction_information` |
|---|---|---|---|
| Mode F tidak ada / `NOT_AVAILABLE` | `risk_estimation`, `exposure_bounds`, `robustness_audit` | `direction_prediction`, `entry_signal` | `none` |
| Ada audit EA, skill belum `DEMONSTRATED` | idem | `direction_prediction`, `entry_signal` | `ea_audit` |
| `directional_skill.status = DEMONSTRATED` | + `direction_forecast` | `order_execution`, `unvalidated_direction_claims` | `model` atau `ea_audit` sesuai `source` |

Report yang menandai `direction_forecast` padahal skill belum `DEMONSTRATED` **gagal validator** (A9).

### A5.3 Blok `forecast` (contoh; angka placeholder)

```json
{
  "_note": "Placeholder ilustrasi. Blok ini aditif terhadap v0.3 (14.7). Bila Mode F tidak dijalankan: {\"status\": \"NOT_AVAILABLE\", \"reason\": \"mode_f_not_enabled\"}.",
  "schema": "forecast/0.1.0",
  "status": "OK",
  "symbol": "XAUUSD",
  "as_of": "2026-12-07T08:00:00Z",
  "valid_until": "2026-12-08T08:00:00Z",
  "horizon": {
    "primary_days": 1,
    "set_days": [
      1,
      3,
      5
    ],
    "definition": "return maju dari open bar berikutnya sampai close akhir horizon"
  },
  "drift_source": "signal_conditional",
  "baseline": {
    "name": "base_rate_and_drift_zero",
    "p_ref": 0.5,
    "note": "p_ref = frekuensi dasar jendela latih; pembanding kedua p = 0,5 (drift nol murni) dilaporkan terpisah"
  },
  "signal": {
    "model": "baseline_logit_v1",
    "p_up": 0.58,
    "p_up_ci95": [
      0.54,
      0.62
    ],
    "p_ref": 0.5,
    "features_hash": "sha256:0000placeholder"
  },
  "fan": {
    "method": "garch_t_fhs",
    "quantile_levels": [
      0.05,
      0.25,
      0.5,
      0.75,
      0.95
    ],
    "return_pct_by_horizon_days": {
      "1": [
        -1.31,
        -0.52,
        0.06,
        0.63,
        1.38
      ],
      "3": [
        -2.3,
        -0.91,
        0.12,
        1.12,
        2.41
      ],
      "5": [
        -2.98,
        -1.18,
        0.17,
        1.46,
        3.1
      ]
    },
    "coverage_oos": {
      "nominal_90": 0.88,
      "n": 520,
      "status": "PASS"
    }
  },
  "setups": {
    "LONG": {
      "entry": 2650.0,
      "tp": 24.0,
      "sl": 12.0,
      "p_tp": 0.39,
      "p_sl": 0.58,
      "p_timeout": 0.03,
      "ev_gross_control": -0.4,
      "ev_excess": 2.46,
      "cost_round_turn": 0.35,
      "ev_net": 2.11,
      "ev_net_stress": 1.93,
      "ev_net_r": 0.176,
      "ev_net_r_stress": 0.161,
      "break_even_cost": 2.46
    },
    "SHORT": {
      "entry": 2650.0,
      "tp": 24.0,
      "sl": 12.0,
      "p_tp": 0.27,
      "p_sl": 0.7,
      "p_timeout": 0.03,
      "ev_gross_control": -0.4,
      "ev_excess": -2.31,
      "cost_round_turn": 0.35,
      "ev_net": -2.66,
      "ev_net_stress": -2.83,
      "ev_net_r": -0.222,
      "ev_net_r_stress": -0.236,
      "break_even_cost": -2.31
    }
  },
  "costs": {
    "spread_source": "bar_spread_column",
    "spread_price": 0.2,
    "commission_source": "deals_observed",
    "swap_included": true,
    "commission_price": 0.05,
    "slippage_price": 0.1,
    "stress_multiplier": 1.5,
    "account_mode": "demo",
    "note": "Biaya demo belum tentu sama dengan live; break_even_cost dilaporkan agar pengguna menilai sendiri"
  },
  "directional_skill": {
    "status": "DEMONSTRATED",
    "source": "MODEL",
    "reasons": [],
    "evidence": {
      "n_eff": 900,
      "bss": 0.021,
      "bss_ci": [
        0.006,
        0.036
      ],
      "bss_ci_drift_zero": [
        0.004,
        0.034
      ],
      "calibration": {
        "slope": 0.97,
        "intercept": 0.01
      },
      "p_adj": 0.03,
      "reliability_bins": [
        {
          "bin": "0.4-0.5",
          "n": 210,
          "p_mean": 0.46,
          "freq": 0.47
        },
        {
          "bin": "0.5-0.6",
          "n": 530,
          "p_mean": 0.54,
          "freq": 0.54
        },
        {
          "bin": "0.6-0.7",
          "n": 160,
          "p_mean": 0.63,
          "freq": 0.61
        }
      ],
      "forward": {
        "n": 140,
        "bss": 0.012,
        "bss_ci": [
          -0.01,
          0.034
        ],
        "period": "2026-06-01..2026-12-06",
        "account_mode": "demo"
      }
    },
    "thresholds_status": "initial_unvalidated"
  },
  "ea_audit": [
    {
      "strategy_id": "1001:XAUUSD",
      "horizon_bars": 96,
      "n": 640,
      "n_eff": 360,
      "mean_signed_return": 0.0004,
      "hit_rate": 0.55,
      "p_value": 0.004,
      "p_adj": 0.018,
      "status": "HISTORICALLY_SUPPORTED"
    },
    {
      "strategy_id": "1002:XAUUSD",
      "horizon_bars": 32,
      "n": 710,
      "n_eff": 390,
      "mean_signed_return": -0.0001,
      "hit_rate": 0.49,
      "p_value": 0.62,
      "p_adj": 0.8,
      "status": "NOT_DEMONSTRATED"
    }
  ],
  "validation": {
    "leakage_canary": {
      "status": "PASS",
      "check": "fitur diganti label maju harus memberi BSS mendekati 1; model nyata tidak boleh"
    },
    "null_permutation": {
      "status": "PASS"
    }
  }
}
```

### A5.4 Kamus field `forecast`

| Field | Arti |
|---|---|
| `status` | `OK` · `NOT_AVAILABLE` · `DEGRADED` (sebagian komponen gagal, mis. kipas tak terkalibrasi) |
| `as_of`, `valid_until` | Waktu ramalan dibuat dan batas berlaku. Gerbang juga menolak bila umur > `max_forecast_age_min` |
| `horizon` | `primary_days`, `set_days`, dan definisi label |
| `drift_source` | `zero` · `shrunk_historical` · `signal_conditional` · `scenario` (A3.2) |
| `baseline` | Pembanding dan catatannya |
| `signal` | `p_up`, interval 95%, `p_ref`, `model`, `features_hash` |
| `fan` | Kuantil return per horizon dan `coverage_oos` |
| `setups.LONG/SHORT` | `p_tp`, `p_sl`, `p_timeout`, `ev_*`, `break_even_cost` (A4.6) |
| `costs` | Rincian biaya dan label `account_mode` |
| `directional_skill` | `status`, `source` (`MODEL` / `EA_AUDIT`), `reasons`, `evidence` (n_eff, BSS, CI, kalibrasi, `p_adj`, reliabilitas, `forward`), `thresholds_status` |
| `ea_audit` | Satu baris per EA: `strategy_id`, `horizon_bars`, `n`, `n_eff`, `mean_signed_return`, `hit_rate`, `p_value`, `p_adj`, `status` |
| `validation` | `leakage_canary` dan `null_permutation` wajib `PASS` agar status di atas `NOT_DEMONSTRATED` dipercaya |

### A5.5 Parameter tambahan `mc-params/0.4.0`

Semua parameter baru berada di bawah `forecast.*` dan **aktif hanya bila** `forecast.enabled = true` (atau induk yang relevan). Config lama tanpa blok `forecast` tetap valid dan hasilnya identik (uji A9.8). Form WebUI dibangkitkan dari skema yang sama (P20); menambah parameter = satu entri.

| Kunci | Level | Tipe | Default | Rentang / pilihan | Aktif bila | Peringatan |
|---|---|---|---|---|---|---|
| `forecast.enabled` | basic | bool | `false` | — | selalu | — |
| `forecast.source` | advanced | enum | `"ea_audit"` | ∈ ['ea_audit', 'model', 'both'] | `forecast.enabled` ∈ [True] | — |
| `forecast.primary_horizon_days` | advanced | enum | `1` | ∈ [1, 3, 5] | `forecast.enabled` ∈ [True] | — |
| `forecast.horizons_days` | advanced | int_list | `[1, 3, 5]` | min 1, max 20 | `forecast.enabled` ∈ [True] | — |
| `forecast.drift_source` | advanced | enum | `"zero"` | ∈ ['zero', 'shrunk_historical', 'signal_conditional', 'scenario'] | `forecast.enabled` ∈ [True] | Skenario = stres; gerbang v0.4 menolak sebagai dasar keputusan (D-46). |
| `forecast.model.kind` | advanced | enum | `"baseline_logit"` | ∈ ['baseline_logit', 'garch_fhs'] | `forecast.enabled` ∈ [True] | — |
| `forecast.walk_forward.train_min` | expert | int | `500` | min 250, max 5000 | `forecast.enabled` ∈ [True] | — |
| `forecast.walk_forward.step` | expert | int | `20` | min 5, max 250 | `forecast.enabled` ∈ [True] | — |
| `forecast.walk_forward.embargo_days` | expert | int | `1` | min 0, max 20 | `forecast.enabled` ∈ [True] | Embargo 0: risiko bocoran lewat fitur yang bergulir. |
| `forecast.ea_audit.n_perm` | expert | int | `2000` | min 500, max 20000 | `forecast.enabled` ∈ [True] | — |
| `forecast.ea_audit.horizon_mode` | expert | enum | `"median_holding"` | ∈ ['median_holding', 'fixed'] | `forecast.enabled` ∈ [True] | — |
| `forecast.ea_audit.horizon_fixed_bars` | expert | int | `null` | min 1, max 2000 | `forecast.ea_audit.horizon_mode` ∈ ['fixed'] | — |
| `forecast.costs.slippage_price` | advanced | float | `0.0` | min 0 | `forecast.enabled` ∈ [True] | Slippage 0 optimistis; isi dari deal (E-26) atau pakai pengali stres. |
| `forecast.costs.stress_multiplier` | advanced | float | `1.5` | min 1.0, max 5.0 | `forecast.enabled` ∈ [True] | — |
| `forecast.skill.bss_ci_low_min` | expert | float | `0.0` | min 0.0, max 0.1 | `forecast.enabled` ∈ [True] | — |
| `forecast.skill.slope_lo` | expert | float | `0.8` | min 0.5, max 1.0 | `forecast.enabled` ∈ [True] | — |
| `forecast.skill.slope_hi` | expert | float | `1.2` | min 1.0, max 1.5 | `forecast.enabled` ∈ [True] | — |
| `forecast.skill.fdr_q` | expert | float | `0.1` | min 0.01, max 0.25 | `forecast.enabled` ∈ [True] | — |
| `forecast.skill.n_eff_min` | expert | int | `600` | min 100, max 100000 | `forecast.enabled` ∈ [True] | Di bawah 600 observasi independen, hit-rate 55% vs 50% tidak terdeteksi andal (A3.5). |
| `forecast.skill.n_eff_min_ea` | expert | int | `250` | min 50, max 100000 | `forecast.enabled` ∈ [True] | — |
| `forecast.skill.forward_n_min` | expert | int | `100` | min 30, max 100000 | `forecast.enabled` ∈ [True] | — |
| `forecast.gate.min_p_edge` | expert | float | `0.03` | min 0.0, max 0.3 | `forecast.enabled` ∈ [True] | — |
| `forecast.gate.min_ev_net_r_stress` | expert | float | `0.0` | min 0.0, max 1.0 | `forecast.enabled` ∈ [True] | — |
| `forecast.gate.max_forecast_age_min` | expert | int | `1440` | min 5, max 10080 | `forecast.enabled` ∈ [True] | — |

**Fragmen skema** (digabung ke `param_schema.json` FINAL 16.10; `schema_version` menjadi `mc-params/0.4.0`):

```json
{
  "schema_addendum": "mc-params/0.4.0-additions",
  "extends": "mc-params/0.3.0",
  "params": [
    {"key": "forecast.enabled", "level": "basic", "type": "bool", "default": false, "label": "Aktifkan lapisan Forecast (Mode F)"},
    {"key": "forecast.source", "level": "advanced", "type": "enum", "default": "ea_audit", "label": "Sumber klaim arah", "choices": ["ea_audit", "model", "both"], "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.primary_horizon_days", "level": "advanced", "type": "enum", "default": 1, "label": "Horizon utama (hari)", "choices": [1, 3, 5], "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.horizons_days", "level": "advanced", "type": "int_list", "default": [1, 3, 5], "label": "Himpunan horizon (hari)", "min": 1, "max": 20, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.drift_source", "level": "advanced", "type": "enum", "default": "zero", "label": "Sumber drift untuk kipas dan P(sentuh)", "choices": ["zero", "shrunk_historical", "signal_conditional", "scenario"], "requires": {"key": "forecast.enabled", "in": [true]}, "warn": [{"op": "eq", "value": "scenario", "msg": "Skenario = stres; gerbang v0.4 menolak sebagai dasar keputusan (D-46)."}]},
    {"key": "forecast.model.kind", "level": "advanced", "type": "enum", "default": "baseline_logit", "label": "Model ramalan", "choices": ["baseline_logit", "garch_fhs"], "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.walk_forward.train_min", "level": "expert", "type": "int", "default": 500, "label": "Sampel latih minimum (hari)", "min": 250, "max": 5000, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.walk_forward.step", "level": "expert", "type": "int", "default": 20, "label": "Langkah blok uji (hari)", "min": 5, "max": 250, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.walk_forward.embargo_days", "level": "expert", "type": "int", "default": 1, "label": "Embargo setelah purge (hari)", "min": 0, "max": 20, "requires": {"key": "forecast.enabled", "in": [true]}, "warn": [{"op": "lt", "value": 1, "msg": "Embargo 0: risiko bocoran lewat fitur yang bergulir."}]},
    {"key": "forecast.ea_audit.n_perm", "level": "expert", "type": "int", "default": 2000, "label": "Jumlah permutasi", "min": 500, "max": 20000, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.ea_audit.horizon_mode", "level": "expert", "type": "enum", "default": "median_holding", "label": "Horizon audit EA", "choices": ["median_holding", "fixed"], "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.ea_audit.horizon_fixed_bars", "level": "expert", "type": "int", "default": null, "label": "Horizon tetap (bar M15)", "nullable": true, "min": 1, "max": 2000, "requires": {"key": "forecast.ea_audit.horizon_mode", "in": ["fixed"]}},
    {"key": "forecast.costs.slippage_price", "level": "advanced", "type": "float", "default": 0.0, "label": "Slippage (satuan harga, round-turn)", "min": 0, "requires": {"key": "forecast.enabled", "in": [true]}, "warn": [{"op": "eq", "value": 0, "msg": "Slippage 0 optimistis; isi dari deal (E-26) atau pakai pengali stres."}]},
    {"key": "forecast.costs.stress_multiplier", "level": "advanced", "type": "float", "default": 1.5, "label": "Pengali biaya stres", "min": 1.0, "max": 5.0, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.skill.bss_ci_low_min", "level": "expert", "type": "float", "default": 0.0, "label": "Batas bawah CI BSS minimum", "min": 0.0, "max": 0.1, "requires": {"key": "forecast.enabled", "in": [true]}, "help": "🟦 dibekukan sebelum Fase 4."},
    {"key": "forecast.skill.slope_lo", "level": "expert", "type": "float", "default": 0.8, "label": "Kemiringan kalibrasi minimum", "min": 0.5, "max": 1.0, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.skill.slope_hi", "level": "expert", "type": "float", "default": 1.2, "label": "Kemiringan kalibrasi maksimum", "min": 1.0, "max": 1.5, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.skill.fdr_q", "level": "expert", "type": "float", "default": 0.1, "label": "Tingkat FDR (Benjamini-Hochberg)", "min": 0.01, "max": 0.25, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.skill.n_eff_min", "level": "expert", "type": "int", "default": 600, "label": "n_eff minimum (model)", "min": 100, "max": 100000, "requires": {"key": "forecast.enabled", "in": [true]}, "warn": [{"op": "lt", "value": 600, "msg": "Di bawah 600 observasi independen, hit-rate 55% vs 50% tidak terdeteksi andal (A3.5)."}]},
    {"key": "forecast.skill.n_eff_min_ea", "level": "expert", "type": "int", "default": 250, "label": "n_eff minimum (audit EA)", "min": 50, "max": 100000, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.skill.forward_n_min", "level": "expert", "type": "int", "default": 100, "label": "Ramalan forward minimum untuk DEMONSTRATED", "min": 30, "max": 100000, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.gate.min_p_edge", "level": "expert", "type": "float", "default": 0.03, "label": "Selisih P(naik) minimum terhadap p_ref", "min": 0.0, "max": 0.3, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.gate.min_ev_net_r_stress", "level": "expert", "type": "float", "default": 0.0, "label": "EV bersih stres minimum (satuan R)", "min": 0.0, "max": 1.0, "requires": {"key": "forecast.enabled", "in": [true]}},
    {"key": "forecast.gate.max_forecast_age_min", "level": "expert", "type": "int", "default": 1440, "label": "Umur maksimum ramalan (menit)", "min": 5, "max": 10080, "requires": {"key": "forecast.enabled", "in": [true]}}
  ],
  "rules": [
    {"id": "forecast_horizon_fixed_requires_bars", "severity": "error", "if": {"key": "forecast.ea_audit.horizon_mode", "op": "eq", "value": "fixed"}, "then": {"key": "forecast.ea_audit.horizon_fixed_bars", "op": "notnull"}, "msg": "horizon audit EA 'fixed' wajib mengisi forecast.ea_audit.horizon_fixed_bars"},
    {"id": "forecast_model_garch_needs_note", "severity": "warning", "if": {"key": "forecast.model.kind", "op": "eq", "value": "garch_fhs"}, "then": null, "msg": "garch_fhs untuk probabilitas arah belum punya bukti; wajib lolos E-24 sebelum dipakai (OI-30)"}
  ]
}
```

**Aturan tambahan** (semantik sama dengan FINAL 16.5):

| ID | Tingkat | Aturan |
|---|---|---|
| `forecast_horizon_fixed_requires_bars` | error | Bila `forecast.ea_audit.horizon_mode = fixed`, `horizon_fixed_bars` wajib terisi |
| `forecast_model_garch_needs_note` | warning | `garch_fhs` untuk probabilitas arah belum punya bukti; wajib lolos E-24 (OI-30) |

Pagar penting yang **sengaja tidak menjadi parameter**: status skill yang diizinkan gerbang (`DEMONSTRATED` saja), larangan `scenario` sebagai dasar keputusan, dan invarian "lapis arah tidak melonggarkan lapis risiko". Itu aturan keselamatan, bukan selera.


---

## A6. Gerbang v0.4: LONG / SHORT / WAIT

### A6.1 Dua lapis, satu arah aliran

```mermaid
flowchart TB
    R["report.json 0.4.0 + keadaan live"] --> L1["Lapis 1: evaluate_gate v0.3 (izin risiko, tidak berubah)"]
    L1 -->|WAIT| W1["WAIT (alasan lapis 1)"]
    L1 -->|PASS| FC{"blok forecast ada dan OK?"}
    FC -->|tidak| W2["WAIT: forecast_missing"]
    FC -->|ya| SK{"directional_skill = DEMONSTRATED, sumber dikenal, drift bukan scenario, ramalan segar?"}
    SK -->|tidak| W3["WAIT: alasan skill / drift / stale"]
    SK -->|ya| EV{"setup arah punya |p_up - p_ref| >= min_p_edge dan EV bersih stres > batas?"}
    EV -->|tidak| W4["WAIT: no_edge_after_costs"]
    EV -->|ya| OUT["LONG atau SHORT + lot_ceiling = lot*"]
```

**Invarian keselamatan (diuji, A9.8):**

| ID | Invarian |
|---|---|
| I-1 | Lapis arah **tidak pernah melonggarkan** lapis risiko: bila lapis 1 = WAIT, keputusan = WAIT, apa pun isi `forecast` |
| I-2 | LONG/SHORT hanya bila `directional_skill.status = DEMONSTRATED` |
| I-3 | `drift_source = scenario` tidak pernah menghasilkan arah |
| I-4 | Report counterfactual (`risk_scope = signal_only_counterfactual`) tidak pernah menghasilkan arah (diwarisi lapis 1) |
| I-5 | Lot yang dipakai tidak boleh melebihi `lot_ceiling` (= `lot*` headline); gerbang mengembalikannya di `evidence` |
| I-6 | Gerbang **tidak mengirim order** (D-36, D-50): ia hanya menghitung keputusan dari berkas |

### A6.2 Aturan beku (🟦 angka; `registered_utc` dibekukan sebelum melihat hasil)

| Aturan | Nilai awal | Alasan WAIT |
|---|---|---|
| Status skill yang diizinkan | `DEMONSTRATED` | `directional_skill_<status>` (mis. `_not_demonstrated`, `_revoked`) |
| `HISTORICALLY_SUPPORTED` | tidak cukup, hanya flag | flag `skill_historical_only` |
| Sumber skill dikenal | `MODEL`, `EA_AUDIT` | `directional_skill_source_unknown` |
| Sumber drift diblokir | `scenario` | `drift_source_scenario` |
| `min_p_edge` | 0,03 | `no_edge_after_costs` |
| `min_ev_net_r_stress` | 0,0 | `no_edge_after_costs` |
| `max_forecast_age_min` | 1440 | `forecast_stale` |
| Simbol sama dengan report | wajib | `forecast_symbol_mismatch` |
| Blok `forecast` ada dan bukan `NOT_AVAILABLE` | wajib | `forecast_missing` |

Hanya sisi yang memenuhi **kedua** syarat (selisih `p_up` dengan `p_ref` searah dan ≥ `min_p_edge`, serta `ev_net_r_stress` lebih besar dari batas) yang menjadi kandidat; bila keduanya memenuhi, yang EV-nya lebih besar dipilih. Akun `demo` memberi flag (D-34), bukan WAIT.

### A6.3 Kode gerbang

Gerbang v0.4 **membungkus** `evaluate_gate` dan `RULES` dari FINAL 15 (simpan kode FINAL 15 sebagai `gate_consumer.py`). Kode lengkap di A9.7.

### A6.4 Skenario uji (terhitung dari kode di A9.7)

| # | Kondisi | Hasil | Alasan |
|---|---|---|---|
| F1 | Semua syarat terpenuhi, `p_up = 0,58`, LONG EV bersih stres +0,12 R | **LONG** | — (flag `account_mode_demo`) |
| F2 | `p_up = 0,42`, SHORT EV +0,10 R | **SHORT** | — |
| F3 | Skill `NOT_DEMONSTRATED` | WAIT | `directional_skill_not_demonstrated` (izin risiko tetap PASS) |
| F4 | Skill `HISTORICALLY_SUPPORTED` | WAIT | `directional_skill_historically_supported` + flag `skill_historical_only` |
| F5 | Lot 1,2 > `lot*` 0,83 | WAIT | `exposure_above_limit` (lapis 1) |
| F6 | Ramalan berumur ~2 hari | WAIT | `forecast_stale` |
| F7 | `drift_source = scenario` | WAIT | `drift_source_scenario` |
| F8 | EV bersih stres −0,02 R | WAIT | `no_edge_after_costs` |
| F9 | `p_up = 0,51` (selisih < 0,03) | WAIT | `no_edge_after_costs` |
| F10 | Tanpa blok `forecast` | WAIT | `forecast_missing` |
| F11 | Report counterfactual | WAIT | `risk_scope_counterfactual` (lapis 1) |
| F12 | Skill `REVOKED` | WAIT | `directional_skill_revoked` |

### A6.5 Contoh keluaran gerbang

**(a) Report contoh apa adanya**: data masih `UNCALIBRATED` dan `coverage_test` belum dijalankan, sehingga lapis 1 WAIT dan lapis arah tidak pernah dievaluasi (I-1):

```json
{
  "decision": "WAIT",
  "risk_permission": "WAIT",
  "direction": null,
  "reasons": [
    "data_uncalibrated",
    "validation_coverage_test_not_run"
  ],
  "flags": [],
  "evidence": {
    "headline_policy": "shrink",
    "k_star": 0.83,
    "lot_star": 0.83,
    "k_live": 0.6,
    "edge_dependence": "NONE",
    "live_dd": 0.08
  }
}
```

**(b) Sama, tetapi data `NORMAL`, `coverage_test` PASS, akun demo** (kondisi F1):

```json
{
  "decision": "LONG",
  "risk_permission": "PASS",
  "direction": "LONG",
  "reasons": [],
  "flags": [
    "account_mode_demo"
  ],
  "evidence": {
    "headline_policy": "shrink",
    "k_star": 0.83,
    "lot_star": 0.83,
    "k_live": 0.6,
    "edge_dependence": "NONE",
    "live_dd": 0.08,
    "directional_skill": {
      "status": "DEMONSTRATED",
      "source": "MODEL"
    },
    "forecast_age_min": 120.0,
    "p_up": 0.58,
    "ev_net_r_stress": 0.161,
    "lot_ceiling": 0.83
  }
}
```

### A6.6 Bagaimana keputusan ini "memengaruhi live" tanpa lab mengirim order

1. Lab menulis `report.json` (0.4.0).
2. **Skrip konsumen** (di luar lab; kelak bagian proyek utama) membaca report dan keadaan live, memanggil `evaluate_gate_v04`, lalu memutuskan apa yang dilakukannya (log, notifikasi, atau memberi sinyal ke EA milik pemilik proyek).
3. Lab sendiri **tidak** tahu dan **tidak** mengendalikan EA; D-36 tetap. Integrasi yang sebenarnya ditunda hingga R&D terbukti (D-03).

Karena gerbang adalah fungsi murni atas berkas, setiap keputusan dapat diaudit ulang: report, keadaan live, dan `RULES_F` yang beku menentukan hasil secara deterministik.


---

## A7. Audit Arah EA dari Riwayat Deal

### A7.1 Pertanyaan yang dijawab (dan yang tidak)

**Dijawab:** *apakah sisi (BUY/SELL) entri sebuah EA membawa informasi tentang arah harga setelahnya, lebih baik dari kebetulan?*

**Tidak dijawab:** apakah EA itu menguntungkan. Profitabilitas dipengaruhi TP/SL, lot, biaya, dan *exit*; itu urusan lapisan risiko (ledger). Audit ini mengisolasi satu hal: **informasi arah pada entri**. EA bisa punya informasi arah tetapi rugi karena keluar buruk, atau untung tanpa informasi arah (mis. karena tren panjang yang menguntungkan satu sisi).

**Kepatuhan D-36/D-52:** lab hanya membaca `waktu buka`, `sisi`, `magic` dari deal dan harga dari bar. Tidak ada koneksi ke EA, tidak ada pembacaan logika internal EA.

### A7.2 Prosedur

```mermaid
flowchart LR
    DL["Riwayat deal per magic: waktu buka, sisi"] --> J["Petakan ke bar M15 yang memuat waktu buka"]
    PX["Harga bar M15"] --> R["Return maju h bar dari bar itu"]
    J --> S["Statistik: rata-rata (sisi x return maju)"]
    R --> S
    S --> N1["Null 1: acak sisi antar-entri"]
    S --> N2["Null 2: geser waktu melingkar"]
    N1 --> P["p = max(p1, p2)"]
    N2 --> P
    P --> F["FDR lintas EA"]
    F --> ST["ea_skill_status"]
```

| Langkah | Aturan |
|---|---|
| Harga entry | Bar M15 yang **memuat** waktu buka; return dihitung dari **open/close bar itu** ke `h` bar sesudahnya. Tidak memakai bar setelah waktu buka untuk menentukan "bar entry" |
| Horizon `h` | `median_holding` tiap EA dikonversi ke bar M15 (D-48, OI-29); alternatif `fixed` |
| Statistik | Rata-rata `sisi × log-return maju` (sisi = +1 BUY, −1 SELL); juga hit-rate (tanda sama) |
| `n_eff` | Jumlah **blok horizon berbeda** yang memuat entri (entri berdekatan tidak independen) |
| Null 1 | Mengacak sisi (`rng.permuted`) pada waktu entri tetap |
| Null 2 | Menggeser seluruh waktu entri sejauh `k` bar melingkar (`k` acak ≥ `h`), sisi tetap |
| `p` | `max(p_acak_sisi, p_geser_waktu)` dengan koreksi `(1+jumlah_ekstrem)/(1+n_perm)` |
| Keluarga hipotesis | **Satu hipotesis per EA** (horizon `median_holding`). Horizon ×0,5 dan ×2 dilaporkan sebagai uji ketahanan (tanda harus sama), **tidak** dihitung sebagai temuan tambahan |
| Koreksi | Benjamini–Hochberg lintas semua EA yang diaudit, `q = 0,10` 🟦 |

### A7.3 Menafsirkan hasil

| Hasil | Arti | Konsekuensi |
|---|---|---|
| `INSUFFICIENT_DATA` | `n_eff` < 250 (🟦) | Tidak ada kesimpulan; kumpulkan data. Ini **normal** untuk EA berfrekuensi rendah |
| `NOT_DEMONSTRATED` | Tidak signifikan setelah FDR, atau rata-rata bertanda negatif | Tidak ada bukti informasi arah. **Bukan** bukti ketiadaan |
| `HISTORICALLY_SUPPORTED` | Signifikan setelah FDR, rata-rata positif, forward belum cukup | Calon; ikut *shadow forward* (A8) |
| `DEMONSTRATED` | Idem + forward ≥ 100 ramalan tidak memburuk | Boleh memasok `directional_skill` ke gerbang |
| `REVOKED` | Forward terbukti memburuk | Gerbang menolak sampai dievaluasi ulang pada data baru |

EA yang `rata-rata` negatif signifikan (sisi **berlawanan** dengan gerak) juga informatif: bukan dipakai membalik sisi, melainkan dicatat. Membalik sisi adalah hipotesis baru yang membutuhkan bukti forward sendiri dan dihitung sebagai percobaan tambahan.

### A7.4 Jebakan yang ditangani

| Jebakan | Penanganan |
|---|---|
| 27 hipotesis sekaligus | FDR (BH) wajib, daftar `family_size` ikut di report |
| Entri bergerombol (tumpang tindih) | `n_eff` berbasis blok horizon; null geser-waktu mempertahankan pengelompokan |
| EA pengikut tren di pasar yang sedang tren | Null geser-waktu dan acak-sisi sama-sama mempertahankan proporsi sisi; bila statistik hanya mencerminkan satu tren panjang, uji ketahanan antar-periode (paruh pertama vs kedua) harus sama arah |
| Memilih horizon setelah melihat hasil | Horizon utama = `median_holding`, dibekukan sebelum melihat `p` (OI-29) |
| EA diubah/versi baru di tengah riwayat | Segmentasi versi (FINAL D-42); audit per segmen |
| Survivorship (EA jelek sudah dimatikan) | Catat EA yang dihentikan; audit semua magic yang punya riwayat, bukan hanya yang aktif |

### A7.5 Daya uji empiris (simulasi sintetis, seed tetap)

Harga acak M15 selama ±2 tahun; EA sintetis dengan akurasi arah tertentu pada 700 entri (horizon 1 hari):

| Akurasi arah sebenarnya | Daya (α = 5%) | Catatan |
|---|---|---|
| 50% (tanpa informasi) | **6%** false-positive (200 EA) | Terkalibrasi, tidak liar |
| 54% | **22,5%** (40 EA) | Edge kecil **sering terlewat** |
| 56% | **70%** (40 EA) | |
| 58% | **100%** (20 EA) | Hampir pasti terdeteksi |

Kesimpulan jujur: audit ini mampu menemukan EA yang **benar-benar berinformasi besar**, tetapi **tidak akan** memastikan ada atau tidak adanya edge kecil pada ~700 entri. Untuk EA berfrekuensi rendah, hasil dominan `INSUFFICIENT_DATA`. Itu batas data, bukan cacat desain. Kode dan uji: A9.4, A9.8.


---

## A8. Status Skill, Bukti Forward, dan Pencabutan

### A8.1 Mesin status

```mermaid
stateDiagram-v2
    [*] --> INSUFFICIENT_DATA
    INSUFFICIENT_DATA --> NOT_DEMONSTRATED: n_eff cukup, bukti historis gagal
    INSUFFICIENT_DATA --> HISTORICALLY_SUPPORTED: n_eff cukup, bukti historis lolos
    NOT_DEMONSTRATED --> HISTORICALLY_SUPPORTED: data baru, ambang versi beku sama, lolos
    HISTORICALLY_SUPPORTED --> DEMONSTRATED: forward >= forward_n_min, tidak memburuk
    HISTORICALLY_SUPPORTED --> NOT_DEMONSTRATED: evaluasi ulang gagal
    DEMONSTRATED --> REVOKED: forward memburuk (CI atas < 0)
    REVOKED --> HISTORICALLY_SUPPORTED: dievaluasi ulang pada data baru
```

| Status | Syarat (model) | Syarat (audit EA) |
|---|---|---|
| `INSUFFICIENT_DATA` | `n_eff` < `n_eff_min` (600) | `n_eff` < `n_eff_min_ea` (250) |
| `NOT_DEMONSTRATED` | `bss_ci[0]` ≤ 0 (terhadap frekuensi dasar atau drift-nol), atau kemiringan di luar 0,8–1,2, atau `p_adj` > `q` | rata-rata tak positif, atau `p_adj` > `q` |
| `HISTORICALLY_SUPPORTED` | Lolos semua di atas; forward < `forward_n_min` atau BSS forward < 0 tetapi CI-nya mencakup nol | idem (rata-rata forward) |
| `DEMONSTRATED` | Lolos + forward ≥ `forward_n_min` (100) dengan BSS ≥ 0 | Lolos + forward ≥ 100 dengan rata-rata ≥ 0 |
| `REVOKED` | Forward ≥ `forward_n_min` dan **CI atas BSS < 0** | Forward: `rata-rata + 1,645·se < 0` |

Kode: A9.2. Ambang adalah 🟦 dan hanya dibekukan lewat jalur kelas A (FINAL 21.4); **menggesernya setelah melihat hasil dilarang** (P14).

### A8.2 Bukti forward dan *shadow mode*

Sebelum gerbang v0.4 boleh memengaruhi apa pun, ia berjalan **bayangan** (E-25):

1. Setiap hari lab menulis report 0.4.0 dengan blok `forecast`.
2. Skrip konsumen menghitung keputusan v0.4 tetapi **hanya mencatatnya** (log), tidak bertindak.
3. Hasil nyata (arah dan P&L hipotetis setup) dicocokkan setelah horizon lewat, menghasilkan **ramalan forward** `(p, y)`.
4. Setelah ≥ `forward_n_min` ramalan, BSS dan kalibrasi forward dihitung. Periode di **akun demo dihitung** sebagai bukti (D-50, OI-34 menunggu aturan transfer ke live).
5. Status naik ke `DEMONSTRATED` atau turun ke `REVOKED` sesuai A8.1.

Catatan forward ditulis **append-only** per hari (tanggal, `p`, hasil, versi ambang, hash report) agar tidak bisa diedit mundur.

### A8.3 Pencabutan dan pengamanan

- `REVOKED` membuat gerbang WAIT pada arah, tetapi **izin risiko lapis 1 tidak berubah**.
- Mengembalikan status dari `REVOKED` butuh **data baru** dan versi ambang baru; tidak boleh "dicoba lagi sampai lolos" pada data yang sama.
- Perubahan regime (volatilitas, spread, sesi) yang membuat kipas tidak terkalibrasi ikut menandai `DEGRADED` pada blok `forecast`.
- Setiap perubahan status dicatat di journal run dengan alasan (`reasons`).


---

## A9. Contoh Kode (teruji pada data sintetis)

Semua blok Python di bagian ini **adalah satu berkas** `snip_addendum.py` (urutan sama, dipecah per topik agar mudah dibaca). Dijalankan di sandbox Linux: `Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5`. Itu **uji kewarasan pada data sintetis**, bukan hasil riset. Gerbang v0.4 mengimpor `evaluate_gate` dan `RULES` dari kode gerbang v0.3 di FINAL 15 (simpan sebagai `gate_consumer.py`).

### A9.1 Skor probabilistik, kalibrasi, dan CI blok

```python
import numpy as np
import pandas as pd
from scipy import stats


SKILL_THR = {
    "bss_ci_low_min": 0.0,      # batas bawah CI95 Brier Skill Score harus > ini
    "slope_lo": 0.8,            # kemiringan kalibrasi yang dapat diterima
    "slope_hi": 1.2,
    "fdr_q": 0.10,              # tingkat FDR (Benjamini-Hochberg) lintas hipotesis
    "n_eff_min": 600,           # observasi independen efektif minimum (model)
    "n_eff_min_ea": 250,        # idem untuk audit arah EA (hanya mendeteksi edge besar)
    "forward_n_min": 100,       # ramalan forward minimum sebelum status DEMONSTRATED
}


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def brier_skill(p, y, p_ref):
    """BSS = 1 - Brier(model) / Brier(pembanding). > 0 berarti mengalahkan baseline."""
    b0 = brier(p_ref, y)
    return float("nan") if b0 <= 0 else float(1.0 - brier(p, y) / b0)


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def logistic_fit(X, y, l2=1.0, iters=50, tol=1e-8):
    """Regresi logistik IRLS dengan penalti ridge (intersep tidak dipenalti). X tanpa kolom konstanta."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    n, d = X.shape
    A = np.column_stack([np.ones(n), X])
    beta = np.zeros(d + 1)
    P = np.eye(d + 1) * l2
    P[0, 0] = 0.0
    for _ in range(iters):
        p = _sigmoid(A @ beta)
        w = np.clip(p * (1 - p), 1e-6, None)
        g = A.T @ (y - p) - P @ beta
        H = (A * w[:, None]).T @ A + P
        step = np.linalg.solve(H, g)
        beta += step
        if np.max(np.abs(step)) < tol:
            break
    return beta


def logistic_predict(beta, X):
    return _sigmoid(beta[0] + np.asarray(X, float) @ beta[1:])


def calibration_fit(p, y, eps=1e-4):
    """Rekalibrasi logistik y ~ a + b*logit(p). Terkalibrasi sempurna: a = 0 dan b = 1.
    b < 1: terlalu percaya diri; b > 1: terlalu ragu."""
    p = np.clip(np.asarray(p, float), eps, 1 - eps)
    z = np.log(p / (1 - p))
    if np.std(z) < 1e-6:
        return {"intercept": float("nan"), "slope": float("nan")}
    beta = logistic_fit(z.reshape(-1, 1), y, l2=1e-6)
    return {"intercept": float(beta[0]), "slope": float(beta[1])}


def reliability_bins(p, y, n_bins=10):
    p, y = np.asarray(p, float), np.asarray(y, float)
    edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, n_bins - 1)
    out = []
    for b in range(n_bins):
        m = idx == b
        if m.any():
            out.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int(m.sum()),
                        "p_mean": float(p[m].mean()), "freq": float(y[m].mean())})
    return out


def block_resample_idx(n, block, rng):
    """Indeks moving-block bootstrap sepanjang n (blok >= horizon agar ketergantungan tumpang tindih terbawa)."""
    block = max(1, int(block))
    nb = int(np.ceil(n / block))
    starts = rng.integers(0, max(n - block + 1, 1), nb)
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n]


def bss_ci(p, y, p_ref, block, n_boot=500, alpha=0.05, rng=None):
    rng = rng or np.random.default_rng(0)
    p, y, p_ref = np.asarray(p, float), np.asarray(y, float), np.asarray(p_ref, float)
    vals = np.empty(n_boot)
    for i in range(n_boot):
        ix = block_resample_idx(len(y), block, rng)
        vals[i] = brier_skill(p[ix], y[ix], p_ref[ix])
    lo, hi = np.nanquantile(vals, [alpha / 2, 1 - alpha / 2])
    return {"bss": brier_skill(p, y, p_ref), "ci": [float(lo), float(hi)]}
```

### A9.2 Mesin status skill

```python
def skill_status(ev, thr=SKILL_THR, forward=None):
    """Sumber MODEL. ev: n_eff, bss_ci [lo, hi] (vs frekuensi dasar), bss_ci_drift_zero (opsional, vs p=0,5),
    calibration {slope}, p_adj.
    forward (opsional): n, bss, bss_ci. Status: INSUFFICIENT_DATA | NOT_DEMONSTRATED |
    HISTORICALLY_SUPPORTED | DEMONSTRATED | REVOKED."""
    if ev["n_eff"] < thr["n_eff_min"]:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["n_eff_below_min"]}
    reasons = []
    for key in ("bss_ci", "bss_ci_drift_zero"):          # pembanding utama = frekuensi dasar; juga harus > drift-nol murni
        if key in ev and not ev[key][0] > thr["bss_ci_low_min"]:
            reasons.append(f"{key}_not_above_zero")
    slope = ev["calibration"]["slope"]
    if not (slope == slope and thr["slope_lo"] <= slope <= thr["slope_hi"]):
        reasons.append("calibration_slope_out_of_range")
    if not ev["p_adj"] <= thr["fdr_q"]:
        reasons.append("not_significant_after_fdr")
    if reasons:
        return {"status": "NOT_DEMONSTRATED", "reasons": reasons}
    status, why = "HISTORICALLY_SUPPORTED", ["forward_not_enough_data"]
    if forward is not None and forward["n"] >= thr["forward_n_min"]:
        if forward["bss_ci"][1] < 0:
            return {"status": "REVOKED", "reasons": ["forward_degraded"]}
        if forward["bss"] >= 0:
            status, why = "DEMONSTRATED", []
        else:
            why = ["forward_bss_negative"]
    return {"status": status, "reasons": why}


def ea_skill_status(ev, thr=SKILL_THR, forward=None):
    """Sumber AUDIT EA. ev: n_eff, p_adj, mean_signed_return. forward: n, mean_signed_return, se."""
    if ev["n_eff"] < thr["n_eff_min_ea"]:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["n_eff_below_min"]}
    reasons = []
    if not ev["mean_signed_return"] > 0:
        reasons.append("mean_signed_return_not_positive")
    if not ev["p_adj"] <= thr["fdr_q"]:
        reasons.append("not_significant_after_fdr")
    if reasons:
        return {"status": "NOT_DEMONSTRATED", "reasons": reasons}
    status, why = "HISTORICALLY_SUPPORTED", ["forward_not_enough_data"]
    if forward is not None and forward["n"] >= thr["forward_n_min"]:
        if forward["mean_signed_return"] + 1.645 * forward["se"] < 0:
            return {"status": "REVOKED", "reasons": ["forward_degraded"]}
        if forward["mean_signed_return"] >= 0:
            status, why = "DEMONSTRATED", []
        else:
            why = ["forward_mean_negative"]
    return {"status": status, "reasons": why}
```

### A9.3 Walk-forward dengan purge dan embargo

```python
def walk_forward_forecast(X, y, horizon, train_min=250, step=20, embargo=0, l2=1.0):
    """X[i] hanya memakai informasi sampai waktu i; y[i] = 1 bila return maju (i -> i+horizon) > 0.
    Untuk blok uji yang mulai di s, pelatihan hanya memakai i <= s - horizon - embargo (PURGE: label sampel
    latih tidak boleh menjangkau ke periode uji). Pembanding p_ref = frekuensi dasar di data latih."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    if X.ndim == 1:
        X = X[:, None]
    n = len(y)
    p, p_ref = np.full(n, np.nan), np.full(n, np.nan)
    s = train_min + horizon + embargo
    while s < n:
        e = min(s + step, n)
        tr = np.arange(0, s - horizon - embargo + 1)
        if len(tr) >= train_min and y[tr].min() != y[tr].max():
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-12
            beta = logistic_fit((X[tr] - mu) / sd, y[tr], l2)
            p[s:e] = logistic_predict(beta, (X[s:e] - mu) / sd)
            p_ref[s:e] = y[tr].mean()
        s = e
    return p, p_ref
```

### A9.4 Audit arah EA

```python
def directional_audit(entry_times, sides, px, horizon_bars, n_perm=2000, rng=None):
    """Apakah ARAH entry sebuah EA memprediksi gerak harga setelahnya lebih baik dari kebetulan?
    entry_times: waktu buka posisi (dari ledger); sides: +1 BUY / -1 SELL;
    px: pd.Series harga (mis. open bar M15) berindeks waktu naik. Harga entry = bar yang memuat waktu entry
    (tanpa melihat bar sesudahnya). Dua null: (1) acak sisi antar-entry; (2) geser waktu secara melingkar
    (mempertahankan pengelompokan sisi). p-value konservatif = max dari keduanya."""
    rng = rng or np.random.default_rng(0)
    hb = int(horizon_bars)
    logp = np.log(px.to_numpy(float))
    m = len(logp) - hb
    R = logp[hb:] - logp[:m]                                  # R[j] = return maju dari bar j
    j = px.index.searchsorted(pd.DatetimeIndex(entry_times), side="right") - 1
    s = np.asarray(sides, float)
    ok = (j >= 0) & (j < m)
    j, s = j[ok], s[ok]
    n = int(len(j))
    if n < 2 or m <= 2 * hb:
        return {"n": n, "n_eff": 0, "mean_signed_return": float("nan"), "hit_rate": float("nan"),
                "p_side_perm": float("nan"), "p_time_shift": float("nan"), "p_value": float("nan")}
    r = R[j]
    stat = float(np.mean(s * r))
    S = rng.permuted(np.tile(s, (n_perm, 1)), axis=1)
    null1 = (S * r[None, :]).mean(axis=1)
    ks = rng.integers(hb, m - hb + 1, n_perm)
    null2 = (s[None, :] * R[(j[None, :] + ks[:, None]) % m]).mean(axis=1)
    p1 = (1 + int((null1 >= stat).sum())) / (1 + n_perm)
    p2 = (1 + int((null2 >= stat).sum())) / (1 + n_perm)
    nz = r != 0
    return {"n": n, "n_eff": int(len(np.unique(j // hb))),
            "mean_signed_return": stat, "hit_rate": float(np.mean(np.sign(r[nz]) == s[nz])),
            "p_side_perm": float(p1), "p_time_shift": float(p2), "p_value": float(max(p1, p2))}
```

### A9.5 FDR dan ukuran sampel

```python
def bh_fdr(p, q=0.10):
    """Benjamini-Hochberg: p disesuaikan dan penanda tolak pada FDR q."""
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / np.arange(1, m + 1)
    adj = np.minimum(np.minimum.accumulate(ranked[::-1])[::-1], 1.0)
    out = np.empty(m)
    out[order] = adj
    return {"p_adj": out, "reject": out <= q}


def n_required(p1, p0=0.5, alpha=0.05, power=0.80):
    """Observasi INDEPENDEN yang dibutuhkan untuk mendeteksi hit-rate p1 vs p0 (uji satu sisi, pendekatan normal)."""
    za, zb = stats.norm.ppf(1 - alpha), stats.norm.ppf(power)
    return int(np.ceil(((za * np.sqrt(p0 * (1 - p0)) + zb * np.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2))
```

### A9.6 EV per setup dan jalur kontrol

```python
def simulate_logret_paths(n, steps, sigma_step, mu_step=0.0, df=6, rng=None):
    """Log return kumulatif sejak entry; inovasi Student-t berskala sehingga simpangan baku = sigma_step."""
    rng = rng or np.random.default_rng(0)
    z = rng.standard_t(df, (n, steps)) * np.sqrt((df - 2) / df)
    return np.cumsum(mu_step + sigma_step * z, axis=1)


def _setup_pnl(cum_logret, entry, tp, sl, side):
    """PnL per jalur (satuan harga). TP diisi di level (konservatif: gap menguntungkan diabaikan);
    SL diisi di harga bar PERTAMA yang menembus level (gap yang merugikan ikut dihitung);
    TP dan SL pada bar yang sama -> SL lebih dulu; tidak tersentuh -> keluar di akhir horizon."""
    move = side * (entry * np.exp(cum_logret) - entry)
    T = move.shape[1]
    hit_tp, hit_sl = move >= tp, move <= -sl
    ftp = np.where(hit_tp.any(1), hit_tp.argmax(1), T)
    fsl = np.where(hit_sl.any(1), hit_sl.argmax(1), T)
    tp_first = (ftp < fsl) & (ftp < T)
    sl_first = (fsl <= ftp) & (fsl < T)
    at_sl = move[np.arange(len(move)), np.minimum(fsl, T - 1)]
    pnl = np.where(tp_first, tp, np.where(sl_first, np.minimum(at_sl, -sl), move[:, -1]))
    return pnl, tp_first, sl_first


def ev_setup(cum_logret, entry, tp, sl, side, cost=0.0, stress=1.5, cum_ctrl=None):
    """EV satu setup (entry, tp, sl) dari jalur harga hasil simulasi. tp, sl: jarak harga POSITIF; side: +1/-1;
    cost: biaya round-turn (satuan harga). cum_ctrl: jalur KONTROL berdrift nol pada grid dan bilangan acak yang
    sama; EV kontrol (bias diskretisasi grid dan fill) dikurangkan: ev_excess = ev_gross - ev_gross_control.
    break_even_cost = ev_excess: biaya round-turn yang membuat EV bersih tepat nol."""
    pnl, tp_first, sl_first = _setup_pnl(cum_logret, entry, tp, sl, side)
    raw = float(pnl.mean())
    ctrl = float(_setup_pnl(cum_ctrl, entry, tp, sl, side)[0].mean()) if cum_ctrl is not None else 0.0
    excess = raw - ctrl
    n = len(pnl)
    p_tp = float(tp_first.mean())
    se = float(np.sqrt(p_tp * (1 - p_tp) / n))
    return {"p_tp": p_tp, "p_sl": float(sl_first.mean()),
            "p_timeout": float(1.0 - tp_first.mean() - sl_first.mean()),
            "p_tp_ci95": [p_tp - 1.96 * se, p_tp + 1.96 * se],
            "ev_gross": raw, "ev_gross_control": ctrl, "ev_excess": excess,
            "ev_net": excess - cost, "ev_net_stress": excess - cost * stress,
            "ev_net_r": (excess - cost) / sl, "ev_net_r_stress": (excess - cost * stress) / sl,
            "break_even_cost": excess}
```

### A9.7 Gerbang v0.4

```python
RULES_F = {
    "registered_utc": "2026-12-07T00:00:00Z",            # dibekukan SEBELUM melihat hasil apa pun
    "allowed_skill_status": ["DEMONSTRATED"],            # HISTORICALLY_SUPPORTED hanya flag, tidak cukup
    "allowed_skill_sources": ["MODEL", "EA_AUDIT"],
    "block_drift_sources": ["scenario"],                 # skenario = stres, bukan dasar keputusan
    "min_p_edge": 0.03,                                  # |P(naik) - p_ref| minimum
    "min_ev_net_r_stress": 0.0,                          # EV bersih setelah biaya stres, satuan R (jarak SL)
    "max_forecast_age_min": 1440,                        # ramalan kedaluwarsa
}


def evaluate_gate_v04(report, live, rules_f=RULES_F, risk_rules=None):
    """Gerbang v0.4. Lapis 1 (izin risiko) = evaluate_gate v0.3 (tidak berubah). Lapis 2 (arah) hanya dievaluasi
    bila lapis 1 = PASS. Hasil: LONG | SHORT | WAIT. Lab tidak pernah mengirim order; ini hanya keputusan terhitung.
    live: symbol, lot ATAU exposure_k, drawdown_pct, now (ISO-8601 UTC)."""
    from gate_consumer import evaluate_gate, RULES
    risk = evaluate_gate(report, live, risk_rules or RULES)
    out = {"decision": "WAIT", "risk_permission": risk["decision"], "direction": None,
           "reasons": list(risk["reasons"]), "flags": list(risk["flags"]), "evidence": dict(risk["evidence"])}
    if risk["decision"] != "PASS":
        return out
    fc = report.get("forecast")
    if not fc or fc.get("status") == "NOT_AVAILABLE":
        out["reasons"].append("forecast_missing")
        return out
    if fc.get("symbol") != live["symbol"]:
        out["reasons"].append("forecast_symbol_mismatch")
    sk = fc["directional_skill"]
    out["evidence"]["directional_skill"] = {"status": sk["status"], "source": sk.get("source")}
    if sk["status"] not in rules_f["allowed_skill_status"]:
        out["reasons"].append(f"directional_skill_{sk['status'].lower()}")
        if sk["status"] == "HISTORICALLY_SUPPORTED":
            out["flags"].append("skill_historical_only")
    if sk.get("source") not in rules_f["allowed_skill_sources"]:
        out["reasons"].append("directional_skill_source_unknown")
    if fc["drift_source"] in rules_f["block_drift_sources"]:
        out["reasons"].append("drift_source_scenario")
    age = (pd.Timestamp(live["now"]) - pd.Timestamp(fc["as_of"])).total_seconds() / 60.0
    out["evidence"]["forecast_age_min"] = round(age, 1)
    if age < 0 or age > rules_f["max_forecast_age_min"]:
        out["reasons"].append("forecast_stale")
    if out["reasons"] != risk["reasons"]:
        return out

    p_up, p_ref = fc["signal"]["p_up"], fc["signal"]["p_ref"]
    best, best_ev = None, rules_f["min_ev_net_r_stress"]
    for side_name, sgn in (("LONG", 1), ("SHORT", -1)):
        st = fc["setups"].get(side_name)
        if st is None:
            continue
        edge_ok = sgn * (p_up - p_ref) >= rules_f["min_p_edge"]
        ev = st["ev_net_r_stress"]
        if edge_ok and ev > best_ev:
            best, best_ev = side_name, ev
    if best is None:
        out["reasons"].append("no_edge_after_costs")
        return out
    out.update({"decision": best, "direction": best})
    out["evidence"].update({"p_up": p_up, "ev_net_r_stress": best_ev,
                            "lot_ceiling": out["evidence"].get("lot_star")})
    return out
```

### A9.8 Uji yang dijalankan dan hasilnya

Tiga berkas uji: `test_addendum.py` (inti), `test_addendum_power.py` (false-positive dan daya audit EA), `test_addendum_params.py` (skema parameter). Ringkasan yang ditegaskan (`assert`) dan angka yang terukur (seed tetap):

| Area | Yang ditegaskan | Terukur |
|---|---|---|
| Brier/BSS | `B(0,5)=0,25`; BSS(referensi, referensi)=0; BSS(sempurna)=1 | — |
| Kalibrasi | Terkalibrasi: kemiringan 0,93–1,07; overconfident: 0,42–0,58 | **1,033** dan **0,517** |
| Reliabilitas | `|p_mean − freq| < 0,05` untuk bin besar | — |
| Ukuran sampel | 55%: 590–620; 53%: 1.650–1.800 | **617** dan **1.716** |
| FDR | BH benar pada contoh baku; `p_adj` monoton | — |
| Walk-forward, tanpa sinyal | Batas bawah CI BSS ≤ 0 pada 6 seed | **−0,003 … −0,005** |
| Walk-forward, AR(1) φ=0,25 | CI bawah > 0; kemiringan 0,8–1,2 | BSS **0,0465** (CI 0,033–0,057), kemiringan **0,896** |
| Purge `h=5`, tanpa sinyal | CI mencakup nol | BSS 0,0003 |
| *Canary* bocoran | Fitur = label maju → BSS > 0,5 | membuktikan uji bisa mendeteksi bocoran |
| Audit EA | 5 EA acak + 1 EA 58%: hanya yang 58% ditolak setelah FDR | `p_adj = 0,03` |
| False-positive audit | ≤ 10% pada α 5% | **6%** (200 EA acak) |
| Daya audit | 58%: ≥ 80% | **100%**; 56%: **70%**; 54%: **22,5%** |
| EV kontrol | `ev_excess` kontrol-vs-dirinya = 0; `p_tp ≈ 1/3` (TP 2 / SL 1) | `p_tp = 0,349`; bias grid mentah **−0,0386** |
| EV tanpa drift | `|ev_excess| < 0,05` untuk BUY dan SELL | −0,007 dan +0,039 (galat MC) |
| EV drift positif | BUY > +0,10, SELL < −0,10, `break_even_cost = ev_excess` | **+0,179** dan **−0,171** |
| Biaya besar | `ev_net < 0 < break_even_cost` | — |
| Mesin status | Semua status (INSUFFICIENT/NOT_DEMONSTRATED/HISTORICALLY_SUPPORTED/DEMONSTRATED/REVOKED), model dan EA, termasuk pembanding drift-nol | — |
| Gerbang v0.4 | F1–F12 (A6.4) + invarian: lot melebihi batas selalu WAIT | — |
| Parameter | Tidak ada tabrakan kunci; config lama valid dan identik; aturan dan pagar bekerja | 24 param + 2 aturan; total 71 |

**Yang diuji hanya bahwa mekanisme benar** (mendeteksi sinyal yang ditanam, tidak mengarang sinyal dari acak, kalibrasi benar, gerbang konsisten). **Tidak** ada klaim bahwa pasar atau EA milik pemilik proyek punya sinyal; itu tugas E-22..E-28.


---

## A10. Roadmap Mode F dan Katalog Eksperimen E-22..E-28

### A10.1 Fase Mode F (lanjutan setelah risk engine; F0 sekarang)

| Fase | Fokus | Pertanyaan kunci | Exit criteria |
|---|---|---|---|
| **F0** | Slot skema | Apakah report dan gerbang siap menampung ramalan tanpa mengubah perilaku v0.3? | Report 0.4.0 dengan `forecast = NOT_AVAILABLE` lolos validator; gerbang v0.4 = v0.3 bila forecast tak ada |
| **F1** | Audit arah EA (E-22) | Adakah EA dari 27 yang menyimpan informasi arah? | Tabel 27 EA dengan `p_adj`, `n_eff`, status; ambang OI-28/OI-29 ditetapkan |
| **F2** | Baseline statistik (E-24) + known-truth (E-23) | Apakah model sederhana mengalahkan baseline OOS? | BSS CI, kalibrasi, canary lolos; hasil `NOT_DEMONSTRATED` pun diterima sebagai jawaban |
| **F3** | Indikator (OI-30) | Adakah kelas fitur tambahan yang membayar tiketnya? | Ablation dengan standar bukti sama; himpunan fitur beku |
| **F4** | Shadow forward (E-25) + biaya (E-26) + kipas (E-27) | Apakah keputusan v0.4 menghasilkan EV bersih positif ke depan? | ≥ `forward_n_min` ramalan; status naik/turun sesuai A8 |
| **F5** | Gerbang v0.4 aktif di demo | Apakah konsumen dapat memakai LONG/SHORT dengan pagar utuh? | Uji invarian lengkap; ambang beku; catatan forward lolos audit |

Prinsip: **satu fokus per waktu**; **hasil negatif adalah hasil sah**; tidak ada fase yang boleh dilompati karena "hasilnya belum enak".

### A10.2 Katalog eksperimen

| ID | Eksperimen | Tujuan | Fase |
|---|---|---|---|
| **E-22** | **Audit arah 27 EA**: tabel `n`, `n_eff`, hit-rate, rata-rata bertanda, `p`, `p_adj`; ketahanan horizon ×0,5/×1/×2; paruh-1 vs paruh-2 | Menjawab OI-28/OI-29 dengan data nyata; menentukan EA mana yang layak ikut shadow | F1 |
| **E-23** | **Known-Truth Mode F**: tanam sinyal berbagai kekuatan (50–60%) pada data sintetis; kurva daya dan false-positive untuk model dan audit EA | Menyetel `n_eff_min`, memastikan uji tidak mengarang sinyal | F2 |
| **E-24** | **Baseline statistik walk-forward**: BSS terhadap frekuensi dasar dan drift-nol, kalibrasi, reliabilitas, purge/embargo, horizon 1/3/5, canary bocoran | Memutuskan apakah model sederhana punya skill; menetapkan `slope`, `bss_ci_low_min` | F2 |
| **E-25** | **Shadow forward**: gerbang v0.4 mencatat tanpa bertindak; EV bersih hipotetis; periode demo | Bukti forward untuk `DEMONSTRATED` dan penetapan `min_p_edge`, `min_ev_net_r_stress`, `max_forecast_age_min` | F4 |
| **E-26** | **Model biaya**: spread bar vs spread deal, slippage teramati per sesi, ketepatan `break_even_cost` | Mengisi OI-32; pengali stres | F4 |
| **E-27** | **Kalibrasi kipas**: cakupan OOS kuantil GARCH-t/FHS untuk 1/3/5 hari | Mengisi OI-33 | F4 |
| **E-28** | **Kontrol negatif dan bocoran**: acak label, geser waktu, fitur masa depan (*canary*), uji "model yang pasti salah" | Membuktikan pipeline tidak mengarang sinyal; dijalankan ulang setiap perubahan kode Mode F | F2+ |

**Pemicu buka-ulang** (format FINAL 21.2) dan keterkaitan ke OI ada di A12.

### A10.3 Kriteria sukses fase

- **Sukses bukan "menemukan edge".** Sukses = jawaban yang **jujur dan dapat direproduksi** terhadap pertanyaan "ada bukti arah atau tidak", dengan ambang beku.
- Bila F1 dan F2 sama-sama `NOT_DEMONSTRATED`, lapisan Forecast tetap berguna: kipas, `P(sentuh)`, EV per setup, dan break-even cost menjadi alat bantu keputusan risiko; gerbang v0.4 tetap WAIT pada arah. Itu bukan kegagalan proyek.


---

## A11. Risiko dan Failure Modes Tambahan

| Risiko | Gejala | Mitigasi |
|---|---|---|
| **Multiple testing (27 EA × horizon × fitur)** | Beberapa EA/fitur tampak berbakat karena kebetulan | FDR (BH) lintas keluarga hipotesis; keluarga dicatat (`family_size`); satu hipotesis utama per EA; fitur dibekukan sebelum evaluasi |
| **Look-ahead / bocoran label** | BSS terlalu bagus untuk dipercaya | Purge + embargo (A4.4); *canary* fitur masa depan wajib mendapat BSS tinggi di uji, model nyata tidak boleh (E-28); fitur hanya sampai close `t` |
| **Overfit lewat pencarian fitur/horizon** | Model lolos historis, gagal forward | Evaluasi sekali di OOS; bukti forward wajib untuk `DEMONSTRATED`; versi ambang baru hanya pada data baru |
| **Edge kecil tak terdeteksi** | Hampir semua hasil `NOT_DEMONSTRATED`/`INSUFFICIENT_DATA` | Daya dilaporkan (A7.5); status `INSUFFICIENT_DATA` resmi; tidak dipaksa menyimpulkan |
| **Edge historis hilang (non-stasioner)** | Kalibrasi forward memburuk | Status `REVOKED`; evaluasi per periode; `DEGRADED` pada blok forecast |
| **Biaya menelan edge** | EV kotor positif, bersih negatif | EV bersih setelah biaya stres; `break_even_cost` ditampilkan; slippage teramati (E-26) |
| **Demo ≠ live** | Bukti demo tidak berlaku di live | Label `account_mode`; OI-34 (aturan transfer) menunggu data live |
| **Ketergantungan berlebihan pada gerbang arah** | Konsumen menaikkan lot karena LONG | Invarian I-1/I-5: lot ≤ `lot*`; gerbang tidak pernah mengubah `k*`; keputusan arah bukan izin menaikkan eksposur |
| **Skenario menyamar sebagai ramalan** | `scenario` dipakai untuk meyakinkan diri | Label wajib; gerbang menolak (`drift_source_scenario`) |
| **Peningkatan kompleksitas tanpa bukti** | GARCH-FHS/indikator ditambah karena "terlihat canggih" | P6: komponen harus membayar tiket di OOS; model sederhana dahulu |
| **Pemilik proyek menggeser ambang setelah melihat hasil** | Validasi kehilangan makna | Ambang beku dengan tanggal dan hash (P14); versi ambang baru + data baru |
| **Tafsir salah "tidak terbukti = tidak ada"** | EA yang berguna dibuang | Bahasa status: `NOT_DEMONSTRATED` ≠ "tidak ada edge"; keputusan membuang EA tetap di luar lab |
| **Pengukuran informasi arah EA disalahartikan sebagai profitabilitas** | EA dianggap "terbukti untung" | A7.1 membedakan informasi arah vs P&L; ledger risk layer tetap sumber risiko |
| **Cakupan satu simbol** | Ramalan simbol A dipakai untuk simbol B | `symbol` wajib cocok (`forecast_symbol_mismatch`); D-20 |
| **Pergeseran definisi hari server** | Label harian bergeser | Hari server (D-32); E-15 |

---

## A12. Open Items: Status, Pembuktian, Pemicu

| Status | Item |
|---|---|
| ✅ Terkunci (desain selesai) | D-43..D-58 (kecuali D-58) |
| 🟦 Terkunci, **nilai angka menunggu eksperimen** | OI-28, OI-29, OI-31, OI-32, OI-33 (dan angka di D-49, D-51, D-53) |
| ⏸ Ditunda dengan pemicu | OI-30 (indikator), OI-34 (aturan forward/transfer ke live), OI-35 (intraday), D-58 (PRD) |

| Item | Yang menunggu | Dibuktikan oleh | Fase | Pemicu buka-ulang |
|---|---|---|---|---|
| OI-28 | Ambang skill (BSS, kemiringan, FDR, `n_eff_min`, `forward_n_min`) | **E-22, E-23, E-24** | F1–F2 | Daya/false-positive terukur menyimpang jauh dari asumsi (mis. false-positive > 10%) |
| OI-29 | Definisi harga entry dan horizon audit EA | **E-22** | F1 | Kesimpulan berbalik hanya karena horizon ×0,5/×2 |
| OI-30 ⏸ | Himpunan fitur baseline dan kelas indikator | **E-24**, lalu ablation F3 | F2–F3 | E-24 menunjukkan baseline tak punya skill **dan** ada hipotesis indikator yang tertulis lebih dulu |
| OI-31 | `min_p_edge`, `min_ev_net_r_stress`, `max_forecast_age_min` | **E-25** | F4 | EV bersih hipotetis shadow bertentangan dengan ambang |
| OI-32 | Slippage, pengali stres, kondisional sesi | **E-26** | F4 | Slippage teramati > anggaran stres secara sistematis |
| OI-33 | Cakupan kipas | **E-27** | F4 | Cakupan OOS di luar pita beku |
| OI-34 ⏸ | Aturan bukti forward dan transfer demo → live | **E-25** + data live | F4–F5 | ≥ `forward_n_min` ramalan forward atau akun live dipakai |
| OI-35 ⏸ | Intraday, > 5 hari, pembobotan antar-EA | — | setelah F5 | Mode F harian `DEMONSTRATED` pada ≥ 1 sumber |
| Teknis | Perilaku pembacaan deal nyata dan pemetaan bar untuk audit | **E-15, E-22** | F1 | Ketidakcocokan waktu entri vs bar |

Tidak ada Open Item "terbuka tanpa arah": yang tersisa adalah **angka** atau **fitur yang sengaja ditunda**, masing-masing dengan eksperimen atau pemicu tertulis.

---

## A13. Catatan Menuju PRD (ditunda)

PRD **ditunda** (D-58) dan akan dibuat **per-milestone**. Catatan di bawah hanya agar keputusan hari ini tidak hilang.

### A13.1 Urutan milestone (usulan)

| Milestone | Isi | Bukti selesai |
|---|---|---|
| M1 | Lab Core + CLI + skema + validator + gerbang pada `file_import` | Uji FINAL (invarian, V7–V12) + uji A9 lolos pada kode di repositori |
| M2 | WebUI terhubung ke Lab Core | Form dibangkitkan dari skema; validasi server; satu job aktif |
| M3 | Connector MT5 + E-15 | Rekonsiliasi ledger dengan terminal |
| M4 | Recorder EA (kompilasi dan uji) | E-21 |
| M5 | Fase eksperimen FINAL (1–4) | Ambang beku |
| M6 | **Mode F** (F1 audit EA sudah bisa sejak M3) | E-22..E-28 dan A10 |

**Aturan serah ke coding agent:** satu milestone per serah-terima, dengan PRD milestone itu + bagian FINAL/Addendum yang relevan + uji penerimaan di atas. **Bukan** seluruh proyek sekaligus.

### A13.2 Pola kode (D-56)

| Elemen | Bentuk |
|---|---|
| Data (`Deal`, `Position`, `Report`, `Config`) | `dataclass` |
| Komputasi (metrik, skor, gerbang, EV, FDR) | Fungsi murni yang diuji tanpa I/O |
| `Connector`, `Generator`, `EdgePolicy`, `SignalSource` | Protocol / abstract class; satu implementasi awal tiap-tiap |
| Tanpa | Pewarisan berlapis, "manager"/"factory" tanpa kebutuhan |

### A13.3 WebUI (D-57)

Tetap vanilla dan tanpa chart/library. Tema gelap modern yang bersih lewat CSS custom properties; panel Forecast hanya teks: `directional_skill.status` (dengan lencana), `p_up` vs `p_ref`, `ev_net_r_stress`, alasan WAIT dari gerbang, dan peringatan label (`demo`, `scenario`, `HISTORICALLY_SUPPORTED`).

### A13.4 Struktur berkas yang disarankan (garis besar)

```
mclab/
  core/        # fungsi murni: metrik, bootstrap, forecast, gate
  data/        # connector, ledger assembly, bar aggregation
  io/          # config, report, schema, validator
  cli/         # entry points
  webui/       # server stdlib + static (vanilla)
  recorder/    # MQL5 Recorder EA (pasif)
  tests/       # invarian FINAL + uji A9
  schemas/     # param_schema.json (+ forecast additions), report schema
```

Rincian lengkap (termasuk ekstensi file dan konvensi penamaan) menjadi isi PRD milestone M1.

---

## A14. Glosarium Tambahan

| Istilah | Arti |
|---|---|
| **Mode F** | Lapisan Forecast: probabilitas arah terkalibrasi, kipas, EV per setup, audit arah EA |
| **Baseline drift-nol** | Pembanding "tanpa informasi arah": `P(naik) = 0,5`, EV nol sebelum biaya |
| **Frekuensi dasar / klimatologi** | Proporsi hari naik di jendela latih; pembanding lebih ketat daripada 0,5 |
| **Brier score / BSS** | Galat kuadrat probabilitas / skor keterampilan relatif terhadap pembanding |
| **Kalibrasi** | Kesesuaian probabilitas yang dinyatakan dengan frekuensi kejadian |
| **Kemiringan kalibrasi** | `b` pada `logit P = a + b·logit p`; 1 = terkalibrasi |
| **Tabel reliabilitas** | Pengelompokan `p` ke bin dan perbandingan rata-rata `p` dengan frekuensi sebenarnya |
| **`n_eff`** | Jumlah observasi independen efektif setelah tumpang tindih horizon |
| **Purge / embargo** | Membuang sampel latih yang labelnya menjangkau periode uji / jeda pengaman tambahan |
| **FDR (Benjamini–Hochberg)** | Pengendalian proporsi temuan palsu di antara temuan yang diumumkan |
| **Uji permutasi** | Uji signifikansi dengan mengacak struktur data untuk membentuk distribusi null |
| **`directional_skill`** | Status bukti klaim arah: INSUFFICIENT_DATA/NOT_DEMONSTRATED/HISTORICALLY_SUPPORTED/DEMONSTRATED/REVOKED |
| **`drift_source`** | Asal drift yang dipakai ramalan: zero/shrunk_historical/signal_conditional/scenario |
| **`ev_excess`** | EV kotor dikurangi EV jalur kontrol drift-nol (membuang bias grid dan fill) |
| **`break_even_cost`** | Biaya round-turn yang membuat EV bersih tepat nol |
| **`lot_ceiling`** | Batas lot dari lapis risiko (`lot*`) yang menyertai setiap keputusan arah |
| **Shadow mode** | Gerbang menghitung dan mencatat keputusan tanpa bertindak, untuk mengumpulkan bukti forward |
| **Gerbang v0.4** | LONG/SHORT/WAIT: lapis 1 (izin risiko v0.3) + lapis 2 (arah) |

---

## A15. Changelog

| Versi | Tanggal | Perubahan |
|---|---|---|
| A01 v1.0.0 | 2026-12-07 | **Addendum pertama.** (1) Lapisan Forecast (Mode F): baseline drift-nol, `drift_source`, kalibrasi, BSS, permutasi + FDR, `n_eff`, walk-forward purge/embargo, kipas, EV per setup dengan jalur kontrol, biaya + break-even cost (A3–A4). (2) Register D-43..D-58, OI-28..OI-35, ADR-001/002 (A2). (3) Report `mc-report/0.4.0` dengan blok `forecast`; 24 parameter `forecast.*` (A5). (4) Gerbang v0.4 LONG/SHORT/WAIT di atas gerbang v0.3 dengan invarian I-1..I-6 (A6). (5) Audit arah EA dari riwayat deal (A7). (6) Mesin status skill dan bukti forward (A8). (7) Kode dan uji pada data sintetis (A9). (8) Eksperimen E-22..E-28 dan fase F0–F5 (A10). (9) Risiko, open items, catatan menuju PRD (A11–A13). FINAL ditautkan ke versi v1.1.0 (errata pembingkaian). |

*Dokumen ini adalah Addendum A01 v1.0.0: desain Mode F lengkap dan terkunci, **bukan terbukti**. Angka bertanda 🟦 menunggu eksperimen; perubahan hanya lewat change-control (FINAL 21.4).*
