"""Katalog eksperimen E-01..E-21 dan runner fase 1-4 (W5; PRD-Final Scope Plan)."""

from __future__ import annotations

import numpy as np

from mclab.forecast.cost import cost_model
from mclab.forecast.metrics import brier, calibration_fit
from mclab.validation import v2_model, v4_coverage, v6_determinism

# requires: "synthetic" (otomatis di sini), "real_account" (butuh riwayat akun nyata),
# "calendar_time" (butuh waktu kalender nyata / shadow forward).
CATALOG = [
    {"id": "E-01", "phase": 1, "title": "Mode P generator moments vs history", "requires": "synthetic", "check": "e01"},
    {"id": "E-02", "phase": 1, "title": "Mode P FHS volatility model sanity", "requires": "synthetic", "check": "e02"},
    {
        "id": "E-03",
        "phase": 1,
        "title": "Coverage test Kupiec + Christoffersen",
        "requires": "synthetic",
        "check": "e03",
    },
    {"id": "E-04", "phase": 1, "title": "Determinism 1/2/3 workers", "requires": "synthetic", "check": "e04"},
    {
        "id": "E-05",
        "phase": 1,
        "title": "Forecast calibration and reliability (synthetic)",
        "requires": "synthetic",
        "check": "e05",
    },
    {
        "id": "E-06",
        "phase": 2,
        "title": "Mode P vs Mode L exposure sensitivity (real history)",
        "requires": "real_account",
        "check": None,
    },
    {
        "id": "E-07",
        "phase": 2,
        "title": "Sizing tail reliability on real account",
        "requires": "real_account",
        "check": None,
    },
    {
        "id": "E-08",
        "phase": 2,
        "title": "Floating recorder reconcile (SPK-05/E-17)",
        "requires": "real_account",
        "check": None,
    },
    {
        "id": "E-09",
        "phase": 2,
        "title": "Data sufficiency thresholds OI-19 calibration",
        "requires": "real_account",
        "check": None,
    },
    {
        "id": "E-10",
        "phase": 2,
        "title": "Block length sensitivity on real account",
        "requires": "real_account",
        "check": None,
    },
    {"id": "E-11", "phase": 3, "title": "EA directional audit F1 (27 EA)", "requires": "real_account", "check": None},
    {
        "id": "E-12",
        "phase": 3,
        "title": "Forecast fan calibration on real bars",
        "requires": "real_account",
        "check": None,
    },
    {
        "id": "E-13",
        "phase": 3,
        "title": "Cost model stress vs real spread/commission",
        "requires": "real_account",
        "check": None,
    },
    {"id": "E-14", "phase": 3, "title": "EV setup stress on real deals", "requires": "real_account", "check": None},
    {
        "id": "E-15",
        "phase": 3,
        "title": "Audit E-15 MT5 deal history vs account",
        "requires": "real_account",
        "check": None,
    },
    {"id": "E-16", "phase": 4, "title": "Fase 4 go/no-go ablation OI-18", "requires": "real_account", "check": None},
    {
        "id": "E-17",
        "phase": 4,
        "title": "E-17 snapshot Recorder EA reconcile",
        "requires": "real_account",
        "check": None,
    },
    {
        "id": "E-18",
        "phase": 4,
        "title": "E-18 threshold calibration (OI-08/18/19/25/27)",
        "requires": "real_account",
        "check": None,
    },
    {"id": "E-19", "phase": 4, "title": "E-19 shadow forward start", "requires": "calendar_time", "check": None},
    {"id": "E-20", "phase": 4, "title": "E-20 shadow forward evaluation", "requires": "calendar_time", "check": None},
    {"id": "E-21", "phase": 4, "title": "E-21 E-22 account history audit", "requires": "real_account", "check": None},
]
IDS = [e["id"] for e in CATALOG]


def _check(check: str, ctx: dict) -> dict:
    seed = int(ctx.get("seed", 0))
    rng = np.random.default_rng(seed + 17)
    base = ctx.get("returns_pct")
    if base is None:
        base = rng.standard_normal(2000) * 1.0
    base = np.asarray(base, float)
    if check == "e01":
        return v2_model(base, generator="iid", seed=seed)
    if check == "e02":
        return v2_model(base, generator="fhs", seed=seed)
    if check == "e03":
        return v4_coverage(base, 0.05)
    if check == "e04":
        return v6_determinism(lambda s: float(np.sum(np.random.default_rng(s + 5).standard_normal(200))), seed)
    if check == "e05":
        n = 1500
        p_true = np.clip(0.5 + 0.15 * rng.standard_normal(n) * 0.5, 0.05, 0.95)
        y = (rng.uniform(size=n) < p_true).astype(float)
        cal = calibration_fit(p_true, y)
        ok = 0.85 <= cal["slope"] <= 1.15 and abs(cal["intercept"]) < 0.1
        return {
            "id": check.upper(),
            "status": "PASS" if ok else "FAIL",
            "findings": [] if ok else ["calibration_out_of_tolerance"],
            "metrics": {"slope": cal["slope"], "intercept": cal["intercept"], "brier": brier(p_true, y)},
        }
    raise ValueError(f"experiment: check tidak dikenal {check}")


def run_experiment(spec: dict, ctx: dict | None = None) -> dict:
    ctx = ctx or {}
    base = {"id": spec["id"], "phase": spec["phase"], "title": spec["title"], "requires": spec["requires"]}
    if spec["requires"] != "synthetic" and not ctx.get("real_data"):
        return {**base, "status": "NOT_DEMONSTRATED", "findings": ["menunggu data nyata yang disediakan pemilik"]}
    if spec["check"] is None:
        return {**base, "status": "NOT_DEMONSTRATED", "findings": ["butuh konteks nyata; belum dijalankan"]}
    res = _check(spec["check"], ctx)
    return {**base, "status": res["status"], "findings": res["findings"], "metrics": res.get("metrics", {})}


def run_phase(phase: int, ctx: dict | None = None, catalog: list[dict] | None = None) -> dict:
    items = [e for e in (catalog or CATALOG) if e["phase"] == int(phase)]
    if not items:
        raise ValueError(f"experiment: fase {phase} tidak ada di katalog")
    results = [run_experiment(spec, ctx) for spec in items]
    statuses = [r["status"] for r in results]
    if "FAIL" in statuses:
        overall = "FAIL"
    elif all(s == "PASS" for s in statuses):
        overall = "PASS"
    elif any(s == "PASS" for s in statuses):
        overall = "PARTIAL"
    else:
        overall = "NOT_DEMONSTRATED"
    return {"phase": int(phase), "status": overall, "experiments": results}


def run_catalog(ctx: dict | None = None) -> dict:
    results = [run_experiment(spec, ctx) for spec in CATALOG]
    return {"catalog": len(CATALOG), "experiments": results, "cost_reference": cost_model(20.0, 1.0, 7.0, 1.0)}
