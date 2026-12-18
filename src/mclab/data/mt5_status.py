"""Status ketersediaan konektor `mt5_api` tanpa dependensi berat (stdlib saja).

Dipisah dari `mt5_api.py` agar WebUI server tetap stdlib-only saat memeriksa
status terminal. Pemeriksaan ini hanya melihat OS dan paket; koneksi nyata ke
terminal diuji saat konektor dipakai.
"""

from __future__ import annotations

import importlib.util
import sys
from typing import Any


def check_mt5_status() -> dict[str, Any]:
    """Hasil: {available, platform, package_installed, detail}."""
    platform = sys.platform
    package_installed = importlib.util.find_spec("MetaTrader5") is not None
    if platform != "win32":
        return {
            "available": False,
            "platform": platform,
            "package_installed": package_installed,
            "detail": "konektor mt5_api hanya berjalan di Windows; pakai berkas CSV di panel SUMBER DATA",
        }
    if not package_installed:
        return {
            "available": False,
            "platform": platform,
            "package_installed": False,
            "detail": "paket MetaTrader5 belum terpasang di .venv ini "
            "(jalankan: .venv\\Scripts\\python.exe -m pip install MetaTrader5)",
        }
    return {
        "available": True,
        "platform": platform,
        "package_installed": True,
        "detail": "paket MetaTrader5 terpasang; terminal dihubungkan saat job berjalan",
    }
