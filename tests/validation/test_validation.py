"""Tes suite validasi V1-V6 dan katalog eksperimen (W4, W5)."""

import json
from pathlib import Path

import numpy as np

from mclab.cli import main
from mclab.experiments.catalog import CATALOG, IDS, run_catalog, run_experiment, run_phase
from mclab.validation import (
    christoffersen_independence,
    kupiec_pof,
    run_suite,
    v1_ledger,
    v2_model,
    v4_coverage,
    v5_regime,
    v6_determinism,
)

ROOT = Path(__file__).resolve().parents[2]


def test_kupiec_and_christoffersen():
    assert kupiec_pof(50, 1000, 0.05) > 0.9
    assert kupiec_pof(200, 1000, 0.05) < 0.01
    rng = np.random.default_rng(1)
    flags = (rng.uniform(size=500) < 0.05).astype(int)
    assert christoffersen_independence(flags) > 0.05
    clustered = np.zeros(500, int)
    clustered[100:160] = 1
    assert christoffersen_independence(clustered) < 0.05


def test_v_checks_and_suite():
    rng = np.random.default_rng(4)
    x = rng.standard_normal(1500) * 1.0
    rep = {
        "validation": {"ledger_integrity": {"status": "PASS"}},
        "ledger": {"data_sufficiency": {"n_positions": 135}},
        "results": {"exposure_analysis": {"p_dd_gt_x": {"0.5": 0.2, "1": 0.05, "2": 0.0}}},
    }
    assert v1_ledger(rep)["status"] == "PASS"
    low = {**rep, "ledger": {"data_sufficiency": {"n_positions": 5}}}
    assert v1_ledger(low)["status"] == "INSUFFICIENT_DATA"
    assert v2_model(x, "iid", 0)["status"] == "PASS"
    assert v4_coverage(x, 0.05)["status"] == "PASS"
    assert v5_regime(x)["status"] in ("PASS", "WARN")
    assert v6_determinism(lambda s: float(np.std(np.random.default_rng(s).standard_normal(50))))["status"] == "PASS"
    suite = run_suite(rep, x, replay=lambda s: [int(v) for v in np.random.default_rng(s).integers(0, 9, 5)], seed=3)
    assert suite["suite"] == "V1-V6"
    assert {c["id"] for c in suite["checks"]} == {"V1", "V2", "V3", "V4", "V5", "V6"}
    assert suite["status"] in ("PASS", "FAIL", "WARN", "INSUFFICIENT_DATA")


def test_suite_cli_writes_report_and_evidence(tmp_path):
    out = tmp_path / "suite.json"
    rc = main(
        [
            "suite",
            "--bars",
            str(ROOT / "data/bars.csv"),
            "--deals",
            str(ROOT / "data/deals.csv"),
            "--symbol",
            "XAUUSD",
            "--out",
            str(out),
        ]
    )
    assert rc in (0, 1)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["suite"] == "V1-V6"
    assert Path(str(out) + ".evidence.json").is_file()


def test_catalog_and_phases(tmp_path):
    assert len(CATALOG) == 21 and len(set(IDS)) == 21
    cat = run_catalog({"seed": 1})
    by_id = {e["id"]: e for e in cat["experiments"]}
    for eid in ("E-01", "E-02", "E-03", "E-04", "E-05"):
        assert by_id[eid]["status"] in ("PASS", "FAIL")
    for eid in ("E-06", "E-11", "E-16", "E-19"):
        assert by_id[eid]["status"] == "NOT_DEMONSTRATED"
    assert run_phase(1, {"seed": 1})["status"] in ("PASS", "PARTIAL", "FAIL")
    assert run_phase(4, {"seed": 1})["status"] == "NOT_DEMONSTRATED"
    assert (
        run_experiment({"id": "E-01", "phase": 1, "title": "x", "requires": "synthetic", "check": "e01"}, {"seed": 1})[
            "status"
        ]
        == "PASS"
    )
    out = tmp_path / "phase1.json"
    assert main(["run-phase", "1", "--seed", "1", "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["phase"] == 1
    assert main(["experiment", "--list"]) == 0
    assert main(["experiment", "--id", "E-01", "--seed", "1", "--out", str(tmp_path / "e1.json")]) == 0
