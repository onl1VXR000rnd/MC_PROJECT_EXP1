"""Tes benchmark E-12 (FR-M1-25, AC-25.2/25.3)."""

from pathlib import Path

from mclab.tools.bench import machine_spec, run_bench, synthetic_deals


def test_bench_writes_results_and_determinism(tmp_path):
    dest = run_bench(quick=True, out_dir=tmp_path, sizes=[400], path_counts=[300])
    data = json_load(dest)
    assert data["determinism_ok"] is True
    assert data["results"], "harus ada baris hasil"
    row = data["results"][0]
    for key in ("wall_s", "peak_rss_mb", "workers", "n_paths", "n_positions"):
        assert key in row
    assert data["machine"]["python"] and data["machine"]["numpy"]
    assert "ambang" in data["note"]


def json_load(path: Path):
    import json

    return json.loads(path.read_text(encoding="utf-8"))


def test_machine_spec_has_python_and_numpy():
    spec = machine_spec()
    assert spec["python"] and spec["numpy"] and spec["cpu_count"] >= 1


def test_synthetic_deals_contract():
    deals = synthetic_deals(60)
    assert set(
        [
            "time",
            "type",
            "entry",
            "magic",
            "position_id",
            "volume",
            "price",
            "commission",
            "swap",
            "profit",
            "fee",
            "symbol",
        ]
    ) <= set(deals.columns)
    assert deals["position_id"].nunique() == 60


def test_synthetic_deals_rejects_tiny_ledger():
    import pytest

    with pytest.raises(ValueError):
        synthetic_deals(10)
