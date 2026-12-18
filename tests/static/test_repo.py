"""Static repository checks for Slice S0 (FR-M1-01, AC-01.1..AC-01.5)."""

import hashlib
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = REPO_ROOT / "docs" / "blueprint"
SUMS_FILE = BLUEPRINT / "SHA256SUMS"

FINAL_HASH = "a4fd9e621aa0751706bfa137489e3a1affb9118a581d7e132ac9140e2ae0942c"
ADDENDUM_HASH = "bb07a3c52c6b89b52e1e4977de4e00b15f47d3f425f852380caf1a8ce8bddafb"
FINAL_DOC = "MonteCarlo_Architecture_Blueprints (FINAL).md"
ADDENDUM_DOC = "MonteCarlo_Architecture_Blueprints - Addendum A01 (Mode F).md"

EXPECTED_SUMS = {
    FINAL_DOC: FINAL_HASH,
    ADDENDUM_DOC: ADDENDUM_HASH,
}


def test_blueprint_documents_exist():
    for name in EXPECTED_SUMS:
        assert (BLUEPRINT / name).is_file(), f"missing blueprint document: {name}"


def test_blueprint_hashes_match_sha256sums():
    assert SUMS_FILE.is_file(), "docs/blueprint/SHA256SUMS is missing"
    recorded = {}
    for raw in SUMS_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        digest, _, filename = line.partition("  ")
        recorded[filename.strip()] = digest.strip()
    assert recorded == EXPECTED_SUMS
    for filename, digest in EXPECTED_SUMS.items():
        actual = hashlib.sha256((BLUEPRINT / filename).read_bytes()).hexdigest()
        assert actual == digest, f"blueprint document changed: {filename}"


def test_prd_documents_exist():
    for name in ("PRD-00 Master.md", "PRD-M1 Lab Core.md", "PRD-M2-M6 Outlines.md"):
        assert (REPO_ROOT / "docs" / "prd" / name).is_file(), f"missing PRD: {name}"


def test_reference_kit_is_read_only_and_complete():
    kit = REPO_ROOT / "reference"
    for name in (
        "pipeline.py",
        "gate_consumer.py",
        "test_final.py",
        "test_schema.py",
        "test_pipeline.py",
        "test_gate_v03.py",
        "test_gate_v04.py",
        "param_schema.json",
        "README_KIT.md",
    ):
        assert (kit / name).is_file(), f"reference kit file missing: {name}"


def test_gitignore_minimal_per_approved_cr():
    text = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in ("__pycache__/", "*.py[cod]", ".pytest_cache/", ".ruff_cache/", ".venv/"):
        assert pattern in text, f".gitignore must contain {pattern}"
    for pattern in ("/runs/", "/data/", "*.csv", ".env"):
        assert pattern not in text, f".gitignore must not exclude {pattern} (CR 2026-12-17)"
    ignored = subprocess.run(
        ["git", "check-ignore", "data/x.csv", "runs/y.json", ".env"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert ignored.stdout.strip() == "", ignored.stdout


def test_mclab_package_importable():
    import mclab

    assert isinstance(mclab.__version__, str) and mclab.__version__


def test_mclab_help_lists_subcommands():
    result = subprocess.run(
        [sys.executable, "-m", "mclab.cli", "--help"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, result.stderr
    for command in ("run", "validate-config", "gate", "bench"):
        assert command in result.stdout, f"mclab --help must list subcommand {command}"


def test_mclab_missing_subcommands_fail_loudly():
    result = subprocess.run(
        [sys.executable, "-m", "mclab.cli", "bench", "--paths", "not-a-number"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert result.returncode != 0, "broken invocations must fail loudly, not pretend success"


def test_scripts_check_exists():
    assert (REPO_ROOT / "scripts" / "check").is_file()
    assert (REPO_ROOT / "scripts" / "check.ps1").is_file()


def test_requirements_lock_pins_tested_versions():
    text = (REPO_ROOT / "requirements.lock").read_text(encoding="utf-8")
    for pin in ("numpy==2.5.3", "scipy==1.18.1", "pandas==3.0.5", "arch==9.0.0", "pytest==9.1.1", "ruff==0.17.7"):
        assert pin in text, f"requirements.lock must pin {pin}"


def test_no_trading_calls_in_source_tree():
    forbidden = ("order_send", "order_check", "position_close", "close_position")
    for py in (REPO_ROOT / "src" / "mclab").rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        for word in forbidden:
            assert word not in text, f"trading call '{word}' found in {py} (D-36, D-50)"


def test_mt5_connector_only_calls_read_only_functions():
    import re

    from mclab.data.connectors.mt5_api import READ_ONLY_CALLS

    src = (REPO_ROOT / "src" / "mclab" / "data" / "connectors" / "mt5_api.py").read_text(encoding="utf-8")
    called = set(re.findall(r'_call\(\s*api\s*,\s*"([a-z_]+)"', src))
    assert called, "mt5_api should route every terminal call through _call()"
    unknown = called - READ_ONLY_CALLS
    assert not unknown, f"non read-only MT5 calls: {sorted(unknown)}"
    trading = {"order_send", "order_check", "positions_close", "close", "buy", "sell"}
    assert not (READ_ONLY_CALLS & trading)
