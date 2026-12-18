# PRD-M3 — Sumber Data Otomatis dari Terminal MT5

Status: selesai 2026-12-18. Melengkapi PRD-00, PRD-M1 (pipeline), PRD-M2 (WebUI).

## Tujuan
Pemilik cukup membuka terminal MT5 (sudah login) lalu menjalankan `start.py`; deals, bars,
saldo, dan spesifikasi simbol terbaca otomatis tanpa mengetik path atau parameter manual.
Bila terminal tidak tersedia, berkas CSV tetap jalan (bukan fallback diam-diam: tercatat).

## Non-goals (fase ini)
- Recorder EA MQL5 (kompilasi/uji di terminal) dan pemakaian snapshot untuk estimasi
  floating — baru masuk M4; pembaca berkasnya sudah ada.
- Mengisi otomatis `server_time` di config (offset dideteksi `server_clock()`, belum ditulis
  balik ke config).
- Memasang paket `MetaTrader5` atau mengubah terminal MS Windows.

## User stories + kriteria terima
1. **Membaca riwayat otomatis.** Sebagai pemilik di Windows dengan MT5 terbuka, saya jalankan
   `start.py` lalu job WebUI — deals/bars/saldo diambil dari terminal.
   AC: `connector.source` default `mt5_api`; `load_inputs` memanggil deals, bars, account_info;
   job lulus memakai `balance_now` akun; kegagalan terminal → pesan berisi `last_error`.
2. **Tetap bisa CSV.** Sebagai pemilik tanpa MT5 (atau non-Windows), saya isi `data/deals.csv`
   — job tetap jalan.
   AC: `mt5_api` tak tersedia + ada path CSV → `source=file_import` dengan `notice` eksplisit;
   tanpa keduanya → `ValueError` menyebut `--deals`.
3. **Read-only.** AC: tidak ada panggilan trading di `src/`; semua panggilan MT5 lewat
   `READ_ONLY_CALLS`; panggilan di luar daftar → `PermissionError`.
4. **Recorder EA opsional.** AC: `recorder_ea` memakai CSV/MT5 untuk deals/bar dan membaca
   `mclab_equity_*.csv` / `mclab_positions_*.csv` sesuai kontrak 7.17 (pemisah `;`).
5. **Uji coba pertama tanpa MT5.** AC: `data/deals.csv` + `data/bars.csv` ada di repo dan
   `mclab run` menghasilkan report.
6. **Panel WebUI jujur.** AC: `/api/data` memuat `mt5_available`, `mt5_detail`; panel
   menampilkan status terminal; layout tidak overflow di 390 px dan 1280 px.

## Metrik keberhasilan
- Jumlah langkah manual untuk run pertama di PC Windows dengan MT5 terbuka: 1 (`start.py`).
- Semua tes (`scripts/check`) hijau; tidak ada error terminal yang ditelan.

## Ruang lingkup rilis pertama
`mt5_api.py`, `recorder_ea.py` (pembaca), `mt5_status.py`, `source.py`, integrasi
CLI/WebUI/start.py, data sampel `data/`, tes unit + WebUI.

## Berikutnya (urutan)
M4: kompilasi Recorder EA + `floating.mode=recorder` memakai snapshot → M5: gate produksi
→ M6: forecast.
