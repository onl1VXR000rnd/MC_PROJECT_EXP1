# Conventions

## Guards (added after a mistake repeated)
- Report a test, build or fix as passing only after running it in the same task; quote the command and its result, and write "Not verified:" otherwise.

## WebUI M2 (added 2026-12-18)
- WebUI lives in `src/mclab/webui/` with exactly five files (`__init__.py`, `server.py`, `static/index.html`, `static/style.css`, `static/app.js`); stdlib only, no chart/library, bind `127.0.0.1` port 8008..8018, start with `mclab webui --deals ... --bars ...`.
- UI tests: `tests/webui/test_server.py` (HTTP/SSE/job lifecycle) and `tests/webui/test_static_ui.py` (visual bans, tokens, one `@media` for reduced motion only). CSS must stay without layout media queries; responsive layout uses flex-wrap.
- Golden `tests/golden/test_webui.py` is ported under GX-03 (71-field schema, new DOM selectors; behaviour asserts unchanged) and needs Playwright + Chromium: `pip install -e ".[dev,webui]"` then `playwright install chromium` (extra `webui` pins `playwright==1.64.1`).
- Do not use the built-in browser tool for the WebUI: it only opens port 3000, while the WebUI must stay on 8008..8018; use Playwright directly for 360/768/1280 px checks.
- After changing `src/mclab/webui/static/*`, run `.venv/bin/python scripts/build_preview.py` so `docs/preview/*` stays identical (`tests/static/test_preview.py` compares them).

## Data source M3 (added 2026-12-18)
- `src/mclab/data/source.py::load_inputs` is the single entry for deals/bars in CLI, WebUI and launcher: `connector.source` defaults to `mt5_api`; if MT5 is unavailable (non-Windows or package missing) and a CSV path is given it falls back to `file_import` with an explicit notice, else it raises with a `--deals` hint.
- `src/mclab/data/connectors/mt5_api.py` is read-only (D-36): every terminal call goes through `_call(api, name, ...)` with the `READ_ONLY_CALLS` whitelist; `MetaTrader5` is imported lazily. Unit tests inject a fake module via `MT5Connector(..., mt5_module=fake)` so they run on Linux.
- `src/mclab/data/mt5_status.py` holds the stdlib-only availability check so `webui/server.py` stays stdlib-only at import.
- `data/deals.csv` and `data/bars.csv` are deterministic synthetic sample data (XAUUSD, magic 1001) for first runs without MT5.
