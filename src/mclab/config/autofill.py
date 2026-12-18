"""Pengisi config otomatis dari deal/akun (W0-S4, VETO V-03).

Setiap nilai yang diisi punya label asal (`origins[key] = {"value", "origin"}`):
data deal, akun, argumen, atau default skema. Config yang dihasilkan selalu
divalidasi terhadap skema; ketidakcocokan -> ValueError.
"""

from __future__ import annotations

import pandas as pd

from mclab.config.validator import validate_config
from mclab.core.sizing import SIZING_THR, sizing_diagnostics
from mclab.data.balance import suggest_reference_capital
from mclab.data.ledger import assemble_positions


def _set(cfg: dict, key: str, value):
    cur = cfg
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _blank_from_schema(schema: dict) -> tuple[dict, dict]:
    cfg: dict = {}
    origins: dict[str, dict] = {}
    for p in schema["params"]:
        d = p.get("default")
        _set(cfg, p["key"], d)
        origins[p["key"]] = {"value": d, "origin": "schema_default"}
    return cfg, origins


def autofill_config(
    schema: dict,
    deals: pd.DataFrame,
    bars: pd.DataFrame | None = None,
    *,
    symbol: str | None = None,
    balance_now: float | None = None,
    account: dict | None = None,
    server_offset_hours: float | None = None,
    source: str | None = None,
) -> tuple[dict, dict]:
    """Isi config dari data. Mengembalikan (config, origins)."""
    cfg, origins = _blank_from_schema(schema)

    def put(key, value, origin):
        _set(cfg, key, value)
        origins[key] = {"value": value, "origin": origin}

    pos, _ = assemble_positions(deals)
    if symbol is None:
        if len(pos):
            counts = pos["symbol"].value_counts()
            symbol = str(counts.index[0])
        elif "symbol" in deals.columns and len(deals):
            symbol = str(deals["symbol"].dropna().astype(str).mode().iloc[0])
        else:
            raise ValueError("autofill: tidak bisa menentukan symbol dari deals")
    put("symbol", symbol, "deals: symbol terbanyak" if len(pos) else "deals: kolom symbol")

    s_pos = pos[pos["symbol"] == symbol] if len(pos) else pos
    magics = sorted(int(m) for m in s_pos["magic"].dropna().unique()) if "magic" in s_pos.columns else []
    put("strategy.magics", magics, "deals: magic pada posisi simbol ini")

    declared = "FIX_LOT"
    if len(s_pos):
        sd = sizing_diagnostics(
            s_pos,
            {
                **SIZING_THR,
                "cv_near_fixed": cfg["sizing"]["detect"]["cv_near_fixed"],
                "rho_abs": cfg["sizing"]["detect"]["rho_abs"],
            },
        )
        modes = {d["classification"]["detected_mode"] for d in sd.values()}
        declared = "DYNAMIC_LOT" if "DYNAMIC_LOT" in modes else "FIX_LOT"
    put("sizing.mode", declared, "deals: sizing_diagnostics per magic")
    if declared == "FIX_LOT" and len(s_pos):
        put(
            "sizing.fix_lot.value",
            float(s_pos["volume"].median()),
            "deals: median volume posisi",
        )

    if source:
        put("connector.source", source, "argumen --source")
    if server_offset_hours is not None:
        put("server_time.mode", "fixed", "akun/argumen: offset server")
        put("server_time.fixed_hours", float(server_offset_hours), "akun/argumen: offset server")
    else:
        put("server_time.mode", "auto", "default: tidak ada offset eksplisit")

    ref_cap = None
    cap_origin = ""
    if account and account.get("balance") is not None:
        ref_cap = float(account["balance"])
        cap_origin = "akun: balance terminal"
    elif balance_now is not None:
        suggestion = suggest_reference_capital(float(balance_now), deals)
        ref_cap = float(suggestion.get("reference_capital") or suggestion.get("suggested") or balance_now)
        cap_origin = "akun: balance_now + riwayat balance operations"
    if ref_cap is not None:
        put("account.reference_capital", ref_cap, cap_origin)
        put("account.mode", "auto", "akun: ditentukan engine")
    if bars is not None and len(bars):
        put("floating.mode", "estimate_m15", "bars: M15 tersedia")

    check = validate_config(cfg, schema)
    if not check["ok"]:
        raise ValueError(f"autofill: config hasil tidak valid: {check['errors']}")
    return cfg, origins
