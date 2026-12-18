# INSTRUKSI: WebUI Control Panel Monte Carlo Lab (UI/UX) — v3.0.0

| Item             | Isi                                                                                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Untuk**        | Agent coding yang mengerjakan WebUI panel kontrol (E3) di dalam repo                                                                                                            |
| **Hasil akhir**  | WebUI yang **berjalan** dan terhubung dua arah ke backend Python: form dari skema server, status/telemetry/journal/report dari server, validasi dan penjalanan job lewat server |
| **Dasar**        | FINAL v1.1.0 bagian 16 dan D-37; Addendum A01 D-57; skema `param_schema.json` (47 parameter) + `param_schema_addendum.json` (24 parameter) = **71 field**                       |
| **Kedudukan**    | **Dokumen tambahan**, bukan PRD dan bukan pengganti architecture blueprint. Repo tetap sumber kebenaran untuk kontrak; dokumen ini sumber kebenaran untuk UI/UX                 |
| **Target layar** | **2560×1440** (2K, 30 inci). Desktop. **Tanpa responsif**                                                                                                                       |
| **Berkas WebUI** | `webui/__init__.py`, `webui/server.py`, `webui/static/index.html`, `webui/static/app.js`, `webui/static/style.css` — lima berkas, tanpa berkas keempat (8)                      |
| **Versi**        | **3.0.0** — 2026-12-18                                                                                                                                                          |

---

## 0. Prompt singkat (tempel ke agent, lalu biarkan ia membaca sisa dokumen ini)

```
Kamu mengerjakan WebUI Control Panel "Monte Carlo Lab" di dalam repo yang sudah
berisi PRD, architecture blueprint, dan backend Python. Baca PRD dan blueprint
lebih dulu. Dokumen ini hanya landasan UI/UX tambahan. Bila bertentangan: repo
menang untuk kontrak (endpoint, skema, kode error, nama state); dokumen ini
menang untuk aturan visual dan UX.

Ini pekerjaan nyata, bukan prototipe. WebUI wajib terhubung dua arah:
form dibangun dari GET /api/schema, status dari GET /api/status, telemetry dari
SSE /api/events, journal dari GET /api/journal, validasi lewat POST /api/validate,
jalan lewat POST /api/jobs dengan header X-MC-Lab: 1. Tidak boleh ada state,
angka, pesan, progres, atau job id yang dikarang di frontend. Tidak boleh ada
tombol tanpa fungsi. Semua fetch ke origin yang sama.

Frontend tiga berkas: webui/static/index.html, webui/static/app.js, dan
webui/static/style.css, disajikan webui/server.py. Tanpa framework, bundler,
npm, CDN, tanpa import/export, dan tanpa berkas CSS/JS keempat. app.js dibagi
enam bagian bernomor (8.2), style.css enam bagian bernomor (8.3). Logika pagar,
aturan lintas-field, dan simulasi hanya di server.

Visual: latar #07070D, sudut 0px, garis 1px, tanpa gradasi/glow/blur/bayangan/
transform, tanpa emoji, kontras tinggi (teks utama >= 7:1, minimum >= 4,5:1,
garis >= 3:1), padat pada 2560x1440 tanpa gulir halaman, tanpa responsif (satu-
satunya @media: prefers-reduced-motion), bebas seluruh pola AI slop bagian 5.7.

Ikuti bagian 3 (tata letak), 4 (skema 71 field), 5 (visual), 6 (interaksi),
7 (isi panel dan keadaan), 8 (arsitektur berkas), 9 (penerimaan A dan B).
Setelah selesai, jalankan server, ambil screenshot 2560x1440 dan 1920x1080 pada
keadaan nyata (idle, job berjalan, selesai, server mati), lalu laporkan.
```

---

## 1. Kedudukan dokumen, tujuan, batas

Dokumen ini **bukan PRD**. PRD, architecture blueprint, dan kontrak API di repo sudah memuat apa yang harus dihitung, disimpan, dan dikembalikan server. Dokumen ini mengatur **bagaimana WebUI terlihat, berperilaku, dan menyambung** ke semua itu tanpa mengarang apa pun.

**WebUI adalah bagian dari sistem yang berjalan.** Ia disajikan oleh server Lab, memanggil API di origin yang sama, dan menampilkan keadaan nyata: job yang sedang berjalan, pesan penolakan yang benar-benar dikembalikan server, report yang benar-benar ditulis. Tidak ada layar contoh, tidak ada angka karangan, tidak ada tombol hiasan.

**Prioritas bila bertentangan:**

1. PRD dan blueprint repo — untuk kontrak: endpoint, bentuk payload, kode status, nama state, aturan pagar.
2. Dokumen ini — untuk aturan visual, tata letak, dan perilaku UX.
3. Bila repo belum menetapkan sesuatu (mis. endpoint report), **jangan mengarang**; laporkan sebagai temuan dan pakai sumber data yang tersedia.

### 1.1 Dilarang keras

- Mengarang data: state job, persentase, job id, pesan validasi, isi report, baris journal, atau angka apa pun yang tidak berasal dari respons server.
- Tombol, tautan, atau kontrol tanpa fungsi nyata ("tombol palsu"), termasuk tombol yang hanya mengubah tampilan tanpa memanggil apa pun.
- Logika pagar di klien: menilai valid/tidak valid, menegakkan aturan lintas-field, menghitung, atau mensimulasikan. Semua itu di server; klien hanya mengirim konfigurasi dan menampilkan jawaban.
- Endpoint karangan. Pakai yang ada di blueprint; bila tidak ada, laporkan.
- Menyimpan kredensial atau token di `localStorage`/cookie.
- Klaim hasil (akurasi, peluang, "terbukti") yang tidak datang dari payload report.
- Mengirim order atau memicu eksekusi apa pun (D-36/D-50). Tidak ada tombol yang bisa melakukannya.
- Responsif: media query tata letak, breakpoint, container query, kolom tunggal versi ponsel, menu hamburger.
- Aset eksternal: CDN, font web, ikon jarak jauh, library pihak ketiga.
- Berkas keempat: berkas CSS/JS tambahan di `static/`, atau CSS/JS yang ditulis inline di `index.html`.
- `@import` di CSS, atau penggabungan berkas saat menyajikan (bundling di server).

### 1.2 Boleh (dan diharapkan)

- `fetch` ke origin yang sama, `EventSource` untuk SSE, `AbortController` untuk membatalkan permintaan saat perlu.
- `navigator.clipboard` untuk tombol salin (dengan state gagal bila ditolak browser).
- Render form dari skema server, termasuk pengumpulan nilai berdasarkan `data-key` untuk dikirim balik.
- Filter level (Basic/Advanced/Expert) di klien: murni menyembunyikan field, tanpa perhitungan.
- Efek hover, fokus, aktif, disabled — hanya perubahan warna/latar/garis, tanpa gerakan.
- Dropdown kustom, toggle, seksi dapat dilipat, tooltip `data-help`.

### 1.3 Batasan teknis yang tidak boleh dilanggar

- **Tiga berkas frontend** di `webui/static/` — `index.html`, `style.css`, `app.js` — disajikan `webui/server.py` dari **origin yang sama**; tidak ada permintaan lintas origin. Tanpa framework, tanpa bundler, tanpa npm, tanpa langkah build, tanpa `import`/`export`. Total aset < 400 KB.
- Warna hanya lewat token CSS. State komponen dirancang, bukan diwariskan dari gaya bawaan browser.
- Hanya `127.0.0.1` (server Lab), bukan `0.0.0.0`. Header `Host` diperiksa server. Semua `POST` membawa `X-MC-Lab: 1`.
- Tanpa `console.log` di kode yang dirilis; log diagnostik lewat `console.error`/`console.warn` saja bila perlu.

### 1.4 Definisi operasional (agar tidak jadi soal selera)

| Istilah              | Definisi terukur                                                                                                                                                                                                                                                |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Padat**            | Pada 2560×1440 tanpa menggulir halaman: header, toolbar, **seluruh 19 field level Basic**, dan **kelima** panel konsol terlihat. Tinggi baris field (tanpa teks bantuan) ≤ 68px; dengan bantuan ≤ 88px. Tidak ada ruang kosong dekoratif > 24px berturut-turut. |
| **Dinamis (visual)** | Variasi skala disengaja: nomor seksi 30–36px vs label 12px; lebar kolom tidak sama; minimal 3 tingkat ukuran teks berbeda dalam satu seksi; ada elemen menonjol (nomor, key, status) dan yang surut.                                                            |
| **Tidak kaku**       | Baris field **tidak** dibungkus kotak; pemisah hanya garis 1px horizontal; grup dipisah jarak, bukan bingkai. Grid 2 kolom dengan lebar isi berbeda dan `span` bervariasi. Tidak ada tabel berbingkai penuh, tidak ada blok teks rata tengah.                   |
| **Modern**           | Bahasa visual instrumen teknis / spec sheet: hairline 1px, permukaan bertingkat tanpa bayangan, mono untuk data, satu aksen, tanpa ornamen. Bukan glassmorphism, bukan neon, bukan neo-brutalist main-main.                                                     |
| **Lebay**            | Parallax, blur, glow, gradasi, shimmer, scale/bounce, animasi masuk berurutan, transform saat hover, spinner, skeleton, lebih dari satu animasi berjalan bersamaan, durasi > 200ms untuk umpan balik.                                                           |
| **Kontras rendah**   | Teks < 4,5:1 (utama < 7:1), garis < 3:1, atau warna apa pun yang hanya beda tipis dari permukaannya.                                                                                                                                                            |
| **State nyata**      | Keadaan yang berasal dari server (status, stage, pesan, report) atau dari jaringan (memuat, putus, gagal). Bukan hasil tebakan klien.                                                                                                                           |


### 1.5 Kontrak integrasi (diasumsikan; blueprint repo menang bila berbeda)

| Endpoint             | Kapan dipanggil                                                        | Respons yang diharapkan               | Dipakai untuk                         |
| -------------------- | ---------------------------------------------------------------------- | ------------------------------------- | ------------------------------------- |
| `GET /api/schema`    | saat muat, dan setelah skema berubah                                   | JSON daftar field (bagian 4)          | membangun form, level, label, bantuan |
| `GET /api/status`    | saat muat, setelah job mulai/selesai, setelah SSE putus                | `{state, job_id?, …}`                 | lencana status, state tombol, `JOB`   |
| `GET /api/journal`   | saat muat dan setelah job selesai/gagal                                | JSONL, satu baris per job             | panel journal                         |
| `GET /api/events`    | saat muat, tetap terbuka (SSE)                                         | event stage/progress/state            | panel telemetry, transisi status      |
| `POST /api/validate` | klik **Validasi**, dan sebelum **Jalankan**                            | 200 `{errors[], warnings[]}` atau 422 | panel validasi                        |
| `POST /api/jobs`     | klik **Jalankan**                                                      | 202 `{job_id}` / 409 / 422            | memulai job, state RUNNING            |
| endpoint report      | setelah state DONE (sesuai blueprint; mis. `GET /api/report?job_id=…`) | payload report                        | ringkasan report dan panel Forecast   |

Aturan kontrak:

- Bentuk payload mengikuti blueprint. Dokumen ini **tidak** menetapkan nama field JSON.
- `POST` selalu membawa `X-MC-Lab: 1` dan `Content-Type: application/json`.
- Klien tidak boleh menebak kode status: 200, 202, 409, 422, 5xx, dan kegagalan jaringan masing-masing punya tampilan sendiri (bagian 7.6).
- Bila endpoint report belum ada di blueprint, jangan mengarang: ambil dari payload event terakhir bila tersedia, dan catat sebagai temuan.

---

## 2. Aturan prioritas bila ada pertentangan

1. **Kontrak repo** (PRD, blueprint, skema, kode status) mengalahkan dokumen ini.
2. **Daftar field dan label** mengikuti `GET /api/schema`; tabel bagian 4 dipakai untuk memeriksa bahwa tidak ada field yang hilang atau berubah nama.
3. **Struktur informasi** (letak panel, urutan) mengikuti bagian 3.
4. **Larangan** (1.1, 5.6, 5.7) mengalahkan selera visual apa pun.
5. **Gaya visual** (hue aksen, skala tipografi, ritme) diserahkan kepada agent dalam batas bagian 5.

---

## 3. Tata letak

Shell tinggi tetap `100vh`, `overflow: hidden`; hanya dua kolom isi yang menggulir sendiri. Tidak ada gulir halaman.

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ MC LAB — PANEL KONTROL    127.0.0.1:8008      SSE TERHUBUNG                  [ IDLE ]            │ 52px
├──────────────────────────────────────────────────────────────────────────────────────────────────┤
│ LEVEL [ BASIC | +ADVANCED | +EXPERT ]  19 FIELD    [ VALIDASI ] [ JALANKAN ] [ JOURNAL ]  JOB —  │ 46px
├─────────────────────────────────────────────────────┬────────────────────────────────────────────┤
│ KOLOM FORM — 58% — gulir internal                   │ KOLOM KONSOL — 42% — gulir internal        │
│  01  DATA                                  7 FIELD  │  HASIL VALIDASI                            │
│  ─────────────────────────────────────────────────  │  ────────────────────────────────────────  │
│  Simbol [symbol]                           B  ?     │  TELEMETRY                                 │
│  [ kontrol                                       ]  │  JOURNAL                                   │
│  bantuan 1 baris                                    │  RINGKASAN REPORT                          │
│  ─────────────────────────────────────────────────  │  PANEL FORECAST                            │
│  02  STRATEGI                              7 FIELD  │                                            │
│  ...                                                │                                            │
└─────────────────────────────────────────────────────┴────────────────────────────────────────────┘
```

### 3.1 Header (52px)

- Kiri: judul "MC LAB — PANEL KONTROL", uppercase, tracking lebar.
- Berdampingan: alamat dari `location.host` (mono, bukan hardcode).
- Indikator SSE: teks `SSE TERHUBUNG` / `SSE MENYAMBUNG` / `SSE TERPUTUS` (kata, bukan warna saja).
- Kanan: lencana status `#status-badge`, nilainya dari `GET /api/status`: `IDLE`, `RUNNING`, `DONE`, `FAILED`.
- Bukan navigasi: tidak ada menu halaman lain, tidak ada tab.

### 3.2 Toolbar (46px)

- Segmented 3 pilihan (`Basic` default) + teks jumlah field terlihat (`19 FIELD`, `44 FIELD`, `71 FIELD`), dihitung dari field yang dirender.
- Tombol `#btn-validate` (sekunder), `#btn-run` (primer), `#btn-journal` (ghost).
- Kanan: `JOB <id>` mono, atau `JOB —` bila tidak ada job aktif.
- State tombol mengikuti status nyata: saat `RUNNING`, **Validasi dan Jalankan disabled**; Journal tetap aktif (memuat ulang journal). Saat SSE terputus, Validasi/Jalankan mengikuti status terakhir dan Journal tetap aktif. Saat server tidak terjangkau, ketiganya disabled.
- Karena shell tidak menggulir, toolbar praktis selalu terlihat (tidak perlu `sticky`).

### 3.3 Kolom kiri: form

- Kerangka kolom form memakai grid 12 kolom (seksi = 12 kolom). Isi tiap seksi: grid 2 kolom, gutter 40px.
- Urutan seksi: DATA, STRATEGI, LOT, PERTANYAAN, SIMULASI, FLOATING_WAKTU, MODEL_HARGA, EDGE, KOMPUTASI, DETEKSI, FORECAST. Urutan mengikuti skema server; bila server mengirim urutan lain, ikuti server dan laporkan.
- **Header seksi** (40px): nomor 2 digit (mono 30–36px, `--text-3`) · judul uppercase 12px tracking 0.1em · garis 1px horizontal mengisi sisa lebar · hitungan `N FIELD` (mono 11px) · tombol lipat (SVG 1px atau teks `LIPAT`/`BUKA`). Header seksi boleh `position: sticky` di dalam kolom form.
- **Baris field** (tanpa kotak, tanpa radius):
  - Baris 1: nama field (12,5px, `--text`) · lencana level `B`/`A`/`E` (kotak 16px, 1px border) · key `[sizing.mode]` (mono 11px, `--text-3`) · tombol bantuan `?` (kotak 18px, 1px border) rata kanan.
  - Baris 2: kontrol, lebar penuh sel.
  - Baris 3: teks bantuan/peringatan (11,5px, `--text-2` atau warna semantik), maksimal 2 baris.
  - Pemisah antar baris: `border-bottom: 1px solid var(--line)`. Tidak ada garis vertikal antar kolom.
- Nilai awal kontrol diisi dari `default` yang dikirim skema. Jangan menyalin nilai default ke kode.
- Field dengan label atau peringatan panjang diberi `wide: true` → membentang 2 kolom.
- Seksi yang semua field-nya tersembunyi pada level aktif ikut disembunyikan.
- **Field tidak aktif:** penandaan `is-inactive` (garis putus, latar `--surface-1`, keterangan `tidak aktif: perlu …`) **hanya** boleh muncul bila server mengirim flag tersebut (di skema atau di respons validasi). Klien **tidak** mengevaluasi syarat `requires`. Bila server tidak mengirim flag, tampilkan field seperti biasa dan biarkan server menolak lewat pesan validasi. Teks field tidak boleh diredupkan sampai di bawah 4,5:1.
- Field yang ditolak validasi: kontrol terkait diberi state error (garis `--err`) **hanya** bila server menyebut key-nya di `errors[]`. Jangan menebak dari teks pesan.

### 3.4 Kolom kanan: panel konsol

- Lima panel bertumpuk, jarak 10px: `#panel-validation`, `#panel-telemetry`, `#panel-journal`, `#panel-report`, `#panel-forecast`.
- Tiap panel: garis atas 1px warna kanal + header (judul uppercase 11px tracking 0.1em, meta kanan: jumlah baris atau job id) + body mono 11,5px/1,5 dengan `max-height` dan gulir internal.
- Warna kanal (garis atas + judul): validasi `--line-strong`, telemetry `--info`, journal `--text-3`, report `--ok`, forecast `--warn`.
- Semua panel terlihat sekaligus pada 2560×1440; target tanpa gulir internal untuk validasi, report, forecast; journal dan telemetry boleh menggulir.
- Header panel tidak ikut menggulir (sticky di dalam panel).
- Telemetry menyimpan **maksimal 500 baris terakhir** di DOM; baris lama dibuang agar DOM tidak membengkak.
- Setiap panel punya keadaan kosong yang jujur (bagian 7.6), bukan teks contoh.

### 3.5 Target layar dan perilaku tetap

- **Sasaran utama: 2560×1440.** Di sini tampilan harus ideal: padat, semua panel terlihat, tidak ada gulir halaman.
- **Wajib aman di 1920×1080**: tanpa gulir horizontal, tanpa teks terpotong atau tumpang tindih, tetap dua kolom.
- **Tidak ada responsif.** Tanpa media query tata letak, tanpa breakpoint. Bila layar lebih sempit dari 1680px, halaman boleh menggulir horizontal (di luar lingkup penilaian).
- Satu-satunya `@media` yang diizinkan: `prefers-reduced-motion: reduce`.
- Tidak ada penguncian zoom yang merusak aksesibilitas (`user-scalable=no` haram).


### 3.6 Keadaan halaman

| Keadaan                 | Pemicu                             | Tampilan                                                                                                                                     |
| ----------------------- | ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Memuat awal             | sebelum `schema` dan `status` tiba | form kosong dengan satu baris `MEMUAT SKEMA …`; panel berisi `MEMUAT …`; tombol disabled                                                     |
| Siap                    | skema + status tiba, `IDLE`        | form terisi, panel validasi `Belum ada validasi.`                                                                                            |
| Berjalan                | status `RUNNING` atau 202 diterima | lencana RUNNING, telemetry tumbuh, Validasi/Jalankan disabled                                                                                |
| Selesai                 | status `DONE`                      | report dan forecast terisi, journal dimuat ulang                                                                                             |
| Gagal                   | status `FAILED` atau 5xx           | lencana FAILED, baris galat di telemetry, journal dimuat ulang                                                                               |
| SSE terputus            | `EventSource` error/close          | indikator `SSE TERPUTUS`, telemetry diberi satu baris `[SSE TERPUTUS] mencoba menyambung ulang …`, sambung ulang dengan backoff              |
| Server tidak terjangkau | `fetch` gagal / `status` gagal     | banner penuh lebar di atas kolom: `SERVER TIDAK TERJANGKAU` + tombol `COBA LAGI`; semua aksi disabled; data lama ditandai `(tidak terbarui)` |

---




## 4. Skema field (71 field, dari `GET /api/schema`)

**Sumber kebenaran skema adalah server.** Form dibangun dari `GET /api/schema`; tabel ini adalah isi yang diharapkan (71 field: Basic **19**, Advanced **25**, Expert **27**; tampil kumulatif 19 / 44 / 71) dan dipakai untuk memeriksa hasil render. Bila server mengirim jumlah, level, atau label yang berbeda, ikuti server dan laporkan selisihnya di laporan akhir (9.3 butir 6).

**Pemetaan kontrol:** `enum` → dropdown kustom; `bool` → toggle switch; `int`/`float` → input angka (min/maks ditampilkan sebagai teks bantuan; **tanpa** validasi di klien); `str` → input teks; `int_list`/`float_list` → input teks dipisah koma. Nilai `default` kosong (`null`) tampil sebagai placeholder "(kosong)". Untuk dropdown dengan default, opsi default diberi tanda "(default)".

**Kolom "Peringatan lunak"** berasal dari `warn` di skema dan ditampilkan sebagai teks bantuan dengan penanda kotak amber 8px di bawah field. Klien tidak menghitung kapan peringatan muncul; ia hanya menampilkan apa yang dikirim server.

#### Seksi 1: DATA: Data dan akun (7 field)

| Level | Key (tampil kecil, mono)    | Label                     | Kontrol         | Default     | Pilihan / rentang                   | Aktif bila | Peringatan lunak                                                       |
| ----- | --------------------------- | ------------------------- | --------------- | ----------- | ----------------------------------- | ---------- | ---------------------------------------------------------------------- |
| basic | `symbol`                    | Simbol                    | input teks      | `kosong`    | pola [A-Za-z0-9._#+-]{1,32}; wajib  |            |                                                                        |
| basic | `engine.mode`               | Mode simulasi             | dropdown kustom | `"ledger"`  | ledger · price                      |            |                                                                        |
| basic | `timeframe`                 | Timeframe bar             | dropdown kustom | `"M15"`     | M1 · M5 · M15 · M30 · H1 · H4 · D1  |            |                                                                        |
| basic | `history.lookback_days`     | Rentang riwayat (hari)    | input angka     | `365`       | min 30; maks 3650                   |            | < 365: kurang dari 1 tahun: sedikit rezim pasar                        |
| basic | `connector.source`          | Sumber data               | dropdown kustom | `"mt5_api"` | mt5_api · file_import · recorder_ea |            |                                                                        |
| basic | `account.mode`              | Mode akun                 | dropdown kustom | `"auto"`    | auto · demo · live                  |            | = demo: akun demo: slippage/spread tidak realistis; report diberi flag |
| basic | `account.reference_capital` | Modal referensi untuk DD% | input angka     | `kosong`    | > 0; boleh kosong                   |            |                                                                        |

#### Seksi 2: STRATEGI: Identitas strategi (7 field)

| Level    | Key (tampil kecil, mono)   | Label                                              | Kontrol                   | Default          | Pilihan / rentang                     | Aktif bila | Peringatan lunak |
| -------- | -------------------------- | -------------------------------------------------- | ------------------------- | ---------------- | ------------------------------------- | ---------- | ---------------- |
| basic    | `strategy.identity_source` | Sumber identitas strategi                          | dropdown kustom           | `"magic_number"` | magic_number · comment · manual_group |            |                  |
| basic    | `strategy.magics`          | Magic number (kosong = semua pada simbol ini)      | input teks (dipisah koma) | `[]`             | min 0                                 |            |                  |
| basic    | `strategy.version_tag`     | Tag versi strategi (deskriptif)                    | input teks                | `kosong`         | boleh kosong                          |            |                  |
| basic    | `strategy.version_from`    | Pakai deal sejak tanggal (batas versi, YYYY-MM-DD) | input teks                | `kosong`         | pola \d{4}-\d{2}-\d{2}; boleh kosong  |            |                  |
| advanced | `pooling.enabled`          | Pooling antar-strategi                             | toggle switch             | `false`          | —                                     |            |                  |
| advanced | `tags.horizon`             | Tag Horizon (deskriptif)                           | input teks                | `kosong`         | boleh kosong                          |            |                  |
| advanced | `tags.style`               | Tag Gaya (deskriptif)                              | input teks                | `kosong`         | boleh kosong                          |            |                  |

#### Seksi 3: LOT: Sizing / lot (3 field)

| Level | Key (tampil kecil, mono) | Label                                           | Kontrol         | Default                      | Pilihan / rentang                    | Aktif bila                    | Peringatan lunak                                                |
| ----- | ------------------------ | ----------------------------------------------- | --------------- | ---------------------------- | ------------------------------------ | ----------------------------- | --------------------------------------------------------------- |
| basic | `sizing.mode`            | Mode lot                                        | dropdown kustom | `"FIX_LOT"`                  | FIX_LOT · DYNAMIC_LOT                |                               |                                                                 |
| basic | `sizing.fix_lot.value`   | Lot evaluasi (kosong = lot historis terdeteksi) | input angka     | `kosong`                     | min 0.01; boleh kosong               | sizing.mode ∈ ['FIX_LOT']     | ≥ 10: lot besar (>= 10): hanya peringatan, tidak ada batas atas |
| basic | `sizing.dynamic_scope`   | Cakupan DYNAMIC LOT                             | dropdown kustom | `"fixed_lot_counterfactual"` | fixed_lot_counterfactual · as_traded | sizing.mode ∈ ['DYNAMIC_LOT'] |                                                                 |

#### Seksi 4: PERTANYAAN: Pertanyaan risiko (4 field)

| Level | Key (tampil kecil, mono) | Label                 | Kontrol         | Default  | Pilihan / rentang    | Aktif bila | Peringatan lunak |
| ----- | ------------------------ | --------------------- | --------------- | -------- | -------------------- | ---------- | ---------------- |
| basic | `question.x_pct`         | Ambang drawdown X (%) | input angka     | `20`     | min 1; maks 90       |            |                  |
| basic | `question.alpha`         | Alpha                 | input angka     | `0.05`   | min 0.001; maks 0.25 |            |                  |
| basic | `question.horizon.value` | Horizon               | input angka     | `120`    | min 20; maks 1000    |            |                  |
| basic | `question.horizon.unit`  | Satuan horizon        | dropdown kustom | `"days"` | days · trades        |            |                  |

#### Seksi 5: SIMULASI: Simulasi (8 field)

| Level    | Key (tampil kecil, mono)        | Label                               | Kontrol                   | Default                     | Pilihan / rentang                 | Aktif bila                                          | Peringatan lunak                                                                         |
| -------- | ------------------------------- | ----------------------------------- | ------------------------- | --------------------------- | --------------------------------- | --------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| advanced | `simulation.generator`          | Generator Mode L                    | dropdown kustom           | `"time_block"`              | time_block · per_trade_comparison |                                                     |                                                                                          |
| advanced | `simulation.block_length.mode`  | Mode panjang blok                   | dropdown kustom           | `"auto"`                    | auto · factor · manual            |                                                     |                                                                                          |
| advanced | `simulation.block_length.value` | Nilai panjang blok / faktor         | input angka               | `kosong`                    | min 1; boleh kosong               | simulation.block_length.mode ∈ ['factor', 'manual'] | ≤ 1: panjang blok 1 membuang dependensi (setara iid)                                     |
| advanced | `simulation.n_paths_total`      | Jumlah path total                   | input angka               | `100000`                    | min 10000; maks 1000000           |                                                     |                                                                                          |
| advanced | `simulation.outer_draws`        | Outer draw B                        | input angka               | `200`                       | min 50; maks 1000                 |                                                     | < 100: B kecil: CI kasar                                                                 |
| advanced | `simulation.factor_grid`        | Grid faktor eksposur k              | input teks (dipisah koma) | `[0.5, 1.0, 1.5, 2.0, 3.0]` | > 0                               |                                                     |                                                                                          |
| advanced | `simulation.bucket`             | Frekuensi blok                      | dropdown kustom           | `"1D"`                      | 1D · 4H · 1H                      |                                                     | ∈ ['1H', '4H']: blok pendek memperpanjang dependensi (OI-24); estimasi floating hanya 1D |
| advanced | `seed`                          | Seed induk (kosong = acak, dicatat) | input angka               | `kosong`                    | min 0; boleh kosong               |                                                     |                                                                                          |

#### Seksi 6: FLOATING_WAKTU: Drawdown mengambang dan waktu server (5 field)

| Level    | Key (tampil kecil, mono)  | Label                                | Kontrol         | Default          | Pilihan / rentang                    | Aktif bila                   | Peringatan lunak                            |
| -------- | ------------------------- | ------------------------------------ | --------------- | ---------------- | ------------------------------------ | ---------------------------- | ------------------------------------------- |
| advanced | `floating.mode`           | Drawdown mengambang                  | dropdown kustom | `"estimate_m15"` | off · estimate_m15 · recorder        |                              | = off: drawdown mengambang tidak tertangkap |
| advanced | `floating.contract_size`  | Contract size (kosong = dari simbol) | input angka     | `kosong`         | > 0; boleh kosong                    |                              |                                             |
| advanced | `server_time.mode`        | Zona waktu server                    | dropdown kustom | `"auto"`         | auto · fixed · zone · ny_close_plus7 |                              |                                             |
| advanced | `server_time.fixed_hours` | Offset tetap (jam)                   | input angka     | `kosong`         | min -12; maks 14; boleh kosong       | server_time.mode ∈ ['fixed'] |                                             |
| advanced | `server_time.zone`        | Nama zona IANA                       | input teks      | `kosong`         | boleh kosong                         | server_time.mode ∈ ['zone']  |                                             |

#### Seksi 7: MODEL_HARGA: Model harga (Mode P) (4 field)

| Level    | Key (tampil kecil, mono) | Label                  | Kontrol         | Default   | Pilihan / rentang    | Aktif bila              | Peringatan lunak                                |
| -------- | ------------------------ | ---------------------- | --------------- | --------- | -------------------- | ----------------------- | ----------------------------------------------- |
| advanced | `vol_model.model`        | Model volatilitas      | dropdown kustom | `"garch"` | garch · gjr · egarch | engine.mode ∈ ['price'] |                                                 |
| advanced | `vol_model.distribution` | Distribusi fitting     | dropdown kustom | `"t"`     | t · skewt · normal   | engine.mode ∈ ['price'] | = normal: normal meremehkan ekor                |
| expert   | `evt.tail_q`             | Threshold EVT (tail_q) | input angka     | `0.05`    | min 0.02; maks 0.1   | engine.mode ∈ ['price'] |                                                 |
| expert   | `mode_p.drift`           | Drift Mode P           | input angka     | `0`       | min 0                | engine.mode ∈ ['price'] | ≠ 0: drift tidak nol: peringatan keras (P3, P4) |

#### Seksi 8: EDGE: Kebijakan edge (3 field)

| Level  | Key (tampil kecil, mono) | Label                               | Kontrol         | Default    | Pilihan / rentang                              | Aktif bila                               | Peringatan lunak                                        |
| ------ | ------------------------ | ----------------------------------- | --------------- | ---------- | ---------------------------------------------- | ---------------------------------------- | ------------------------------------------------------- |
| expert | `edge.policy`            | Kebijakan edge                      | dropdown kustom | `"shrink"` | retain · shrink · shrink_point · zero · custom |                                          | = retain: optimistis: edge historis dipertahankan penuh |
| expert | `edge.s0`                | Prior skeptis s0 (Sharpe tahunan)   | input angka     | `0.5`      | min 0.1; maks 2.0                              | edge.policy ∈ ['shrink', 'shrink_point'] |                                                         |
| expert | `edge.custom_mu`         | Mean custom per blok (P\&L per lot) | input angka     | `kosong`   | boleh kosong                                   | edge.policy ∈ ['custom']                 |                                                         |

#### Seksi 9: KOMPUTASI: Komputasi dan validitas (4 field)

| Level  | Key (tampil kecil, mono)         | Label                      | Kontrol         | Default     | Pilihan / rentang  | Aktif bila | Peringatan lunak                        |
| ------ | -------------------------------- | -------------------------- | --------------- | ----------- | ------------------ | ---------- | --------------------------------------- |
| expert | `compute.workers`                | Worker                     | input angka     | `3`         | min 1; maks 7      |            | ≥ 7: tidak menyisakan core untuk sistem |
| expert | `compute.dtype`                  | dtype raw                  | dropdown kustom | `"float32"` | float32 · float64  |            |                                         |
| expert | `validity.max_age_market_hours`  | Umur maks (jam pasar buka) | input angka     | `168`       | min 1; maks 2000   |            |                                         |
| expert | `validity.max_new_data_fraction` | Fraksi data baru maks      | input angka     | `0.2`       | min 0.01; maks 1.0 |            |                                         |

#### Seksi 10: DETEKSI: Deteksi sizing (ambang sementara) (2 field)

| Level  | Key (tampil kecil, mono)      | Label                                                       | Kontrol     | Default | Pilihan / rentang | Aktif bila | Peringatan lunak |
| ------ | ----------------------------- | ----------------------------------------------------------- | ----------- | ------- | ----------------- | ---------- | ---------------- |
| expert | `sizing.detect.cv_near_fixed` | Ambang CV lot 'hampir tetap' (sementara, E-15)              | input angka | `0.05`  | min 0; maks 1     |            |                  |
| expert | `sizing.detect.rho_abs`       | Ambang /Spearman/ lot vs hasil sebelumnya (sementara, E-15) | input angka | `0.2`   | min 0.01; maks 1  |            |                  |

#### Seksi 11: FORECAST: Forecast (Mode F) (24 field)

| Level    | Key (tampil kecil, mono)               | Label                                      | Kontrol                   | Default            | Pilihan / rentang                                        | Aktif bila                                 | Peringatan lunak                                                                             |
| -------- | -------------------------------------- | ------------------------------------------ | ------------------------- | ------------------ | -------------------------------------------------------- | ------------------------------------------ | -------------------------------------------------------------------------------------------- |
| basic    | `forecast.enabled`                     | Aktifkan lapisan Forecast (Mode F)         | toggle switch             | `false`            | —                                                        |                                            |                                                                                              |
| advanced | `forecast.source`                      | Sumber klaim arah                          | dropdown kustom           | `"ea_audit"`       | ea_audit · model · both                                  | forecast.enabled ∈ [True]                  |                                                                                              |
| advanced | `forecast.primary_horizon_days`        | Horizon utama (hari)                       | dropdown kustom           | `1`                | 1 · 3 · 5                                                | forecast.enabled ∈ [True]                  |                                                                                              |
| advanced | `forecast.horizons_days`               | Himpunan horizon (hari)                    | input teks (dipisah koma) | `[1, 3, 5]`        | min 1; maks 20                                           | forecast.enabled ∈ [True]                  |                                                                                              |
| advanced | `forecast.drift_source`                | Sumber drift untuk kipas dan P(sentuh)     | dropdown kustom           | `"zero"`           | zero · shrunk_historical · signal_conditional · scenario | forecast.enabled ∈ [True]                  | = scenario: Skenario = stres; gerbang v0.4 menolak sebagai dasar keputusan (D-46).           |
| advanced | `forecast.model.kind`                  | Model ramalan                              | dropdown kustom           | `"baseline_logit"` | baseline_logit · garch_fhs                               | forecast.enabled ∈ [True]                  |                                                                                              |
| advanced | `forecast.costs.slippage_price`        | Slippage (satuan harga, round-turn)        | input angka               | `0.0`              | min 0                                                    | forecast.enabled ∈ [True]                  | = 0: Slippage 0 optimistis; isi dari deal (E-26) atau pakai pengali stres.                   |
| advanced | `forecast.costs.stress_multiplier`     | Pengali biaya stres                        | input angka               | `1.5`              | min 1.0; maks 5.0                                        | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.walk_forward.train_min`      | Sampel latih minimum (hari)                | input angka               | `500`              | min 250; maks 5000                                       | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.walk_forward.step`           | Langkah blok uji (hari)                    | input angka               | `20`               | min 5; maks 250                                          | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.walk_forward.embargo_days`   | Embargo setelah purge (hari)               | input angka               | `1`                | min 0; maks 20                                           | forecast.enabled ∈ [True]                  | < 1: Embargo 0: risiko bocoran lewat fitur yang bergulir.                                    |
| expert   | `forecast.ea_audit.n_perm`             | Jumlah permutasi                           | input angka               | `2000`             | min 500; maks 20000                                      | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.ea_audit.horizon_mode`       | Horizon audit EA                           | dropdown kustom           | `"median_holding"` | median_holding · fixed                                   | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.ea_audit.horizon_fixed_bars` | Horizon tetap (bar M15)                    | input angka               | `kosong`           | min 1; maks 2000; boleh kosong                           | forecast.ea_audit.horizon_mode ∈ ['fixed'] |                                                                                              |
| expert   | `forecast.skill.bss_ci_low_min`        | Batas bawah CI BSS minimum                 | input angka               | `0.0`              | min 0.0; maks 0.1                                        | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.skill.slope_lo`              | Kemiringan kalibrasi minimum               | input angka               | `0.8`              | min 0.5; maks 1.0                                        | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.skill.slope_hi`              | Kemiringan kalibrasi maksimum              | input angka               | `1.2`              | min 1.0; maks 1.5                                        | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.skill.fdr_q`                 | Tingkat FDR (Benjamini-Hochberg)           | input angka               | `0.1`              | min 0.01; maks 0.25                                      | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.skill.n_eff_min`             | n_eff minimum (model)                      | input angka               | `600`              | min 100; maks 100000                                     | forecast.enabled ∈ [True]                  | < 600: Di bawah 600 observasi independen, hit-rate 55% vs 50% tidak terdeteksi andal (A3.5). |
| expert   | `forecast.skill.n_eff_min_ea`          | n_eff minimum (audit EA)                   | input angka               | `250`              | min 50; maks 100000                                      | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.skill.forward_n_min`         | Ramalan forward minimum untuk DEMONSTRATED | input angka               | `100`              | min 30; maks 100000                                      | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.gate.min_p_edge`             | Selisih P(naik) minimum terhadap p_ref     | input angka               | `0.03`             | min 0.0; maks 0.3                                        | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.gate.min_ev_net_r_stress`    | EV bersih stres minimum (satuan R)         | input angka               | `0.0`              | min 0.0; maks 1.0                                        | forecast.enabled ∈ [True]                  |                                                                                              |
| expert   | `forecast.gate.max_forecast_age_min`   | Umur maksimum ramalan (menit)              | input angka               | `1440`             | min 5; maks 10080                                        | forecast.enabled ∈ [True]                  |                                                                                              |

### 4.1 Aturan lintas-field (10 aturan; ditegakkan server, dipakai untuk verifikasi tampilan)

| ID                                     | Tingkat | Pesan (tampil di panel validasi)                                                                               |
| -------------------------------------- | ------- | -------------------------------------------------------------------------------------------------------------- |
| `horizon_trades_requires_per_trade`    | error   | horizon dalam 'trades' hanya untuk mode pembanding per-trade (D-10)                                            |
| `custom_edge_requires_value`           | error   | kebijakan edge 'custom' wajib mengisi edge.custom_mu                                                           |
| `server_time_fixed_requires_hours`     | error   | offset tetap wajib mengisi server_time.fixed_hours                                                             |
| `server_time_zone_requires_name`       | error   | mode zona wajib mengisi server_time.zone                                                                       |
| `floating_needs_daily_bucket`          | error   | estimasi/rekaman floating hanya mendukung blok 1D di v1; pakai floating.mode = off atau bucket 1D              |
| `dynamic_as_traded_tail_unreliable`    | warning | DYNAMIC LOT as-traded: ekor tidak andal untuk sizing state-dependent; gerbang akan WAIT                        |
| `dynamic_counterfactual_not_passable`  | warning | counterfactual hanya menjawab risiko sinyal, bukan risiko EA asli; report berlabel dan gerbang tidak akan PASS |
| `reference_capital_missing`            | warning | modal referensi kosong: engine memakai saran otomatis; bila jendela memuat pendanaan awal akun, isi manual     |
| `forecast_horizon_fixed_requires_bars` | error   | horizon audit EA 'fixed' wajib mengisi forecast.ea_audit.horizon_fixed_bars                                    |
| `forecast_model_garch_needs_note`      | warning | garch_fhs untuk probabilitas arah belum punya bukti; wajib lolos E-24 sebelum dipakai (OI-30)                  |

Panel validasi menampilkan pesan yang dikirim server (bagian 7.2). Daftar di atas dipakai untuk memastikan setiap `rule_id` tampil apa adanya dan pesannya tidak terpotong, disingkat, atau diubah redaksinya. Klien tidak boleh menegakkan aturan-aturan ini sendiri.

---

### 4.2 Atribut deskriptor field (dari skema server)

Setiap field dikirim server sebagai satu objek:

```
{ key, label, section, level, type, control, default, min, max, options, requires, warn, help, wide }
```

- `default` mengisi nilai awal kontrol; jangan disalin ke kode.
- `wide: true` untuk field yang label atau teks bantuannya panjang (membentang 2 kolom).
- `requires` tidak dievaluasi klien. Penandaan tidak aktif hanya muncul bila server mengirim flag tersebut (3.3).
- `warn` dan `help` ditampilkan sebagai teks bantuan dan isi tooltip.
- Bila server mengirim atribut tambahan, abaikan dengan aman; bila atribut wajib tidak ada, tampilkan field tanpa teks bantuan dan catat sebagai temuan.

---

## 5. Desain visual

### 5.1 Arah

**Instrumen teknis gelap.** Latar `#07070D` (netral, bukan navy). Permukaan naik lewat 3 langkah warna netral. Kedalaman dibangun oleh **garis 1px dan tipografi**, bukan bayangan. Satu aksen hangat untuk aksi dan fokus; empat warna semantik untuk status. Mono untuk key, nilai, log, angka. Nada keseluruhan: spec sheet / panel instrumen — bukan landing page, bukan dashboard keuangan, bukan kartu kaca.

Haram di sini: kartu kaca, blur, glow, gradasi, bayangan, permukaan bernuansa biru/navy, aksen neon cyan, sudut membulat.

### 5.2 Token (wajib lewat CSS custom properties di `:root`)

```
--bg, --surface-1, --surface-2, --surface-3, --surface-4
--line, --line-strong
--text, --text-2, --text-3
--accent, --accent-ink, --focus
--ok, --warn, --err, --info
--space-1 .. --space-8        (4, 8, 12, 16, 20, 24, 32, 40 px)
--font-ui, --font-mono
--fs-display, --fs-h1, --fs-h2, --fs-label, --fs-body, --fs-mono, --fs-micro
--dur-fast, --dur-med, --ease
```

**Haram dipakai:** `--radius-*`, `--shadow-*`, `--accent-glow`.

**Aturan token:**

- Tidak ada nilai warna literal (hex/rgb/hsl) di luar `:root`. Semua komponen memakai `var(--…)`.
- Tidak ada `rgba(255,255,255,0.06)` untuk garis. Garis = warna opaque dari `--line` atau `--line-strong`.
- Tidak ada `transparent` untuk latar panel; permukaan selalu opaque.
- `--focus` boleh sama dengan `--accent` atau warna terang netral; harus ≥ 3:1 terhadap permukaan di sekitarnya.

### 5.3 Tipografi

- `--font-ui`: tumpukan font sistem (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`). `--font-mono`: `ui-monospace, "Cascadia Mono", Consolas, Menlo, monospace`. Tidak ada font diunduh, tidak ada `@font-face`.
- Skala pada 2560 (boleh ±1px; tidak boleh lebih kecil dari batas bawah):

| Peran                           | Ukuran       | Perlakuan                                   |
| ------------------------------- | ------------ | ------------------------------------------- |
| Nomor seksi (`--fs-display`)    | 30–36px mono | bobot 700, `tabular-nums`, warna `--text-3` |
| Judul halaman (`--fs-h1`)       | 18–20px      | uppercase, tracking 0.08em                  |
| Judul seksi / panel (`--fs-h2`) | 11–12px      | uppercase, tracking 0.12em                  |
| Label field (`--fs-label`)      | 12,5px       | bobot 600, kapital biasa                    |
| Isi / bantuan (`--fs-body`)     | 11,5–12px    | `--text-2`                                  |
| Mono data (`--fs-mono`)         | 11,5px / 1,5 | key, nilai, log; `tabular-nums`             |
| Micro (`--fs-micro`)            | 10,5px       | lencana, meta                               |

- Tidak ada teks di bawah 10,5px.
- **Dinamis, bukan kaku:** uppercase hanya untuk label mikro (judul seksi, judul panel, lencana); nama field dan isi memakai kapital biasa. Bobot bervariasi 400/600/700, bukan semua tebal. Minimal 3 tingkat ukuran berbeda dalam satu seksi. Angka besar hanya untuk nomor seksi.
- Tidak ada judul bergradasi, tidak ada `background-clip: text`, tidak ada teks dengan bayangan.
- Angka di log dan hitungan memakai `font-variant-numeric: tabular-nums`.

### 5.4 Warna dan kontras

Kontras diukur dengan rumus WCAG 2.x terhadap permukaan tempat elemen berada.

| Aturan                                                        | Ambang                                               |
| ------------------------------------------------------------- | ---------------------------------------------------- |
| Teks utama, judul, label, nilai                               | **≥ 7:1**                                            |
| Teks sekunder, bantuan, mono, placeholder, disabled, inactive | **≥ 4,5:1** (tidak boleh lebih rendah walau "redup") |
| Garis 1px (frame, pemisah, border kontrol, stroke SVG)        | **≥ 3:1**                                            |
| Warna semantik saat dipakai sebagai teks                      | ≥ 4,5:1                                              |
| Teks di atas bidang aksen                                     | ≥ 4,5:1 (pakai `--accent-ink`, bukan putih)          |

**Preset yang disarankan (boleh diubah asal lolos tabel di atas dan dilaporkan):**

| Token           | Nilai     | Terhadap `#07070D`  |
| --------------- | --------- | ------------------- |
| `--bg`          | `#07070D` | —                   |
| `--surface-1`   | `#0E0E15` | —                   |
| `--surface-2`   | `#14141C` | —                   |
| `--surface-3`   | `#1A1A24` | —                   |
| `--surface-4`   | `#22222E` | —                   |
| `--line`        | `#66667E` | 3,6:1               |
| `--line-strong` | `#8C8CA6` | 6,1:1               |
| `--text`        | `#F4F4FA` | 18,3:1              |
| `--text-2`      | `#D8D8E6` | 14,2:1              |
| `--text-3`      | `#B8B8CC` | 10,3:1              |
| `--accent`      | `#FF6A2B` | 7,0:1               |
| `--accent-ink`  | `#07070D` | 7,0:1 di atas aksen |
| `--ok`          | `#2BE37A` | 11,8:1              |
| `--warn`        | `#FFC53D` | 12,7:1              |
| `--err`         | `#FF2D3F` | 5,4:1               |
| `--info`        | `#4D9BFF` | 7,1:1               |

Aturan tambahan:

- **Tanpa navy.** Permukaan netral: selisih kanal R/G/B ≤ 6, dan tidak ada permukaan dengan hue 190–260°.
- **Tanpa aksen cyan/biru.** `--accent` harus hangat (oranye, amber, lime) atau magenta; tidak boleh biru/cyan.
- **Warna tidak pernah jadi satu-satunya pembeda.** Status selalu membawa kata (`OK`, `PERINGATAN`, `ERROR`, `IDLE`, `RUNNING`, `DONE`, `FAILED`, `SSE TERPUTUS`) dan/atau bentuk (kotak penanda 8px, bukan bulat).
- Saturasi: aksen dan warna semantik dipilih pekat, bukan pastel, bukan abu kebiruan.

### 5.5 Komponen dan state (semua wajib ada di CSS dan terbukti di layar)

| Komponen                     | State yang harus tampak berbeda                                                                                                                                                     |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tombol primer/sekunder/ghost | normal, hover (latar berubah), fokus (outline), aktif/tertekan (latar terbalik), disabled (garis putus + teks ≥ 4,5:1), memproses (label `MEMERIKSA…` / `MENJALANKAN…`, disabled)   |
| Input teks/angka             | normal, hover, fokus, error (garis `--err` + teks), inactive (dashed + label), disabled (dashed + label), placeholder (≥ 4,5:1)                                                     |
| Dropdown                     | tertutup, hover, terbuka (permukaan opaque `--surface-3`, garis `--line-strong`, **tanpa bayangan**), opsi hover, opsi terpilih (centang SVG 1px), opsi default (tanda `(default)`) |
| Toggle                       | off, on, fokus, disabled                                                                                                                                                            |
| Segmented level              | normal, hover, aktif (`--accent` + `--accent-ink`)                                                                                                                                  |
| Lencana status               | IDLE (netral), RUNNING (info + denyut 1,2s), DONE (ok), FAILED (err)                                                                                                                |
| Lencana level                | B / A / E (kotak 1px, warna beda per level)                                                                                                                                         |
| Header seksi                 | terbuka, terlipat (label tombol berubah, animasi tinggi ≤ 200ms)                                                                                                                    |
| Baris pesan                  | OK, PERINGATAN, ERROR                                                                                                                                                               |
| Panel konsol                 | memuat (`MEMUAT …`), berisi, kosong, galat, menggulir                                                                                                                               |
| Banner                       | server tidak terjangkau (penuh lebar, aksi disabled)                                                                                                                                |

**Cincin fokus:** `outline: 1px solid var(--focus); outline-offset: 1px` + perubahan latar. Ini **satu-satunya** pengecualian aturan 1px: bila dirasa kurang terlihat, `outline-width: 2px` diizinkan. Menghilangkan fokus tanpa pengganti (`outline: none`) haram.

**Hormati `prefers-reduced-motion: reduce`:** matikan denyut, transisi jadi 0ms.

### 5.6 Efek terlarang (bisa di-grep)

Dilarang di CSS maupun SVG:

- `linear-gradient`, `radial-gradient`, `conic-gradient`, `repeating-*-gradient`, `background-clip: text`.
- `filter`, `backdrop-filter`, `blur()`.
- `box-shadow`, `text-shadow`.
- `transform` (termasuk `translateY(-2px)` saat hover), `scale`, `rotate`.
- Animasi masuk saat muat (`fade-in-up`, `opacity: 0 → 1`, stagger).
- Spinner, skeleton, shimmer, progress bar animasi. Keadaan memuat = satu baris teks.
- Lebih dari satu `animation` berjalan bersamaan (hanya denyut lencana RUNNING yang boleh).
- Durasi transisi > 200ms untuk umpan balik.
- SVG: `rx`/`ry` > 0, gradasi, filter.

Yang **boleh**: transisi `color`, `background-color`, `border-color`, `opacity` (≤ 140ms) dan satu denyut lencana.

### 5.7 Daftar AI SLOP yang haram (dan penggantinya di dokumen ini)

| Pola terlarang                                            | Pengganti wajib                                        |
| --------------------------------------------------------- | ------------------------------------------------------ |
| Gradasi ungu–biru/pink di hero dan tombol                 | Aksen solid tunggal (5.4)                              |
| Blob gradasi blur / glow di belakang kartu                | Tanpa bayangan; kedalaman dari langkah permukaan (5.2) |
| Glassmorphism, kartu semi-transparan + blur               | Permukaan opaque (5.2)                                 |
| Tema navy/slate + aksen neon cyan                         | Latar `#07070D` netral + aksen hangat (5.1)            |
| Inter/system polos tanpa karakter                         | Skala tegas + mono untuk data (5.3)                    |
| Judul teks bergradien                                     | Teks solid (5.6)                                       |
| Hierarki seragam, semua teks berbobot sama                | ≥ 3 tingkat ukuran per seksi (1.4)                     |
| Emoji sebagai ikon (roket, kilau, gembok, grafik)         | SVG 1px inline atau kata (5.6)                         |
| Templat hero → 3 kartu → statistik → CTA → footer         | Shell panel 2 kolom 100vh (3)                          |
| Kartu seragam rounded besar, ikon kiri atas, 2 baris teks | Baris field tanpa kotak, pemisah 1px (3.3)             |
| Grid 3 kolom sejajar sempurna                             | Grid 12 kolom, `span` bervariasi (3.3)                 |
| Padding seragam tanpa titik fokus                         | Seksi lebih longgar dari baris field (1.4)             |
| Tombol pil gradien + naik saat hover                      | Tombol 0px, hover = warna (5.5)                        |
| Lencana pil kecil di atas judul ("Baru", "Beta")          | Lencana kotak 0px, hanya untuk status nyata            |
| `fade-in-up` pada setiap elemen                           | Tanpa animasi masuk (5.6)                              |
| Border 1px semi-transparan `rgba(255,255,255,.08)`        | 1px opaque ≥ 3:1 (5.4)                                 |
| Satu set ikon generik seragam di mana-mana                | Ikon seminimal mungkin, 1px, hanya bila perlu          |
| Teks klise "Seamless", "Powerful", "Unlock"               | Bahasa teknis Indonesia, istilah skema (7)             |
| Statistik palsu bulat (99.9%, 10x, 50K+)                  | Angka dari payload server; tanpa angka karangan (1.1)  |
| Testimoni, avatar, nama fiktif                            | Tidak ada (1.1)                                        |
| Dashboard KPI besar tanpa hubungan tugas                  | Panel teks, tanpa chart (1)                            |
| State kosong/error/loading tidak dirancang                | Semua state wajib (5.5, 7.6)                           |
| Spinner / skeleton / progress bar beranimasi              | Baris teks `MEMUAT …`, angka dari SSE (5.6)            |
| Dekorasi mengalahkan fungsi                               | Kepadatan dan hierarki (1.4)                           |
| Keputusan visual tanpa alasan                             | Laporan menyebut alasan (9.1)                          |

---

## 6. Interaksi

### 6.1 Kontrol (lokal, tanpa jaringan)

| #    | Interaksi                            | Perilaku                                                                                                |
| ---- | ------------------------------------ | ------------------------------------------------------------------------------------------------------- |
| I-1  | Hover/fokus pada tombol, input, opsi | Perubahan warna latar/garis, transisi `--dur-fast`. Tanpa gerakan.                                      |
| I-2  | Klik dropdown                        | Menu terbuka; hanya satu menu terbuka; klik opsi = nilai berganti + menu tertutup                       |
| I-3  | `Esc`, klik di luar, `Tab`           | Menutup menu                                                                                            |
| I-4  | Papan ketik dropdown                 | `↑/↓` sorotan, `Enter` memilih                                                                          |
| I-5  | Segmented Level                      | Tampil/sembunyi field per `data-level`; hitungan field ikut. Tidak memanggil server                     |
| I-6  | Toggle switch                        | On/off; nilai ikut terkirim saat Validasi/Jalankan                                                      |
| I-7  | Header seksi                         | Lipat/buka (`aria-expanded` ikut berubah)                                                               |
| I-8  | Tombol `?`                           | Tooltip dari `data-help` (dari skema) saat hover/fokus                                                  |
| I-9  | Tombol salin                         | Menyalin teks panel ke clipboard; label `TERSALIN` 1,2 detik; bila ditolak browser, label `GAGAL SALIN` |
| I-10 | Panel log                            | Dapat digulir. Telemetry hanya auto-scroll bila pengguna sedang berada di dasar panel                   |

### 6.2 Aksi (jaringan, wajib)

| #    | Interaksi               | Perilaku                                                                                                                                                                                                                                                                                   |
| ---- | ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| I-11 | Muat halaman            | paralel: `GET /api/schema`, `GET /api/status`, `GET /api/journal`, buka `EventSource('/api/events')`. Tampilkan keadaan memuat (3.6) sampai skema dan status tiba                                                                                                                          |
| I-12 | Klik **Validasi**       | tombol → `MEMERIKSA…` disabled; `POST /api/validate` dengan konfigurasi terkini; 200 → baris dari `errors[]`/`warnings[]`; 422 → baris ERROR dari `errors[]`; gagal jaringan → banner + baris galat                                                                                        |
| I-13 | Klik **Jalankan**       | kirim `POST /api/validate` lebih dulu; bila ada error, **jangan** kirim job dan tampilkan pesannya. Bila lolos: `POST /api/jobs`; 202 → `job_id` tampil, status `RUNNING`, tombol Validasi/Jalankan disabled; 409 → baris `job lain sedang berjalan`; 422 → baris error; 5xx → baris galat |
| I-14 | Event SSE               | setiap event menambah baris telemetry; event `state` mengubah lencana; `DONE` memuat report lalu journal; `FAILED` mengubah lencana lalu memuat journal                                                                                                                                    |
| I-15 | Klik **Journal**        | `GET /api/journal`, render ulang panel                                                                                                                                                                                                                                                     |
| I-16 | SSE terputus            | indikator `SSE TERPUTUS`, satu baris di telemetry, sambung ulang backoff 1s → 2s → 4s → 8s → maks 30s. Setelah tersambung, `GET /api/status` untuk menyelaraskan state. Tidak ada baris ganda                                                                                              |
| I-17 | Server tidak terjangkau | banner `SERVER TIDAK TERJANGKAU` + `COBA LAGI`; semua aksi disabled; panel terakhir ditandai `(tidak terbarui)`; `COBA LAGI` memanggil status, schema, journal, dan membuka ulang SSE                                                                                                      |

**Jangan menambah fitur di luar daftar ini tanpa persetujuan.** Yang dilarang khusus: mengubah nilai field secara otomatis, memajukan progres sendiri, memulai job dari tombol lain, memuat ulang halaman sebagai respons terhadap aksi.

---

## 7. Isi panel dan keadaan

Semua isi berasal dari server. Tidak ada teks contoh, tidak ada angka contoh.

### 7.1 Status

Lencana membaca `state` dari `GET /api/status` atau event SSE. Nilai yang dikenal: `IDLE`, `RUNNING`, `DONE`, `FAILED`. State lain ditampilkan apa adanya (uppercase) dengan gaya netral — **jangan** dipaksa jadi `IDLE`, dan catat sebagai temuan.

### 7.2 Hasil validasi

Format baris (satu baris per pesan, dari `errors[]` dan `warnings[]`):

```
OK: konfigurasi valid
PERINGATAN <rule_id>: <pesan dari server>
ERROR <rule_id>: <pesan dari server>
```

- Teks pesan dipakai **persis** dari server: jangan disingkat, diterjemahkan ulang, dipotong, atau diberi elipsis. Bungkus ke baris berikutnya.
- Bila server tidak mengirim `rule_id`, tampilkan pesannya saja.
- `OK` muncul bila `errors[]` kosong; peringatan boleh tetap tampil di bawahnya.
- Saat `errors[]` tidak kosong, tombol **Jalankan** disabled sampai validasi berikutnya bersih.
- Baris error yang key-nya dikenal menandai kontrol terkait dengan state error (3.3).

### 7.3 Telemetry

Satu baris per event: `[<STAGE> <pct>%] <pesan>`. Nama tahap mengikuti FINAL 16.7 (`LOADING_DATA`, `ASSEMBLING`, `SIMULATING`, `REPORTING`, `DONE`, `FAILED`). Persentase dari server; bila event tidak membawa persen, tampilkan tahapnya saja tanpa mengarang angka. Warna: tahap berjalan `--info`, `DONE` `--ok`, `FAILED` `--err`. Tanpa progress bar, tanpa grafik. Batas 500 baris (3.4).

### 7.4 Journal

`GET /api/journal` mengembalikan JSONL. Satu baris JSON = satu baris tampilan, dibungkus (`pre-wrap`), tidak dipotong. Kunci JSON boleh diberi warna sintaks ringan (kunci `--info`, string `--text-2`, angka `--warn`, `null` `--text-3`), semuanya ≥ 4,5:1. Baris yang gagal di-parse ditampilkan mentah dengan penanda `baris tidak valid` (`--err`) — jangan dibuang diam-diam.

### 7.5 Ringkasan report dan panel Forecast

- **Report:** dirender dari payload report sebagai baris berlabel (`k*`, `lot*`, `P(DD>X%)`, `validity`, dan field lain yang ada). Nilai `null`/tidak ada tampil sebagai `—`, bukan `0`.
- **Forecast (teks saja, D-57):** baris berlabel `directional_skill.status` (lencana: `NOT_AVAILABLE`, `INSUFFICIENT_DATA`, `NOT_DEMONSTRATED`, `HISTORICALLY_SUPPORTED`, `DEMONSTRATED`, `REVOKED`), `p_up` vs `p_ref`, `ev_net_r_stress`, alasan WAIT dari gerbang, dan peringatan label (`demo`, `scenario`, `HISTORICALLY_SUPPORTED`, lencana `--warn`).
- Status yang tidak ada di daftar ditampilkan apa adanya dengan gaya netral.

### 7.6 Keadaan kosong, memuat, dan galat (teks persis)

| Panel     | Kosong                                                                               | Memuat     | Galat                                       |
| --------- | ------------------------------------------------------------------------------------ | ---------- | ------------------------------------------- |
| Validasi  | `Belum ada validasi.`                                                                | `MEMUAT …` | `GAGAL MEMVALIDASI: <alasan>`               |
| Telemetry | `Belum ada telemetry.`                                                               | `MEMUAT …` | `[SSE TERPUTUS] mencoba menyambung ulang …` |
| Journal   | `Journal kosong.`                                                                    | `MEMUAT …` | `GAGAL MEMUAT JOURNAL: <alasan>`            |
| Report    | `Belum ada report. Hasil run muncul di sini sebagai teks (angka, flag, peringatan).` | `MEMUAT …` | `GAGAL MEMUAT REPORT: <alasan>`             |
| Forecast  | `Forecast belum tersedia untuk job ini.`                                             | `MEMUAT …` | `GAGAL MEMUAT FORECAST: <alasan>`           |

`<alasan>` diambil dari pesan server bila ada; bila tidak, dari jenis kegagalan (`HTTP 500`, `tidak ada koneksi`, `timeout`). Jangan menampilkan "terjadi kesalahan" tanpa keterangan.

---

## 8. Arsitektur berkas

Struktur mengikuti blueprint repo. WebUI terdiri dari **lima berkas**: dua berkas Python paket server, dan **tiga berkas frontend** — satu HTML, satu CSS, satu JS.

```
webui/                        [M2]
  __init__.py                 penanda paket
  server.py                   server Lab: API (1.5) + penyaji static/ (8.5)
  static/
    index.html                kerangka tetap; tanpa data
    style.css                 seluruh gaya: token, kerangka, komponen, panel
    app.js                    seluruh perilaku: API, state, render, komponen, boot
```

**Tidak ada berkas keempat.** Tanpa `css/`, tanpa `js/`, tanpa `vendor/`, tanpa berkas uji di dalam `static/`. Bila kelak perlu dipecah, itu keputusan baru di repo, bukan improvisasi agent. Bila repo sudah memiliki `webui/` dengan susunan lain, ikuti repo dan laporkan selisihnya; bagian ini berlaku bila `webui/` belum ada.

### 8.1 Peran tiap berkas

| Berkas        | Boleh berisi                                                                                 | Tidak boleh berisi                                                       |
| ------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `index.html`  | kerangka tetap: `<head>`, header, toolbar, banner, dua kolom, lima panel ber-id, wadah form  | baris field, nilai default, data/status server, `<style>`, `<script>` inline, atribut `on*` |
| `style.css`   | token `:root`, reset, kerangka, komponen, panel, satu `@media`                               | `@import`, `url()` ke berkas lain, warna literal di luar `:root`, efek 5.6 |
| `app.js`      | seluruh perilaku, dibagi enam bagian bernomor (8.2)                                          | `import`/`export`, `innerHTML` untuk data server, `console.log`, logika pagar |
| `server.py`   | penyajian tiga aset (8.5), API (1.5), header keamanan                                        | bind selain `127.0.0.1`, logika simulasi yang tempatnya di Lab Core       |
| `__init__.py` | penanda paket                                                                                | kode yang berjalan saat impor                                            |

`index.html` memuat tepat satu `<link rel="stylesheet" href="/static/style.css">` dan tepat satu `<script type="module" src="/static/app.js"></script>`. `type="module"` dipakai karena memberi strict mode, cakupan terpisah, dan eksekusi setelah DOM siap; **tidak ada** `import` di dalamnya. Bila kelak `app.js` dipecah, batas bagian 8.2 sudah menjadi calon berkas modul dan `index.html` cukup menunjuk satu titik masuk.

### 8.2 Bagian wajib di dalam `app.js`

Enam blok berurutan, masing-masing dibuka banner komentar yang memuat nomor dan namanya. Urutan ini yang dibaca reviewer; jangan menambah blok ketujuh atau menyisipkan kode di luar blok.

```
// ============ 1. API CONTRACT ============
// ============ 2. STATE ============
// ============ 3. RENDER: FORM ============
// ============ 4. RENDER: PANEL ============
// ============ 5. KOMPONEN UI ============
// ============ 6. BOOT ============
```

| Bagian              | Isi                                                                                   | Aturan                                                                                                                                                                                            |
| ------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 `API CONTRACT`    | daftar endpoint 1.5, `request()`, `connectEvents()`                                   | satu-satunya tempat `fetch`/`EventSource`; `POST` memasang `X-MC-Lab: 1` + `Content-Type: application/json`; timeout 15 dtk lewat `AbortController`; semua kegagalan dipetakan ke `{ok:false, kind, status?, message}` dengan `kind` = `network`, `http`, atau `parse`; tidak pernah melempar galat mentah ke render |
| 2 `STATE`           | satu objek `state`, `set()`, `subscribe()`                                            | bentuk: `{schema, status, level, validation, telemetry, journal, report, forecast, sse, offline}`; satu arah `state` → render; render tidak menulis state kecuali lewat aksi bernama                                                                                  |
| 3 `RENDER: FORM`    | skema → baris field; kumpulkan nilai per `data-key`                                   | tanpa default karangan; tipe ikut `type` (angka → number, boolean → boolean, daftar → array, sisanya string); tanpa validasi; `id` deterministik (8.6)                                                                                                                |
| 4 `RENDER: PANEL`   | lima panel: validasi, telemetry, journal, report, forecast                            | teks server apa adanya; `null` tampil `—`; telemetry maks 500 baris; keadaan 7.6                                                                                                                     |
| 5 `KOMPONEN UI`     | dropdown, toggle, seksi lipat, segmented level, tooltip, salin                        | hanya mengubah UI; tidak memanggil API langsung — lewat aksi bagian 6                                                                                                                               |
| 6 `BOOT`            | urutan mulai                                                                          | pasang listener → `GET /api/schema` dan `GET /api/status` paralel → render → buka SSE → muat journal; idempoten, aman dijalankan sekali                                                                 |

### 8.3 Bagian wajib di dalam `style.css`

Enam blok berurutan, masing-masing dibuka banner komentar:

```
/* 1. TOKENS */            :root — seluruh custom properties 5.2
/* 2. RESET & DASAR */     box-sizing, body, tipografi dasar, fokus
/* 3. KERANGKA */          header, toolbar, banner, dua kolom
/* 4. KOMPONEN */          field, input, dropdown, toggle, segmented, tombol, lencana, tooltip
/* 5. PANEL KONSOL */      lima panel, header, body, baris log
/* 6. EXTENSION POINTS */  ruang penambahan, dengan komentar aturan
```

- Token hanya di blok `:root` pertama; 0 warna literal di luarnya (A-16).
- Tanpa `@import`; `url()` hanya untuk `data:` bila benar-benar perlu.
- Tepat satu `@media` (`prefers-reduced-motion: reduce`, 5.6, A-13).
- CSS bersifat global: beri awalan kelas per bagian (mis. `field__`, `panel__`, `dd__`, `tb__`) agar tidak bentrok.

### 8.4 `index.html`

- `<!doctype html>`, `<html lang="id">`.
- `<head>` berurutan: `charset="utf-8"`; viewport `width=device-width, initial-scale=1` (tanpa `user-scalable=no`); `color-scheme` `dark`; `<title>MC LAB — Panel Kontrol</title>`; `<link rel="icon" href="data:,">`; stylesheet; script module.
- `<link rel="icon" href="data:,">` mencegah permintaan `favicon.ico` yang gagal dan mengotori konsol (A-17).
- `<body>` adalah kerangka tetap bagian 3: `.app` → header → toolbar → banner offline (`hidden`) → dua kolom. Kolom kiri: `#form-sections` kosong. Kolom kanan: lima panel, masing-masing header tetap + body kosong.
- id yang wajib sudah ada di HTML, bukan dibuat JS: `#status-badge`, `#btn-validate`, `#btn-run`, `#btn-journal`, `#panel-validation`, `#panel-telemetry`, `#panel-journal`, `#panel-report`, `#panel-forecast`, ditambah wadah `#form-sections` dan elemen `#tooltip` (`hidden`).
- Teks tetap (judul, judul panel, label tombol, `JOB —`, `SSE MENYAMBUNG`) boleh ada di HTML. Teks keadaan (memuat, kosong, galat, status, jumlah field) diisi `app.js` dari data nyata.
- `<noscript>` berisi satu baris `WebUI memerlukan JavaScript.` dengan kelas yang sama, tanpa atribut `style`.

### 8.5 `server.py`

Kerangka web yang dipakai milik blueprint; yang diatur di sini hanya bagian yang menyentuh tiga berkas di atas.

- **Rute aset.** `GET /` dan `GET /static/index.html` → `static/index.html`; `GET /static/style.css` → `static/style.css`; `GET /static/app.js` → `static/app.js`. Selain itu 404.
- **Daftar putih, bukan sanitasi path.** Hanya tiga nama itu yang dilayani; nama diambil dari peta tetap, bukan digabung dari path permintaan. Tidak ada `..`, tidak ada listing direktori, `server.py` dan `__init__.py` tidak pernah tersaji.
- **MIME eksplisit.** `text/html; charset=utf-8`, `text/css; charset=utf-8`, `text/javascript; charset=utf-8`. Jangan andalkan tebakan MIME sistem operasi.
- **Header keamanan.** `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, dan CSP `default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`. Bila blueprint sudah menetapkan CSP lain, ikuti blueprint dan laporkan selisihnya.
- **Cache.** `/api/*` → `Cache-Control: no-store`; tiga aset → `Cache-Control: no-cache` agar perubahan saat pengembangan langsung terlihat.
- **Tetap berlaku:** bind `127.0.0.1`, cek header `Host`, `POST` tanpa `X-MC-Lab: 1` ditolak (1.3, B-13).
- Bila memakai `http.server` stdlib, jangan pakai `SimpleHTTPRequestHandler` apa adanya: ia menyajikan seluruh isi direktori dan tidak memasang header di atas. Turunkan atau bungkus sendiri.

### 8.6 Aturan umum lintas berkas

- **Tanpa gaya inline:** 0 atribut `style` di HTML; semua lewat kelas. Pengecualian: atribut `hidden`.
- **Tanpa handler inline:** 0 atribut `on*`; semua listener dipasang di `app.js` bagian 6.
- **`id`/`name` deterministik:** `id="f-" + key.replace(/\./g,"-")`, `name=key`.
- Render memakai `createElement`/`textContent` untuk teks dari server — jangan `innerHTML` untuk data.
- Aksesibilitas: `aria-live="polite"` pada lencana status dan ringkasan validasi; `role="listbox"`/`option`, `aria-expanded`, `aria-selected`, `aria-activedescendant` pada dropdown; `aria-expanded` pada header seksi.
- **Komentar struktur wajib:** banner bernomor di `app.js` (8.2) dan `style.css` (8.3); bagian `API CONTRACT` memuat daftar endpoint yang dipakai beserta bentuk galat yang dipetakan.
- Tanpa `console.log`. `console.error`/`console.warn` hanya untuk kegagalan nyata.
- Tanpa `import`/`export`, tanpa berkas keempat, tanpa langkah build.

---

## 9. Daftar periksa penerimaan

Dua kelompok: **A** untuk aturan visual dan struktur, **B** untuk integrasi dan perilaku. Semua dijalankan terhadap server yang hidup, bukan terhadap berkas statis.



### 9.1 Kelompok A — visual dan struktur

| #    | Pemeriksaan                                                                                                                                               | Cara                                                        |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| A-1  | Lima berkas persis seperti 8: `webui/__init__.py`, `webui/server.py`, `static/index.html`, `static/app.js`, `static/style.css`; tidak ada berkas CSS/JS lain di `static/`; tanpa langkah build, tanpa dependensi | `find webui -type f`, `package.json` tidak ada |
| A-2  | Tanpa aset eksternal: 0 URL absolut (`http://`/`https://`) di HTML/CSS/JS, 0 CDN, 0 `@font-face`, 0 `<link>` ke luar                                      | `grep`                                                      |
| A-3  | Field yang dirender = isi `GET /api/schema`; key cocok bagian 4 (selisih dilaporkan)                                                                      | bandingkan respons dengan DOM                               |
| A-4  | Level: 19 / 44 / 71 field terlihat pada skema 71 field                                                                                                    | Playwright klik + hitung                                    |
| A-5  | Dropdown: buka, `Esc`, klik luar, satu terbuka, keyboard                                                                                                  | Playwright                                                  |
| A-6  | Tombol disabled pada keadaan yang benar (RUNNING, offline, error validasi)                                                                                | Playwright, dua keadaan                                     |
| A-7  | 2560×1440 dan 1920×1080: tanpa gulir halaman, tanpa gulir horizontal, tanpa teks terpotong; di 2560×1440 seluruh 19 field Basic dan kelima panel terlihat | Playwright `scrollWidth`/`scrollHeight`, screenshot         |
| A-8  | Kontras: teks utama ≥ 7:1; teks sekunder ≥ 4,5:1; garis 1px ≥ 3:1; placeholder/disabled/inactive ≥ 4,5:1                                                  | skrip hitung; laporkan rasio terendah                       |
| A-9  | `prefers-reduced-motion` mematikan denyut                                                                                                                 | emulasi media                                               |
| A-10 | `border-radius` 0 di semua elemen; `rx`/`ry` = 0                                                                                                          | computed + `grep`                                           |
| A-11 | Tanpa gradasi/glow/blur/shadow/transform/spinner/skeleton                                                                                                 | `grep` + computed `boxShadow`/`transform`/`filter` = `none` |
| A-12 | Tanpa emoji/pictograph (U+1F300–U+1FAFF, U+2600–U+27BF, U+FE0F)                                                                                           | regex Unicode                                               |
| A-13 | Hanya satu `@media`: `prefers-reduced-motion`                                                                                                             | `grep @media`                                               |
| A-14 | Latar `rgb(7, 7, 13)`; tidak ada permukaan navy (hue 190–260°)                                                                                            | computed + skrip                                            |
| A-15 | Semua border 0 atau 1px; stroke SVG 1 (kecuali outline fokus ≤ 2px)                                                                                       | computed `borderWidth`                                      |
| A-16 | Warna hanya lewat token: 0 hex di luar `:root`; 0 atribut `style`                                                                                         | `grep`                                                      |
| A-17 | Konsol bersih saat muat, saat validasi, saat job berjalan                                                                                                 | Playwright: 0 error, 0 warning                              |
| A-18 | `index.html`: tepat satu `<link rel=stylesheet>` dan satu `<script type=module>`; 0 `<style>`, 0 `<script>` inline, 0 atribut `on*`; 0 `import`/`export` di `app.js` | `grep` + parser HTML |
| A-19 | Tiga aset tersaji 200 dengan MIME benar, `nosniff`, dan CSP; `GET /` = `index.html`; nama lain di `/static/` 404; `/static/../server.py` 404 | `curl -i` |
| A-20 | `app.js` dan `style.css` memuat enam banner bagian bernomor sesuai 8.2/8.3, berurutan | `grep` banner |

### 9.2 Kelompok B — integrasi dan perilaku

| #    | Pemeriksaan                                                                                                                                | Cara                                        |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------- |
| B-1  | Form dibangun dari `GET /api/schema`: ubah satu field di server (label/level/tambah field) → UI ikut berubah tanpa menyentuh kode frontend | ubah respons server, muat ulang, bandingkan |
| B-2  | Semua `POST` membawa `X-MC-Lab: 1`; tidak ada permintaan ke origin lain                                                                    | catat request Playwright                    |
| B-3  | Validasi: konfigurasi valid → baris `OK`; konfigurasi ditolak → baris `ERROR` dari server, tombol Jalankan disabled                        | dua konfigurasi nyata                       |
| B-4  | Jalankan: 202 → `RUNNING`, `job_id` tampil, Validasi/Jalankan disabled; 409 → pesan; 422 → pesan                                           | picu ketiga kasus                           |
| B-5  | SSE: tahap masuk berurutan dengan persen dari server; `DONE` memuat report lalu journal                                                    | job nyata                                   |
| B-6  | SSE diputus (matikan jaringan/server sementara): indikator `SSE TERPUTUS`, satu baris, sambung ulang, tidak ada baris ganda                | Playwright route abort                      |
| B-7  | Server mati: banner, semua aksi disabled, `COBA LAGI` memulihkan tanpa reload halaman                                                      | matikan server, nyalakan lagi               |
| B-8  | Tidak ada data karangan: 0 state/persen/job id/pesan hardcoded di JS selain label UI                                                       | `grep` + baca kode                          |
| B-9  | Tidak ada logika pagar di JS: 10 rule id (4.1) tidak muncul sebagai kondisi                                                                | `grep` rule id                              |
| B-10 | Tidak ada tombol tanpa fungsi: setiap tombol memanggil API atau mengubah UI nyata                                                          | audit manual                                |
| B-11 | Report dan forecast dirender dari payload; nilai hilang tampil `—`, bukan `0`                                                              | job nyata + payload tanpa field             |
| B-12 | Tidak ada jalur pengiriman order di UI                                                                                                     | audit manual                                |
| B-13 | Server: bind `127.0.0.1`, cek header `Host`, tolak `POST` tanpa `X-MC-Lab`                                                                 | catat bukti dari sisi server                |

### 9.3 Laporan akhir agent (format)

1. Lokasi lima berkas dan isi tiap bagian bernomor di `app.js`/`style.css` (satu baris per bagian).
2. Hasil A-1 sampai A-20 dan B-1 sampai B-13 (lulus/gagal, bukti singkat).
3. Screenshot 2560×1440: idle, job berjalan, selesai, server mati; plus 1920×1080.
4. Tabel kontras terukur: rasio terendah untuk teks utama, teks sekunder, garis, dan warna semantik.
5. Keputusan desain: hue aksen, skala tipografi, lebar kolom, alasan — satu paragraf.
6. Temuan: endpoint yang tidak ada di blueprint, field yang berbeda dari bagian 4, state yang tidak dikenal, penyimpangan lain.
