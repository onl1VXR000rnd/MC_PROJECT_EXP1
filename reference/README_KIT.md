# Reference Kit: Monte Carlo Lab (`mclab_reference_kit.zip`)

Kode referensi + golden test + contoh data untuk PRD-00 / PRD-M1. **Berkas datar** (bukan paket). Dibuka ke `reference/` di repo (READ-ONLY).

## Isi

| Berkas | Fungsi |
|---|---|
| `snip_final.py` | Seluruh kode risk layer (monolit) |
| `pipeline.py` | Pipeline Mode L + CLI (**hanya 12 dari 20 kunci report**; lihat PRD-M1 FR-M1-18) |
| `gate_consumer.py` | Gerbang v0.3 (= FINAL 15.3) |
| `snip_addendum.py` | Mode F + gerbang v0.4 (`evaluate_gate_v04`); impor `from gate_consumer import ...` |
| `webui_server.py` | Server WebUI stdlib (M2) |
| `test_final.py`, `test_schema.py`, `test_gate_v03.py`, `test_pipeline.py` | Golden risk layer (M1) |
| `test_gate_v04.py` | Golden gerbang v0.4 (M1) |
| `test_webui.py` | Golden WebUI (M2; butuh Playwright + Chromium) |
| `test_addendum.py`, `test_addendum_power.py`, `test_addendum_params.py` | Golden Mode F dan parameter tambahan (M6) |
| `param_schema.json` | 47 parameter, 8 aturan (`mc-params/0.3.0`) |
| `param_schema_addendum.json` | 24 parameter, 2 aturan (tambahan A01) |
| `param_schema_merged_v04.json` | Gabungan: 71 parameter, 10 aturan (`mc-params/0.4.0`) |
| `report_sample_v03.json`, `report_sample_v04.json`, `forecast_block_v04.json`, `config_sample.json` | Contoh; angka = **placeholder ilustrasi** |

## Cara menjalankan

Python 3.13, numpy, pandas, scipy, arch (lihat versi di bawah). Dari folder kit:

```
python test_final.py
python test_schema.py
python test_gate_v03.py
python test_pipeline.py
python test_gate_v04.py
python test_addendum.py && python test_addendum_power.py && python test_addendum_params.py
python test_webui.py        # butuh playwright + chromium
```

Keluaran terakhir tiap skrip berisi "OK". Skrip bukan fungsi `test_*`; pemindahan ke pytest mengikuti aturan PRD-00 §7.3 (hanya impor, pembungkus fungsi, jalur fixture; GX-01, GX-02).

## Hasil yang diverifikasi (folder bersih, 2026-12-09)

| Skrip | Hasil |
|---|---|
| `test_final.py` | `ALL OK FINAL` |
| `test_schema.py` | `ALL OK schema: 47 parameter` (dengan `param_schema_merged_v04.json` sebagai `param_schema.json`: `71 parameter`) |
| `test_gate_v03.py` | `gate v0.3 S1-S11 OK` |
| `test_pipeline.py` | `ALL OK pipeline` (juga dengan skema gabungan) |
| `test_gate_v04.py` | `gate v0.4 F1-F12 + invarian OK` |
| `test_addendum*.py` | OK (params: 24 parameter; 2 aturan; total 71) |
| `test_webui.py` | `ALL OK webui` |

Versi: Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5, arch 9.0.0.

## Batasan (jujur)

- Semua data **sintetis**; tidak ada data akun. Dijalankan di **Linux**; **belum** di Windows.
- Angka di contoh dan di dokumen desain adalah hasil terukur pada data sintetis, **bukan bukti kegunaan metode** pada pasar nyata.
- `pipeline.py` menghasilkan report `mc-report/0.3.0` parsial; produk M1 menghasilkan `0.4.0` lengkap (GX-01).
- Tes lama `test_gate_sample.py` sengaja tidak disertakan (usang; diganti `test_gate_v03.py`).
- Kode MQL5 dan konektor MT5 **tidak** ada di kit (belum pernah dijalankan; M3, M4).
