"""Gerbang v0.4: LONG / SHORT / WAIT (Addendum 9; PRD-M1 FR-M1-23).

Port verbatim dari Reference Kit `snip_addendum.py`. Lapis 1 (izin risiko) =
evaluate_gate v0.3; lapis 2 (arah) hanya dievaluasi bila lapis 1 = PASS. Lab
tidak pernah mengirim order; ini hanya keputusan terhitung.
"""

from __future__ import annotations

import pandas as pd

from mclab.gate.v03 import RULES, evaluate_gate

RULES_F = {
    "registered_utc": "2026-12-07T00:00:00Z",  # dibekukan SEBELUM melihat hasil apa pun
    "allowed_skill_status": ["DEMONSTRATED"],  # HISTORICALLY_SUPPORTED hanya flag, tidak cukup
    "allowed_skill_sources": ["MODEL", "EA_AUDIT"],
    "block_drift_sources": ["scenario"],  # skenario = stres, bukan dasar keputusan
    "min_p_edge": 0.03,  # |P(naik) - p_ref| minimum
    "min_ev_net_r_stress": 0.0,  # EV bersih setelah biaya stres, satuan R (jarak SL)
    "max_forecast_age_min": 1440,  # ramalan kedaluwarsa
}


def evaluate_gate_v04(report, live, rules_f=RULES_F, risk_rules=None):
    """Gerbang v0.4. Lapis 1 (izin risiko) = evaluate_gate v0.3 (tidak berubah). Lapis 2 (arah) hanya dievaluasi
    bila lapis 1 = PASS. Hasil: LONG | SHORT | WAIT. Lab tidak pernah mengirim order; ini hanya keputusan terhitung.
    live: symbol, lot ATAU exposure_k, drawdown_pct, now (ISO-8601 UTC)."""
    risk = evaluate_gate(report, live, risk_rules or RULES)
    out = {
        "decision": "WAIT",
        "risk_permission": risk["decision"],
        "direction": None,
        "reasons": list(risk["reasons"]),
        "flags": list(risk["flags"]),
        "evidence": dict(risk["evidence"]),
    }
    if risk["decision"] != "PASS":
        return out
    fc = report.get("forecast")
    if not fc or fc.get("status") == "NOT_AVAILABLE":
        out["reasons"].append("forecast_missing")
        return out
    if fc.get("symbol") != live["symbol"]:
        out["reasons"].append("forecast_symbol_mismatch")
    sk = fc["directional_skill"]
    out["evidence"]["directional_skill"] = {"status": sk["status"], "source": sk.get("source")}
    if sk["status"] not in rules_f["allowed_skill_status"]:
        out["reasons"].append(f"directional_skill_{sk['status'].lower()}")
        if sk["status"] == "HISTORICALLY_SUPPORTED":
            out["flags"].append("skill_historical_only")
    if sk.get("source") not in rules_f["allowed_skill_sources"]:
        out["reasons"].append("directional_skill_source_unknown")
    if fc["drift_source"] in rules_f["block_drift_sources"]:
        out["reasons"].append("drift_source_scenario")
    age = (pd.Timestamp(live["now"]) - pd.Timestamp(fc["as_of"])).total_seconds() / 60.0
    out["evidence"]["forecast_age_min"] = round(age, 1)
    if age < 0 or age > rules_f["max_forecast_age_min"]:
        out["reasons"].append("forecast_stale")
    if out["reasons"] != risk["reasons"]:
        return out

    p_up, p_ref = fc["signal"]["p_up"], fc["signal"]["p_ref"]
    best, best_ev = None, rules_f["min_ev_net_r_stress"]
    for side_name, sgn in (("LONG", 1), ("SHORT", -1)):
        st = fc["setups"].get(side_name)
        if st is None:
            continue
        edge_ok = sgn * (p_up - p_ref) >= rules_f["min_p_edge"]
        ev = st["ev_net_r_stress"]
        if edge_ok and ev > best_ev:
            best, best_ev = side_name, ev
    if best is None:
        out["reasons"].append("no_edge_after_costs")
        return out
    out.update({"decision": best, "direction": best})
    out["evidence"].update({"p_up": p_up, "ev_net_r_stress": best_ev, "lot_ceiling": out["evidence"].get("lot_star")})
    return out
