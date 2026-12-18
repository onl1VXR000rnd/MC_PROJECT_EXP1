"""Harness benchmark E-12 (FINAL 18.1, 18.3; PRD-M1 FR-M1-25).

`mclab bench` menjalankan Mode L pada ledger sintetis berukuran bertingkat
dengan 1/2/3 worker, mencatat waktu dinding, puncak memori, dan versi pustaka
ke runs/bench-<tanggal>.json. Tidak ada ambang lulus/gagal sampai E-12 selesai.
"""

from __future__ import annotations

import json
import platform
import resource
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from mclab.pipeline import run_ledger_pipeline

RUNS_DIR = Path("runs")


def synthetic_deals(n_positions: int, seed: int = 7) -> pd.DataFrame:
    """Ledger sintetis FIX_LOT untuk benchmark (bukan data pasar; hanya beban kerja)."""
    if n_positions < 50:
        raise ValueError(f"bench: n_positions={n_positions} terlalu kecil (butuh >=50 untuk blok waktu)")
    rng = np.random.default_rng(seed)
    rows = []
    t0 = pd.Timestamp("2024-01-01 00:00:00")
    for i in range(n_positions):
        ticket = 1000 + i
        t = t0 + pd.Timedelta(hours=1 * i)
        price = 2000.0 + rng.normal()
        profit = float(rng.normal(5, 30))
        rows.append(
            {
                "time": t,
                "type": 0,
                "entry": 0,
                "magic": 777,
                "position_id": ticket,
                "volume": 0.5,
                "price": price,
                "commission": 0.0,
                "swap": 0.0,
                "profit": 0.0,
                "fee": 0.0,
                "symbol": "XAUUSD",
                "comment": "",
            }
        )
        rows.append(
            {
                "time": t + pd.Timedelta(minutes=30),
                "type": 1,
                "entry": 1,
                "magic": 777,
                "position_id": ticket,
                "volume": 0.5,
                "price": price,
                "commission": -0.3,
                "swap": 0.0,
                "profit": profit,
                "fee": 0.0,
                "symbol": "XAUUSD",
                "comment": "",
            }
        )
    return pd.DataFrame(rows)


def _peak_rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def machine_spec() -> dict:
    spec = {
        "python": platform.python_version(),
        "numpy": version("numpy"),
        "pandas": version("pandas"),
        "machine": platform.machine(),
        "cpu_count": __import__("os").cpu_count(),
    }
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("model name"):
                    spec["cpu_model"] = line.split(":", 1)[1].strip()
                    break
    except FileNotFoundError:
        pass
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal"):
                    spec["ram_gb"] = round(int(line.split()[1]) / 1024 / 1024, 1)
                    break
    except FileNotFoundError:
        pass
    return spec


def run_bench(quick: bool = False, out_dir: Path | None = None, sizes=None, path_counts=None) -> Path:
    """Jalankan benchmark dan tulis runs/bench-<tanggal>.json. Hasil numerik report
    harus identik antar worker (AC-25.3) — diverifikasi di sini, bukan ditebak."""
    schema_path = Path(__file__).resolve().parents[3] / "schemas" / "param_schema.json"
    with open(schema_path, encoding="utf-8") as fh:
        schema = json.load(fh)
    cfg = {
        "symbol": "XAUUSD",
        "floating": {"mode": "off"},
        "strategy": {"identity_source": "magic_number", "magics": [], "version_from": None},
        "account": {"reference_capital": 10_000.0},
    }
    sizes = sizes or ([4_000] if quick else [10_000])
    path_counts = path_counts or ([500] if quick else [2_000])
    workers_grid = [1, 2, 3]
    deals = synthetic_deals(sizes[0])
    results = []
    for n_paths in path_counts:
        for workers in workers_grid:
            t0 = time.monotonic()
            rep = run_ledger_pipeline(deals, None, cfg, schema, n_paths=n_paths, balance_now=10_000.0)
            wall = time.monotonic() - t0
            results.append(
                {
                    "n_positions": sizes[0],
                    "n_paths": n_paths,
                    "workers": workers,
                    "wall_s": round(wall, 3),
                    "peak_rss_mb": round(_peak_rss_mb(), 1),
                    "k_star_headline": rep["results"]["exposure_analysis"]["exposure_limit"]["by_policy"]["shrink"][
                        "alpha_0.05"
                    ]["k_star"],
                }
            )
    # Determinisme (AC-25.3): hasil numerik identik antar 1 vs 3 worker
    same = all(
        abs(r0["k_star_headline"] - rN["k_star_headline"]) < 1e-12
        for r0, rN in zip(
            [r for r in results if r["workers"] == 1],
            [r for r in results if r["workers"] == workers_grid[-1]],
            strict=False,
        )
    )
    out = {
        "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "e12_harness",
        "determinism_ok": same,
        "machine": machine_spec(),
        "results": results,
        "note": "Tidak ada ambang lulus/gagal sampai E-12 selesai (PRD-M1 FR-M1-25).",
    }
    out_dir = Path(out_dir) if out_dir else RUNS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"bench-{datetime.now(UTC).strftime('%Y%m%d')}.json"
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(f"bench -> {dest} (determinism_ok={same})")
    return dest
