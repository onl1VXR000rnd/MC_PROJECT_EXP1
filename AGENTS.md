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
- **Jangan** meng-commit kredensial rahasia (token, API key). Sejak CR 2026-12-17 (disetujui pemilik), repo ini privat/lokal dan `.gitignore` minimal — `data/`, `runs/`, dan `.env` **tidak** dikecualikan; semua aspek dev diunggah ke remote.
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
