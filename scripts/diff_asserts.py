#!/usr/bin/env python3
"""Compare golden files in tests/golden/ against the Reference Kit in reference/.

Guarantees FR-M1-02 / AC-02.2: every `assert` line, seed literal and tolerance
literal must be identical to the kit, except the two approved exceptions
GX-01 and GX-02 (PRD-00 §7.3), which apply to test_pipeline.py only.

Exit code 0 = only allowed differences (or none); non-zero = violation list
printed to stdout. Import lines and function wrappers are ignored by design.
"""

from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCE_DIR = REPO_ROOT / "reference"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden"

SEED_RE = re.compile(r"default_rng\(\s*\d+\s*\)|seed\s*=|random_state\s*=")
TOLERANCE_RE = re.compile(r"rtol|atol|tolerance|np\.isclose|assert_allclose")

# Approved replacements (old kit line -> new golden line), normalized whitespace.
APPROVED: dict[str, dict[str, str]] = {
    "test_pipeline.py": {
        # GX-01: report version 0.3.0 -> 0.4.0
        'assert out["schema_version"] == "mc-report/0.3.0"':
            'assert out["schema_version"] == "mc-report/0.4.0"',
        # GX-02: run the packaged CLI instead of the kit script
        'subprocess.run([sys.executable, "pipeline.py", "config.json", "--out", "out_report.json"], check=True)': (
            'subprocess.run([sys.executable, "-m", "mclab", "run", "config.json", "--out", "out_report.json"],'
            " check=True)"
        ),
    },
}


def significant_lines(path: Path) -> list[str]:
    """Assert/seed/tolerance lines of a file, stripped; comments dropped."""
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "assert" in line or SEED_RE.search(line) or TOLERANCE_RE.search(line):
            out.append(" ".join(line.split()))
    return out


# Golden files split from one kit file (PRD-M1 §7, S2 note). They may only
# omit kit lines, never add or change an assert/seed/tolerance line.
SPLIT_PARENTS: dict[str, str] = {
    "test_final_ledger.py": "test_final.py",
    "test_final_balance.py": "test_final.py",
    "test_final_servertime.py": "test_final.py",
    "test_final_sizing.py": "test_final.py",
    "test_final_lot.py": "test_final.py",
    "test_final_edge.py": "test_final.py",
    "test_final_floating.py": "test_final.py",
}


def check_split(ref_file: Path, golden_file: Path) -> list[str]:
    ref_lines = significant_lines(ref_file)
    golden_lines = significant_lines(golden_file)
    problems: list[str] = []
    pos = 0
    for line in golden_lines:
        try:
            pos = ref_lines.index(line, pos) + 1
        except ValueError:
            problems.append(
                f"{golden_file.name}: line in tests/golden split not present in {ref_file.name}: {line}"
            )
    return problems


def check_pair(ref_file: Path, golden_file: Path) -> list[str]:
    problems: list[str] = []
    ref_lines = significant_lines(ref_file)
    golden_lines = significant_lines(golden_file)
    allowed = APPROVED.get(ref_file.name, {})
    sm = difflib.SequenceMatcher(a=ref_lines, b=golden_lines, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            pairs = list(zip(ref_lines[i1:i2], golden_lines[j1:j2], strict=False))
            if all(allowed.get(a) == b for a, b in pairs):
                continue
        for line in ref_lines[i1:i2]:
            problems.append(f"{ref_file.name}: assert/seed/tolerance line removed or changed: {line}")
        for line in golden_lines[j1:j2]:
            problems.append(f"{ref_file.name}: line in tests/golden not present in kit and not approved: {line}")
    return problems


def main() -> int:
    problems: list[str] = []
    golden_tests = sorted(GOLDEN_DIR.glob("test_*.py"))
    if not golden_tests:
        print("error: no test_*.py found under tests/golden/")
        return 2
    for golden_file in golden_tests:
        ref_file = REFERENCE_DIR / golden_file.name
        if not ref_file.exists() and golden_file.name in SPLIT_PARENTS:
            ref_file = REFERENCE_DIR / SPLIT_PARENTS[golden_file.name]
            if ref_file.exists():
                problems.extend(check_split(ref_file, golden_file))
                continue
        if not ref_file.exists():
            problems.append(f"{golden_file.name}: no matching file in reference/")
            continue
        problems.extend(check_pair(ref_file, golden_file))
    for ref_file in sorted(REFERENCE_DIR.glob("test_*.py")):
        if not (GOLDEN_DIR / ref_file.name).exists():
            problems.append(f"{ref_file.name}: present in reference/ but missing from tests/golden/")
    if problems:
        print("diff_asserts: VIOLATIONS (only GX-01 and GX-02 are approved):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("diff_asserts: OK (assert/seed/tolerance lines match the kit, except approved GX-01/GX-02)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
