"""Tes statis UI WebUI (PRD-M2 FR-M2-08..12; dokumen UI/UX §9 kelompok A)."""

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WEBUI = REPO_ROOT / "src" / "mclab" / "webui"
INDEX = (WEBUI / "static" / "index.html").read_text(encoding="utf-8")
CSS = (WEBUI / "static" / "style.css").read_text(encoding="utf-8")
JS = (WEBUI / "static" / "app.js").read_text(encoding="utf-8")
SCHEMA = json.loads((REPO_ROOT / "schemas" / "param_schema.json").read_text(encoding="utf-8"))

EMOJI_RE = re.compile("[\U0001f300-\U0001faff\u2600-\u27bf]")


def test_five_files_only():
    files = sorted(
        p.relative_to(WEBUI).as_posix() for p in WEBUI.rglob("*") if p.is_file() and "__pycache__" not in p.parts
    )
    assert files == ["__init__.py", "server.py", "static/app.js", "static/index.html", "static/style.css"]


def test_required_ids_in_html():
    for required in (
        "form-sections",
        "form",
        "level-seg",
        "field-count",
        "btn-validate",
        "btn-run",
        "btn-journal",
        "status-badge",
        "panel-validation",
        "panel-telemetry",
        "panel-journal",
        "panel-report",
        "panel-forecast",
        "issues",
        "log",
        "journal",
        "report",
        "forecast",
        "offline-banner",
        "btn-retry",
        "tooltip",
        "sse-indicator",
    ):
        assert f'id="{required}"' in INDEX, required
    assert 'src="/static/app.js"' in INDEX
    assert 'href="/static/style.css"' in INDEX


def test_no_inline_style_or_handlers_or_inline_script():
    assert not re.search(r"\sstyle=", INDEX)
    assert not re.search(r"\son[a-z]+=", INDEX)
    assert not re.search(r"<script(?![^>]*\bsrc=)", INDEX)


def test_css_tokens_and_visual_bans():
    root_end = CSS.index("}", CSS.index(":root"))
    outside = CSS[root_end + 1 :]
    outside = re.sub(r"/\*.*?\*/", "", outside, flags=re.S)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", outside), "hex literal di luar :root"
    assert not re.search(r"\b(?:rgba?|hsla?)\(", outside), "rgb/hsl literal di luar :root"
    for banned in ("gradient", "box-shadow", "text-shadow", "backdrop-filter", "border-radius"):
        assert banned not in CSS, banned
    assert not re.search(r"(?<![a-z-])transform\s*:", CSS)
    assert not re.search(r"(?<![a-z-])filter\s*:", CSS)
    assert "transparent" not in CSS
    assert CSS.count("@media") == 1
    assert "prefers-reduced-motion: reduce" in CSS
    assert not EMOJI_RE.search(CSS) and not EMOJI_RE.search(INDEX) and not EMOJI_RE.search(JS)
    durations = [int(n) for n in re.findall(r"(\d+)ms\b", CSS)]
    assert durations and max(durations) <= 140
    animations = [a for a in re.findall(r"animation:\s*([^;]+);", CSS) if a.strip() != "none"]
    assert animations == ["mc-pulse 1.2s ease-in-out infinite"]
    assert not re.search(r"style\.css.*@import", CSS)


def _token(name):
    m = re.search(rf"{re.escape(name)}:\s*(#[0-9a-fA-F]{{6}});", CSS)
    assert m, name
    return m.group(1)


def _lum(hexcolor):
    r, g, b = (int(hexcolor[i : i + 2], 16) / 255 for i in (1, 3, 5))
    vals = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def _ratio(fg, bg):
    a, b = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def test_token_contrast():
    for fg in ("--text", "--text-2", "--text-3"):
        for bg in ("--bg", "--surface-2", "--surface-3"):
            assert _ratio(_token(fg), _token(bg)) >= 4.5, (fg, bg)
    for fg in ("--ok", "--warn", "--err", "--info", "--accent"):
        assert _ratio(_token(fg), _token("--surface-2")) >= 4.5, fg
    assert _ratio(_token("--accent-ink"), _token("--accent")) >= 4.5
    assert _ratio(_token("--err"), _token("--surface-3")) >= 4.5


def test_type_scale_minimum():
    sizes = [float(n) for n in re.findall(r"--fs-[a-z0-9-]+:\s*([0-9.]+)px", CSS)]
    assert len(sizes) >= 5 and min(sizes) >= 10.5


def test_js_six_banners_and_no_forbidden_calls():
    banners = re.findall(r"// =+ (\d)\. [A-Z :]+ =+", JS)
    assert banners == ["1", "2", "3", "4", "5", "6"]
    for banned in (
        "console.log",
        "innerHTML",
        "outerHTML",
        "insertAdjacentHTML",
        "document.write",
        "eval(",
        "new Function",
    ):
        assert banned not in JS, banned
    assert not re.search(r"^\s*(?:import|export)\s", JS, flags=re.M)
    assert "setInterval(" not in JS
    api_block = JS[: JS.index("// ============ 2. STATE")]
    assert len(re.findall(r"\bfetch\(", api_block)) == 1
    assert len(re.findall(r"\bnew EventSource\(", api_block)) == 1
    state_block = JS[JS.index("// ============ 2. STATE") : JS.index("// ============ 3. RENDER: FORM")]
    for banned in ("fetch(", "EventSource(", "XMLHttpRequest"):
        assert banned not in state_block, banned


def test_js_has_no_hardcoded_schema_keys():
    for param in SCHEMA["params"]:
        key = param["key"]
        assert f'"{key}"' not in JS and f"'{key}'" not in JS, key


def test_schema_view_matches_schema():
    from mclab.config.validator import validate_config
    from mclab.webui.server import build_schema_view

    view = build_schema_view(SCHEMA, validate_config)
    assert {p["key"] for p in view["params"]} == {p["key"] for p in SCHEMA["params"]}
    assert len(view["sections"]) == 11
    assert "/api/schema" in JS
