# mclab — Monte Carlo Lab

Lab riset Python untuk estimasi risiko (Monte Carlo atas riwayat deal MT5).
**Murni R&D**: tidak terhubung ke sistem trading mana pun (D-36, D-50). Output adalah estimasi dengan ketidakpastian, bukan klaim akurasi atau edge.

## ▶ Preview WebUI Control Panel

[![Buka Preview WebUI Control Panel](https://img.shields.io/badge/%E2%96%B6_BUKA_PREVIEW_WebUI-1f6feb?style=for-the-badge)](https://onl1vxr000rnd.github.io/MC_PROJECT_EXP1/)

Klik tombol di atas untuk melihat tampilan WebUI Control Panel langsung di browser (GitHub Pages, statis). Preview memakai skema parameter asli (71 field, 11 seksi) dan fixture report golden; validasi dan simulasi berjalan di aplikasi lokal lewat langkah di bawah.

## Cara menjalankan (satu langkah)

- **Windows**: klik dua kali `start.bat`.
- **Linux / macOS**: jalankan `./start.sh`.
- **VS Code**: buka folder repo, lalu jalankan task **Start Monte Carlo Lab (WebUI)** (`Ctrl+Shift+B`, atau Terminal → Run Task). F5 juga bisa.

Satu entry point itu (`start.py`) otomatis:

1. menyiapkan `.venv` dan dependensi saat pertama kali dijalankan (butuh Python 3.13+ dan internet, sekali saja);
2. mencari data di `data/deals.csv` dan `data/bars.csv` (atau `deals.csv` / `bars.csv`; bisa juga `--deals` / `--bars`);
3. menjalankan WebUI di `http://127.0.0.1:8008/` dan membuka browser default (Edge/Chrome) otomatis.

Tidak perlu `playwright install chromium` untuk menjalankan program — Chromium hanya untuk tes UI otomatis. Butuh `--no-open` / `--port`? Lihat `python start.py --help`.

## Perintah pengembang

```
pip install -e .[dev]
scripts/check                 # ruff check + ruff format --check + pytest -q
mclab run config.json --deals deals.csv --bars bars.csv --out runs/<id>/report.json
mclab validate-config config.json
mclab gate runs/<id>/report.json --live live.json
mclab bench
```

Preview statis dibangun ulang dengan `.venv/bin/python scripts/build_preview.py` (atau `python` di `.venv`).

Dokumen pegangan: `docs/prd/PRD-00 Master.md`, lalu `docs/prd/PRD-Mx ...`.
