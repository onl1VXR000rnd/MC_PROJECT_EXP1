"""Tes entry point tunggal start.py (setup .venv, cari data, teruskan ke mclab webui)."""

import importlib.util
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_start():
    spec = importlib.util.spec_from_file_location("mclab_start", REPO_ROOT / "start.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


start = _load_start()


def test_help_exits_zero_with_examples():
    result = subprocess.run([sys.executable, str(REPO_ROOT / "start.py"), "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "Examples:" in result.stdout
    assert "--deals" in result.stdout


def test_parser_defaults_and_flags():
    args = start.build_parser().parse_args([])
    assert args.deals is None and args.bars is None and args.port is None
    assert args.runs == "runs" and args.no_open is False
    args = start.build_parser().parse_args(["--port", "8011", "--no-open"])
    assert args.port == 8011 and args.no_open is True


def test_find_data_file_explicit_missing_raises(tmp_path):
    try:
        start.find_data_file(tmp_path, str(tmp_path / "missing.csv"), (), ())
    except FileNotFoundError as exc:
        assert "missing.csv" in str(exc)
    else:
        raise AssertionError("FileNotFoundError expected")


def test_find_data_file_prefers_candidate_then_glob(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    deals = data / "deals.csv"
    deals.write_text("ticket\n")
    assert start.find_data_file(tmp_path, None, start.DEALS_CANDIDATES, start.DEALS_GLOBS) == str(deals.resolve())

    other = tmp_path / "data2"
    other.mkdir()
    globbed = other / "deals_2026.csv"
    globbed.write_text("ticket\n")
    root = tmp_path / "root"
    root.mkdir()
    (root / "data").mkdir()
    (root / "data" / "deals_2026.csv").write_text("ticket\n")
    assert start.find_data_file(root, None, start.DEALS_CANDIDATES, start.DEALS_GLOBS) == str(
        (root / "data" / "deals_2026.csv").resolve()
    )
    assert start.find_data_file(root, None, start.BARS_CANDIDATES, start.BARS_GLOBS) is None


def test_forward_args_resolves_paths(tmp_path):
    deals = tmp_path / "d.csv"
    deals.write_text("x\n")
    args = start.build_parser().parse_args(
        ["--deals", str(deals), "--runs", "runs_x", "--no-open", "--schema", str(tmp_path / "s.json")]
    )
    forwarded = start.forward_args(args)
    assert forwarded[forwarded.index("--deals") + 1] == str(deals.resolve())
    assert "--no-open" in forwarded
    assert forwarded[forwarded.index("--runs") + 1] == str((REPO_ROOT / "runs_x").resolve())


def test_launch_cli_forwards_to_webui(tmp_path, monkeypatch):
    deals = tmp_path / "deals.csv"
    bars = tmp_path / "bars.csv"
    deals.write_text("ticket\n")
    bars.write_text("time,h,l,c\n")
    captured = {}

    import mclab.cli

    def fake_main(argv):
        captured["argv"] = argv
        return 0

    monkeypatch.setattr(mclab.cli, "main", fake_main)
    args = start.build_parser().parse_args(["--deals", str(deals), "--bars", str(bars), "--port", "8011", "--no-open"])
    assert start.launch_cli(args) == 0
    argv = captured["argv"]
    assert argv[0] == "webui"
    assert argv[argv.index("--deals") + 1] == str(deals.resolve())
    assert argv[argv.index("--bars") + 1] == str(bars.resolve())
    assert argv[argv.index("--port") + 1] == "8011"
    assert "--no-open" in argv


def test_launch_cli_missing_explicit_file_returns_2(tmp_path, monkeypatch):
    monkeypatch.setattr(start, "ensure_environment", lambda: start.venv_python())
    monkeypatch.setattr(start, "in_project_venv", lambda: True)
    rc = start.main(["--deals", str(tmp_path / "nope.csv"), "--no-open"])
    assert rc == 2


def test_old_python_without_venv_reports_clear_error(tmp_path, monkeypatch):
    monkeypatch.setattr(start, "VENV_DIR", tmp_path / "venv")
    monkeypatch.setattr(start, "MIN_PYTHON", (99, 0))
    try:
        start.ensure_environment()
    except RuntimeError as exc:
        assert "Python 99.0+ dibutuhkan" in str(exc)
    else:
        raise AssertionError("RuntimeError expected")


def test_ensure_mt5_package_installs_into_venv_when_missing(monkeypatch):
    installed = []

    def fake_run(cmd, **kwargs):
        installed.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(start, "mt5_package_ok", lambda py: bool(installed))
    monkeypatch.setattr(start.subprocess, "run", fake_run)
    start.ensure_mt5_package(start.venv_python())
    assert installed and installed[0][-2:] == ["install", "MetaTrader5"]


def test_ensure_mt5_package_skips_when_present(monkeypatch):
    def fail_run(*args, **kwargs):
        raise AssertionError("subprocess must not run when the package is already present")

    monkeypatch.setattr(start.subprocess, "run", fail_run)
    start.ensure_mt5_package(start.venv_python())
