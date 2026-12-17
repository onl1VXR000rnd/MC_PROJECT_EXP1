# mclab — Monte Carlo Lab

Lab riset Python untuk estimasi risiko (Monte Carlo atas riwayat deal MT5).
**Murni R&D**: tidak terhubung ke sistem trading mana pun (D-36, D-50). Output adalah estimasi dengan ketidakpastian, bukan klaim akurasi atau edge.

## Perintah

```
pip install -e .[dev]
scripts/check                 # ruff check + ruff format --check + pytest -q
mclab run config.json --deals deals.csv --bars bars.csv --out runs/<id>/report.json
mclab validate-config config.json
mclab gate runs/<id>/report.json --live live.json
mclab bench
```

Dokumen pegangan: `docs/prd/PRD-00 Master.md`, lalu `docs/prd/PRD-Mx ...`.
