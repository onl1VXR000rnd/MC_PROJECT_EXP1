"""Tes auto-open browser default pada WebUI (tanpa Chromium/Playwright)."""

import mclab.cli
import mclab.webui.server as server


def test_should_open_browser_rules():
    assert server.should_open_browser(True, {}) is True
    assert server.should_open_browser(False, {}) is False
    assert server.should_open_browser(True, {"CI": "1"}) is False
    assert server.should_open_browser(True, {"MCLAB_NO_BROWSER": "1"}) is False


def test_open_default_browser_calls_webbrowser(monkeypatch):
    calls = []
    monkeypatch.setattr(server.webbrowser, "open", lambda url: calls.append(url) or True)
    assert server.open_default_browser("http://127.0.0.1:8008/") is True
    assert calls == ["http://127.0.0.1:8008/"]


def test_open_default_browser_failure_is_reported(monkeypatch, capsys):
    monkeypatch.setattr(server.webbrowser, "open", lambda url: False)
    assert server.open_default_browser("http://127.0.0.1:8008/") is False
    err = capsys.readouterr().err
    assert "buka manual: http://127.0.0.1:8008/" in err


def test_open_default_browser_exception_is_reported(monkeypatch, capsys):
    def boom(url):
        raise OSError("no browser")

    monkeypatch.setattr(server.webbrowser, "open", boom)
    assert server.open_default_browser("http://127.0.0.1:8008/") is False
    err = capsys.readouterr().err
    assert "OSError" in err and "http://127.0.0.1:8008/" in err


def test_webui_cli_has_no_open_flag():
    args = mclab.cli.build_parser().parse_args(["webui", "--no-open", "--port", "8012"])
    assert args.no_open is True
    assert args.port == 8012
    args = mclab.cli.build_parser().parse_args(["webui"])
    assert args.no_open is False
