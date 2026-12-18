"""Golden-porting checks for Slice S0 (FR-M1-02, AC-02.2, AC-02.3)."""

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GOLDEN = REPO_ROOT / "tests" / "golden"


def test_diff_asserts_reports_no_violations():
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "diff_asserts.py")],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, f"diff_asserts violations:\n{result.stdout}{result.stderr}"
    assert "OK" in result.stdout


def test_porting_md_lists_every_golden_file():
    text = (GOLDEN / "PORTING.md").read_text(encoding="utf-8")
    for name in (
        "test_final.py",
        "test_schema.py",
        "test_pipeline.py",
        "test_gate_v03.py",
        "test_gate_v04.py",
        "test_webui.py",
        "test_addendum.py",
        "test_addendum_params.py",
        "test_addendum_power.py",
    ):
        assert name in text, f"PORTING.md must document {name}"


def test_porting_md_documents_approved_exceptions():
    text = (GOLDEN / "PORTING.md").read_text(encoding="utf-8")
    assert "GX-01" in text and "GX-02" in text and "GX-03" in text


def test_conftest_collect_ignore_matches_opened_slices():
    """Each M1 slice removes its own golden entry (PRD-M1 FR-M1-02); later milestones stay ignored."""
    import ast

    tree = ast.parse((GOLDEN / "conftest.py").read_text(encoding="utf-8"))
    ignore: list[str] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "collect_ignore" for t in node.targets)
            and isinstance(node.value, (ast.List, ast.Tuple))
        ):
            ignore = [e.value for e in node.value.elts if isinstance(e, ast.Constant)]
    for name in (
        "test_addendum.py",
        "test_addendum_params.py",
        "test_addendum_power.py",
    ):
        assert name in ignore, f"later-milestone golden must stay ignored: {name}"
    assert "test_schema.py" not in ignore, "S6 opened test_schema.py"
    assert "test_webui.py" not in ignore, "M2 opened test_webui.py"
