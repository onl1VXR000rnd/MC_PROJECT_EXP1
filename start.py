"""Single entry point for Monte Carlo Lab: prepare environment, start WebUI, open browser.

Run with plain Python (no prior setup needed):

    python start.py
    python start.py --deals data/deals.csv --bars data/bars.csv
    python start.py --no-open --port 8008

The first run creates .venv and installs runtime dependencies; later runs reuse it.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
VENV_DIR = REPO_ROOT / ".venv"
MIN_PYTHON = (3, 13)
DEALS_CANDIDATES = ("data/deals.csv", "deals.csv")
BARS_CANDIDATES = ("data/bars.csv", "bars.csv")
DEALS_GLOBS = ("data/deals*.csv",)
BARS_GLOBS = ("data/bars*.csv",)
RUNTIME_IMPORTS = "import mclab, numpy, scipy, pandas, arch"
MT5_PACKAGE = "MetaTrader5"


def venv_python(venv_dir=None):
    venv_dir = VENV_DIR if venv_dir is None else Path(venv_dir)
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="start.py",
        description=(
            "One-step launcher for Monte Carlo Lab: prepares the environment (first run only), "
            "starts the local WebUI control panel and opens it in the default browser."
        ),
        epilog=(
            "Examples:\n"
            "  python start.py\n"
            "  python start.py --deals data/deals.csv --bars data/bars.csv\n"
            "  python start.py --no-open --port 8009"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--deals", default=None, help="deals.csv path (default: data/deals.csv, then deals.csv)")
    parser.add_argument("--bars", default=None, help="bars.csv path (default: data/bars.csv, then bars.csv)")
    parser.add_argument("--port", type=int, default=None, help="port on 127.0.0.1 (default: first free in 8008..8018)")
    parser.add_argument("--runs", default="runs", help="directory for reports and journal (default: runs)")
    parser.add_argument("--schema", default=None, help="param_schema.json path (default: schemas/param_schema.json)")
    parser.add_argument("--no-open", action="store_true", help="do not open the default browser automatically")
    return parser


def find_data_file(root, explicit, candidates, globs):
    """Resolve a data file: explicit path, known candidate paths, then a single glob match."""
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise FileNotFoundError(f"file tidak ditemukan: {explicit}")
        return str(path.resolve())
    for rel in candidates:
        path = Path(root) / rel
        if path.is_file():
            return str(path.resolve())
    for pattern in globs:
        matches = sorted(Path(root).glob(pattern))
        if matches:
            return str(matches[0].resolve())
    return None


def deps_ok(python):
    result = subprocess.run(
        [str(python), "-c", RUNTIME_IMPORTS],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def mt5_package_ok(python):
    """True bila .venv sudah melihat paket MetaTrader5 (selalu True di luar Windows)."""
    if os.name != "nt":
        return True
    probe = "import importlib.util; raise SystemExit(0 if importlib.util.find_spec('MetaTrader5') else 1)"
    result = subprocess.run([str(python), "-c", probe], cwd=REPO_ROOT, capture_output=True)
    return result.returncode == 0


def ensure_mt5_package(python):
    """Pasang MetaTrader5 ke .venv bila belum ada; lab tetap jalan tanpa itu (fallback CSV)."""
    if mt5_package_ok(python):
        return
    print("Memasang paket MetaTrader5 ke .venv (butuh internet, hanya sekali)...", flush=True)
    result = subprocess.run([str(python), "-m", "pip", "install", MT5_PACKAGE], cwd=REPO_ROOT)
    if result.returncode != 0 or not mt5_package_ok(python):
        print(
            "Peringatan: paket MetaTrader5 gagal dipasang - lab lanjut dengan berkas CSV. "
            f"Coba manual: {python} -m pip install {MT5_PACKAGE}",
            flush=True,
        )


def ensure_environment():
    """Return a Python from .venv with runtime dependencies installed, creating it if needed."""
    vpy = venv_python()
    if vpy.is_file() and deps_ok(vpy):
        ensure_mt5_package(vpy)
        return vpy
    if sys.version_info < MIN_PYTHON:
        raise RuntimeError(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ dibutuhkan, versi sekarang {sys.version.split()[0]}. "
            f"Pasang Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} dari https://www.python.org/downloads/ lalu jalankan lagi."
        )
    if not vpy.is_file():
        print("Menyiapkan lingkungan Python (.venv) - hanya sekali...", flush=True)
        venv.EnvBuilder(with_pip=True).create(VENV_DIR)
    print("Memasang dependensi program (butuh internet, hanya sekali)...", flush=True)
    result = subprocess.run([str(vpy), "-m", "pip", "install", "-e", "."], cwd=REPO_ROOT)
    if result.returncode != 0 or not deps_ok(vpy):
        raise RuntimeError(
            "Gagal memasang dependensi. Pastikan internet aktif lalu jalankan lagi. "
            f"Jika tetap gagal, hapus folder .venv lalu jalankan ulang (perintah manual: {vpy} -m pip install -e .)."
        )
    ensure_mt5_package(vpy)
    return vpy


def in_project_venv():
    try:
        return Path(sys.prefix).resolve() == VENV_DIR.resolve()
    except OSError:
        return False


def forward_args(args):
    forwarded = []
    if args.deals:
        forwarded += ["--deals", str(Path(args.deals).resolve())]
    if args.bars:
        forwarded += ["--bars", str(Path(args.bars).resolve())]
    if args.port is not None:
        forwarded += ["--port", str(args.port)]
    if args.runs:
        forwarded += ["--runs", str(Path(args.runs).resolve())]
    if args.schema:
        forwarded += ["--schema", str(Path(args.schema).resolve())]
    if args.no_open:
        forwarded += ["--no-open"]
    return forwarded


def launch_cli(args):
    from mclab.data.mt5_status import check_mt5_status

    deals = find_data_file(REPO_ROOT, args.deals, DEALS_CANDIDATES, DEALS_GLOBS)
    bars = find_data_file(REPO_ROOT, args.bars, BARS_CANDIDATES, BARS_GLOBS)
    mt5 = check_mt5_status()
    if mt5["available"]:
        print("Sumber data: MT5 API otomatis (terminal MetaTrader 5 di komputer ini)")
    else:
        print(f"Sumber data MT5: tidak tersedia ({mt5['detail']})")
    if not deals:
        if mt5["available"]:
            print("Info: tanpa berkas CSV pun job bisa jalan — data dibaca dari terminal MT5. Dashboard terbuka.")
        else:
            print(
                "Info: deals.csv belum ada (letakkan di data/deals.csv atau isi path-nya di panel SUMBER DATA WebUI). "
                "Dashboard tetap terbuka."
            )
    else:
        print(f"Data deals: {deals}")
    if bars:
        print(f"Data bars: {bars}")
    cli_args = ["webui", "--runs", str(args.runs)]
    if deals:
        cli_args += ["--deals", deals]
    if bars:
        cli_args += ["--bars", bars]
    if args.port is not None:
        cli_args += ["--port", str(args.port)]
    if args.schema:
        cli_args += ["--schema", args.schema]
    if args.no_open:
        cli_args += ["--no-open"]
    if args.no_open:
        print("Menjalankan WebUI Control Panel (browser tidak dibuka otomatis)...", flush=True)
    else:
        print("Membuka WebUI Control Panel di browser default (tekan Ctrl+C untuk berhenti)...", flush=True)
    from mclab.cli import main as cli_main

    return cli_main(cli_args)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        vpy = ensure_environment()
        if not in_project_venv():
            cmd = [str(vpy), str(Path(__file__).resolve()), *forward_args(args)]
            return subprocess.call(cmd, cwd=REPO_ROOT)
        return launch_cli(args)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
