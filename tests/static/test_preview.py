"""Tes preview statis GitHub Pages dan entry point tunggal (README, VS Code task)."""

import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
STATIC = REPO_ROOT / "src" / "mclab" / "webui" / "static"
PREVIEW = REPO_ROOT / "docs" / "preview"
PREVIEW_URL = "https://onl1vxr000rnd.github.io/MC_PROJECT_EXP1/"


def test_preview_assets_match_real_ui():
    assert (PREVIEW / "app.js").read_text(encoding="utf-8") == (STATIC / "app.js").read_text(encoding="utf-8")
    assert (PREVIEW / "style.css").read_text(encoding="utf-8") == (STATIC / "style.css").read_text(encoding="utf-8")
    html = (PREVIEW / "index.html").read_text(encoding="utf-8")
    assert "./preview.js" in html and "./preview.css" in html and "./app.js" in html
    assert "/static/" not in html
    assert "PREVIEW STATIS" in html


def test_preview_data_comes_from_real_schema_and_golden():
    from mclab.config.validator import validate_config
    from mclab.webui.server import build_schema_view

    schema = json.loads((REPO_ROOT / "schemas" / "param_schema.json").read_text(encoding="utf-8"))
    view = build_schema_view(schema, validate_config)
    preview_schema = json.loads((PREVIEW / "preview-schema.json").read_text(encoding="utf-8"))
    assert preview_schema == view
    assert len(preview_schema["params"]) == 71

    sample = json.loads((REPO_ROOT / "tests" / "golden" / "report_sample_v04.json").read_text(encoding="utf-8"))
    payload = json.loads((PREVIEW / "preview-report.json").read_text(encoding="utf-8"))
    assert payload["report"] == sample
    assert payload["job_id"] == "preview"
    assert "XAUUSD" in payload["summary"]

    status = json.loads((PREVIEW / "preview-status.json").read_text(encoding="utf-8"))
    assert status["has_report"] is True and status["job_id"] == "preview"
    lines = (PREVIEW / "preview-journal.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["job_id"] == "preview"
    assert (PREVIEW / "preview.js").read_text(encoding="utf-8").count("/api/") >= 6


def test_pages_entry_and_readme_links():
    assert (REPO_ROOT / "docs" / ".nojekyll").is_file()
    entry = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "./preview/" in entry
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert PREVIEW_URL in readme
    assert "start.bat" in readme and "start.sh" in readme
    assert "Start Monte Carlo Lab (WebUI)" in readme


def test_single_entry_point_files():
    tasks = json.loads((REPO_ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))
    task = tasks["tasks"][0]
    assert task["label"] == "Start Monte Carlo Lab (WebUI)"
    assert task["group"]["isDefault"] is True
    assert "start.py" in task["args"]
    assert "start.py" in task["windows"]["args"]
    launch = json.loads((REPO_ROOT / ".vscode" / "launch.json").read_text(encoding="utf-8"))
    assert launch["configurations"][0]["program"].endswith("start.py")
    assert "start.py" in (REPO_ROOT / "start.bat").read_text(encoding="utf-8")
    assert "start.py" in (REPO_ROOT / "start.sh").read_text(encoding="utf-8")
    if os.name != "nt":
        assert os.access(REPO_ROOT / "start.sh", os.X_OK)
