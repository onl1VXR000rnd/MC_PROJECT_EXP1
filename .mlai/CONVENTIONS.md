# Conventions

## Guards (added after a mistake repeated)
- Report a test, build or fix as passing only after running it in the same task; quote the command and its result, and write "Not verified:" otherwise.

## WebUI M2 (added 2026-12-18)
- WebUI lives in `src/mclab/webui/` with exactly five files (`__init__.py`, `server.py`, `static/index.html`, `static/style.css`, `static/app.js`); stdlib only, no chart/library, bind `127.0.0.1` port 8008..8018, start with `mclab webui --deals ... --bars ...`.
- UI tests: `tests/webui/test_server.py` (HTTP/SSE/job lifecycle) and `tests/webui/test_static_ui.py` (visual bans, tokens, one `@media` for reduced motion only). CSS must stay without layout media queries; responsive layout uses flex-wrap.
- Golden `tests/golden/test_webui.py` is ported under GX-03 (71-field schema, new DOM selectors; behaviour asserts unchanged) and needs Playwright + Chromium: `pip install -e ".[dev,webui]"` then `playwright install chromium` (extra `webui` pins `playwright==1.64.1`).
- Do not use the built-in browser tool for the WebUI: it only opens port 3000, while the WebUI must stay on 8008..8018; use Playwright directly for 360/768/1280 px checks.
