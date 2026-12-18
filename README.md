# mclab — Monte Carlo Lab

Lab riset Python untuk estimasi risiko (Monte Carlo atas riwayat deal MT5).
**Murni R&D**: tidak terhubung ke sistem trading mana pun (D-36, D-50). Output adalah estimasi dengan ketidakpastian, bukan klaim akurasi atau edge.

## ▶ Preview WebUI Control Panel

[![Buka Preview WebUI Control Panel](https://img.shields.io/badge/%E2%96%B6_BUKA_PREVIEW_WebUI-1f6feb?style=for-the-badge)](https://onl1vxr000rnd.github.io/MC_PROJECT_EXP1/)

Klik tombol di atas untuk melihat tampilan WebUI Control Panel langsung di browser (GitHub Pages, statis). Preview memakai skema parameter asli (71 field, 11 seksi) dan fixture report golden; validasi dan simulasi berjalan di aplikasi lokal lewat langkah di bawah.

## Cara menjalankan (satu langkah)

1. Pasang Python 3.13+ dari https://www.python.org/downloads/ (centang "Add python.exe to PATH").
2. Windows: klik dua kali `start.bat`. Linux/macOS: jalankan `./start.sh`. VS Code: `Ctrl+Shift+B` (task **Start Monte Carlo Lab (WebUI)**) atau F5.
3. Taruh data di `data/deals.csv` dan `data/bars.csv`, atau isi path-nya di panel **SUMBER DATA** pada WebUI.
4. Browser default (Edge/Chrome) terbuka otomatis di `http://127.0.0.1:8008/`; tekan Ctrl+C di jendela untuk berhenti.
5. Jalan pertama menyiapkan `.venv` dan dependensi (butuh internet, sekali saja); Chromium/Playwright tidak diperlukan.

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

Dokumen pegangan: `docs/prd/PRD-00 Master.md`, lalu `docs/prd/PRD-Mx ...`. Rencana finalisasi M3–M6 (VETO pemilik): `docs/prd/PRD-Final Scope Plan.md`. Status gelombang W0–W6 dan sisa pekerjaan milik pemilik: `docs/progress-M3-M6.md`; ambang beku v1: `thresholds/frozen-v1.json` (CR: `docs/cr/CR-2026-12-18-thresholds-v1.md`).
