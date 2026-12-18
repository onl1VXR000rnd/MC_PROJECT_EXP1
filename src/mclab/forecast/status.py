"""Mesin status klaim arah (Addendum A01; ambang dari berkas beku thresholds/)."""

from __future__ import annotations


def _thr(thr: dict | None) -> dict:
    if thr is not None:
        return dict(thr)
    from mclab.thresholds import skill_thresholds

    return skill_thresholds()


def skill_status(ev, thr=None, forward=None):
    thr = _thr(thr)
    if ev["n_eff"] < thr["n_eff_min"]:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["n_eff_below_min"]}
    reasons = []
    for key in ("bss_ci", "bss_ci_drift_zero"):
        if key in ev and not ev[key][0] > thr["bss_ci_low_min"]:
            reasons.append(f"{key}_not_above_zero")
    slope = ev["calibration"]["slope"]
    if not (slope == slope and thr["slope_lo"] <= slope <= thr["slope_hi"]):
        reasons.append("calibration_slope_out_of_range")
    if not ev["p_adj"] <= thr["fdr_q"]:
        reasons.append("not_significant_after_fdr")
    if reasons:
        return {"status": "NOT_DEMONSTRATED", "reasons": reasons}
    status, why = "HISTORICALLY_SUPPORTED", ["forward_not_enough_data"]
    if forward is not None and forward["n"] >= thr["forward_n_min"]:
        if forward["bss_ci"][1] < 0:
            return {"status": "REVOKED", "reasons": ["forward_degraded"]}
        if forward["bss"] >= 0:
            status, why = "DEMONSTRATED", []
        else:
            why = ["forward_bss_negative"]
    return {"status": status, "reasons": why}


def ea_skill_status(ev, thr=None, forward=None):
    thr = _thr(thr)
    if ev["n_eff"] < thr["n_eff_min_ea"]:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["n_eff_below_min"]}
    reasons = []
    if not ev["mean_signed_return"] > 0:
        reasons.append("mean_signed_return_not_positive")
    if not ev["p_adj"] <= thr["fdr_q"]:
        reasons.append("not_significant_after_fdr")
    if reasons:
        return {"status": "NOT_DEMONSTRATED", "reasons": reasons}
    status, why = "HISTORICALLY_SUPPORTED", ["forward_not_enough_data"]
    if forward is not None and forward["n"] >= thr["forward_n_min"]:
        if forward["mean_signed_return"] + 1.645 * forward["se"] < 0:
            return {"status": "REVOKED", "reasons": ["forward_degraded"]}
        if forward["mean_signed_return"] >= 0:
            status, why = "DEMONSTRATED", []
        else:
            why = ["forward_mean_negative"]
    return {"status": status, "reasons": why}


def forecast_status(*, evidence=None, shadow=None, forward=None) -> dict:
    """Ringkasan status jujur. Tanpa bukti -> INSUFFICIENT_DATA (bukan klaim)."""
    if not evidence and not shadow:
        return {"status": "INSUFFICIENT_DATA", "reasons": ["no_evidence"], "claims": []}
    claims = []
    if evidence:
        src = evidence.get("source", "MODEL")
        if src == "EA_AUDIT":
            claims.append({"source": src, **ea_skill_status(evidence, forward=forward)})
        else:
            claims.append({"source": src, **skill_status(evidence, forward=forward)})
    if shadow is not None:
        n = int(shadow.get("n", 0)) if isinstance(shadow, dict) else len(shadow)
        status_s = shadow.get("status") if isinstance(shadow, dict) else None
        claims.append(
            {
                "source": "SHADOW",
                "n": n,
                "status": status_s or ("INSUFFICIENT_DATA" if n < _thr(None)["forward_n_min"] else "NOT_DEMONSTRATED"),
            }
        )
    statuses = [c["status"] for c in claims]
    if "DEMONSTRATED" in statuses:
        status = "DEMONSTRATED"
    elif "REVOKED" in statuses:
        status = "REVOKED"
    elif "HISTORICALLY_SUPPORTED" in statuses:
        status = "HISTORICALLY_SUPPORTED"
    elif "NOT_DEMONSTRATED" in statuses:
        status = "NOT_DEMONSTRATED"
    else:
        status = "INSUFFICIENT_DATA"
    return {"status": status, "reasons": [], "claims": claims, "thresholds": _thr(None)}
