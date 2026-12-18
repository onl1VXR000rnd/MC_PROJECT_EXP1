"""Tes report writer (FR-M1-18/19, AC-18.1-18.4, AC-19.x)."""

import json
import math
from pathlib import Path

import pytest

from mclab.report.writer import (
    blueprint_hashes,
    new_report_id,
    report_text_summary,
    to_jsonable,
    validate_report_structure,
    write_report,
)

GOLDEN = Path(__file__).resolve().parents[2] / "tests" / "golden"


@pytest.fixture(scope="module")
def sample_report():
    with open(GOLDEN / "report_sample_v04.json", encoding="utf-8") as fh:
        return json.load(fh)


def test_write_report_is_multiline_and_roundtrips(sample_report, tmp_path):
    dest = tmp_path / "report.json"
    write_report(sample_report, dest)
    text = dest.read_text(encoding="utf-8")
    assert "\n  " in text, "report harus multi-baris (indent=2)"
    assert json.loads(text) == to_jsonable(sample_report)


def test_write_report_rejects_nan(tmp_path):
    with pytest.raises(ValueError):
        write_report({"a": math.nan}, tmp_path / "bad.json")


def test_to_jsonable_converts_numpy():
    import numpy as np

    out = to_jsonable(
        {"i": np.int64(3), "f": np.float64(0.5), "b": np.bool_(True), "a": np.array([1.0, 2.0]), "t": (1, 2)}
    )
    assert out == {"i": 3, "f": 0.5, "b": True, "a": [1.0, 2.0], "t": [1, 2]}
    assert all(type(v) in (int, float, bool, list) for k, v in out.items() if k != "a")


def test_validate_report_structure_ok(sample_report):
    res = validate_report_structure(sample_report)
    assert res["ok"], res["errors"]


def test_validate_report_structure_missing_key_names_key(sample_report):
    broken = {k: v for k, v in sample_report.items() if k != "usage_scope"}
    res = validate_report_structure(broken)
    assert not res["ok"]
    assert any(e["key"] == "usage_scope" and e["code"] == "missing_required_key" for e in res["errors"])


def test_validate_report_structure_direction_forecast_requires_skill(sample_report):
    rep = json.loads(json.dumps(sample_report))
    rep["usage_scope"]["intended_use"] = ["direction_forecast"]
    rep["forecast"] = {"directional_skill": {"status": "HISTORICALLY_SUPPORTED"}}
    res = validate_report_structure(rep)
    assert not res["ok"]
    assert any(e["code"] == "direction_forecast_without_skill" for e in res["errors"])


def test_blueprint_hashes_contains_final_and_addendum():
    h = blueprint_hashes()
    assert any("FINAL" in k for k in h) and any("Addendum" in k for k in h)
    assert all(len(v) == 64 for v in h.values())


def test_new_report_id_unique_and_prefixed():
    a, b = new_report_id(), new_report_id()
    assert a != b and a.startswith("mc-")


def test_report_text_summary_mentions_key_fields(sample_report):
    text = report_text_summary(sample_report)
    assert sample_report["scope"]["symbol"] in text
    assert sample_report["results"]["exposure_analysis"]["exposure_limit"]["headline_policy"] in text
