import json

RULES = {
    "registered_utc": "2026-12-03T00:00:00Z",       # dibekukan SEBELUM melihat hasil apa pun
    "alpha_key": "alpha_0.05",
    "require_data_origin": "real",
    "flag_account_modes": ["demo"],                   # demo -> flag, bukan WAIT
    "block_risk_scope": ["signal_only_counterfactual"],   # counterfactual tidak boleh PASS
    "block_sizing_tail": ["UNRELIABLE"],
    "block_on_validity": ["STALE", "INVALID"],
    "wait_on_low_confidence": True,
    "required_validation": ["ledger_integrity", "coverage_test"],
    "k_rel_tolerance": 0.25,                          # toleransi relatif untuk perbandingan DD live
}


def _edge_dependence(k_live, ks):
    if k_live <= ks["zero"]:
        return "NONE"
    if k_live <= ks["shrink_point"]:
        return "PARTIAL"
    if k_live <= ks["retain"]:
        return "RETAIN_ONLY"
    return "EXCEEDS_ALL"


def evaluate_gate(report, live, rules=RULES):
    """Gerbang IZIN RISIKO (bukan sinyal arah). Deterministik; report tidak berisi teks PASS/WAIT.
    live = {"symbol", "lot" ATAU "exposure_k", "drawdown_pct"}."""
    reasons, flags, evidence = [], [], {}
    scope = report["scope"]

    if scope["symbol"] != live["symbol"]:
        reasons.append("symbol_mismatch")
    if scope.get("account_mode") in rules["flag_account_modes"]:
        flags.append(f"account_mode_{scope['account_mode']}")
    if scope.get("risk_scope", "as_traded") in rules["block_risk_scope"]:
        reasons.append("risk_scope_counterfactual")
    if report["sizing"]["tail_reliability"] in rules["block_sizing_tail"]:
        reasons.append("sizing_tail_unreliable")

    status = report["validity"]["status"]
    if status in rules["block_on_validity"]:
        reasons.append(f"validity_{status.lower()}")
    elif status == "AGING":
        flags.append("validity_aging")

    if report["ledger"]["data_origin"] != rules["require_data_origin"]:
        reasons.append("data_origin_not_real")

    tier = report["ledger"]["data_sufficiency"]["tier"]
    if tier == "REJECT":
        reasons.append("data_insufficient")
    elif tier in ("LOW_CONFIDENCE", "UNCALIBRATED") and rules["wait_on_low_confidence"]:
        reasons.append(f"data_{tier.lower()}")

    for name in rules["required_validation"]:
        st = report["validation"].get(name, {}).get("status", "MISSING")
        if st != "PASS":
            reasons.append(f"validation_{name}_{st.lower()}")

    ea = report["results"]["exposure_analysis"]
    ref_lot = ea["reference_lot"]
    k_live = live["lot"] / ref_lot if "lot" in live else live.get("exposure_k")
    by_pol = ea["exposure_limit"]["by_policy"]
    headline = ea["exposure_limit"]["headline_policy"]
    limit = by_pol.get(headline, {}).get(rules["alpha_key"])
    if limit is None or k_live is None:
        reasons.append("exposure_limit_or_live_exposure_missing")
    else:
        evidence.update({"headline_policy": headline, "k_star": limit["k_star"], "lot_star": limit["lot_star"], "k_live": k_live})
        if limit["status"] != "OK":
            flags.append(f"exposure_limit_{limit['status'].lower()}")
        if k_live > limit["k_star"]:
            reasons.append("exposure_above_limit")
        ks = {p: by_pol[p][rules["alpha_key"]]["k_star"] for p in ("zero", "shrink_point", "retain")}
        dep = _edge_dependence(k_live, ks)
        evidence["edge_dependence"] = dep
        if dep != "NONE":
            flags.append("edge_dependent_exposure")

    m = report["results"]["metrics"]
    base_k = m["at_exposure_k"]
    if k_live is not None and abs(k_live - base_k) / base_k > rules["k_rel_tolerance"]:
        flags.append("dd_comparison_not_like_for_like")
    elif k_live is not None:
        q = m["max_drawdown_pct"]["quantiles"]
        evidence["live_dd"] = live["drawdown_pct"]
        if live["drawdown_pct"] > q["p99"]:
            reasons.append("live_drawdown_above_p99")
        elif live["drawdown_pct"] > q["p95"]:
            flags.append("live_drawdown_above_p95")

    return {"decision": "WAIT" if reasons else "PASS",
            "reasons": reasons, "flags": flags, "evidence": evidence}


if __name__ == "__main__":
    import sys
    rep = json.load(open(sys.argv[1], encoding="utf-8"))
    live = json.load(open(sys.argv[2], encoding="utf-8"))
    print(json.dumps(evaluate_gate(rep, live), indent=2))
