import argparse
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from mclab.core.bootstrap import auto_block_length
from mclab.core.drawdown import max_drawdown_pct
from mclab.core.edge import apply_edge_policy, edge_stats
from mclab.core.exposure import (
    exposure_curve,
    exposure_limits_by_policy,
    simulate_cum_pnl,
)
from mclab.core.floating import simulate_cum_mtm
from mclab.core.floating import floating_series, mtm_bucket, simulate_cum_mtm
from mclab.core.hashing import config_hash
from mclab.core.lots import k_to_lot, lot_to_k
from mclab.core.sizing import SIZING_THR, sizing_diagnostics, sizing_mismatch
from mclab.data.balance import balance_operations, suggest_reference_capital
from mclab.data.ledger import assemble_positions, bucket_pnl, overlap_diagnostics
from mclab.config.validator import validate_config
from mclab.report.writer import write_report  # GX-01: sebelumnya dari snip_final import *


def load_deals_csv(path):
    """Impor file (E2, sumber 'file_import'): kolom sama dengan history_deals_get."""
    return pd.read_csv(path, parse_dates=["time"])


def load_bars_csv(path):
    return pd.read_csv(path, parse_dates=["time"])


def _headline_policy(eff, state_dependent):
    pol = eff["edge"]["policy"]
    if state_dependent and pol == "shrink":
        return "zero", "sizing_state_dependent_auto_switch_to_zero"
    return pol, "default" if pol == "shrink" else "user_selected"


def run_ledger_pipeline(deals, bars, cfg, schema, n_paths=20_000, balance_now=None):
    """Mode L end-to-end: deal -> posisi -> sizing -> blok waktu -> edge policy -> k* per kebijakan -> report v0.3.
    Mengembalikan dict report (belum ditulis). Tidak menyentuh jaringan/broker."""
    v = validate_config(cfg, schema)
    if not v["ok"]:
        raise ValueError(v["errors"])
    eff = v["effective"]
    symbol, x_pct = eff["symbol"], eff["question"]["x_pct"]
    horizon, grid = eff["question"]["horizon"]["value"], eff["simulation"]["factor_grid"]
    alphas = [0.01, eff["question"]["alpha"], 0.10]
    alphas = sorted(set(alphas))
    seed = eff["seed"] if eff["seed"] is not None else 20261204

    # S0b: ledger
    pos, counts = assemble_positions(deals)
    pos = pos[pos["symbol"] == symbol]
    if eff["strategy"]["magics"]:
        pos = pos[pos["magic"].isin(eff["strategy"]["magics"])]
    if eff["strategy"]["version_from"]:
        pos = pos[pos["open_time"] >= pd.Timestamp(eff["strategy"]["version_from"])]
    bal = balance_operations(deals)

    # S0c: sizing per strategi (magic)
    sd = sizing_diagnostics(pos, {**SIZING_THR, "cv_near_fixed": eff["sizing"]["detect"]["cv_near_fixed"],
                                  "rho_abs": eff["sizing"]["detect"]["rho_abs"]})
    declared = eff["sizing"]["mode"]
    state_dep = any(d["classification"]["state_dependent"] for d in sd.values())
    per_strategy = {}
    for magic, d in sd.items():
        c = d["classification"]
        per_strategy[f"magic={magic}|{symbol}"] = {
            **{k: d[k] for k in ("n_positions", "distinct_lots", "lot_median", "lot_cv",
                                  "spearman_lot_vs_prev_result", "after_loss_vs_after_win_lot_ratio")},
            "detected_mode": c["detected_mode"], "state_dependent": c["state_dependent"], "direction": c["direction"],
            "mismatch_warnings": sizing_mismatch(declared, c["detected_mode"], c["state_dependent"])}
    as_traded = declared == "DYNAMIC_LOT" and eff["sizing"]["dynamic_scope"] == "as_traded"
    risk_scope = "signal_only_counterfactual" if (declared == "DYNAMIC_LOT" and not as_traded) else "as_traded"
    tail_unreliable = declared == "DYNAMIC_LOT" and as_traded and state_dep
    hist_lot = float(pos["volume"].median())
    value_col, unit, ref_lot = ("net_pnl", "x_historical_median_lot", hist_lot) if as_traded else ("pnl_per_lot", "lot", 1.0)
    eval_lot = eff["sizing"]["fix_lot"]["value"] if declared == "FIX_LOT" and eff["sizing"]["fix_lot"]["value"] else hist_lot
    k_eval = lot_to_k(eval_lot, ref_lot)

    # modal referensi (OI-21)
    cap_cfg = eff["account"]["reference_capital"]
    sug = suggest_reference_capital(balance_now, deals) if balance_now is not None else {"value": None, "reason": "balance_now_not_given"}
    capital = cap_cfg if cap_cfg else sug["value"]
    if capital is None:
        raise ValueError("modal referensi wajib diisi manual (jendela memuat pendanaan awal atau saldo tak diketahui)")

    # S1/S3: blok waktu (+ estimasi floating bila tersedia)
    rng = np.random.default_rng(seed)
    use_float = eff["floating"]["mode"] == "estimate_m15" and bars is not None
    if use_float:
        unit_pos = pos.copy()
        if value_col == "pnl_per_lot":
            unit_pos["volume"], unit_pos["net_pnl"] = 1.0, pos["pnl_per_lot"]
        fs = floating_series(unit_pos, bars, eff["floating"]["contract_size"] or 100.0)
        mb = mtm_bucket(fs)
        stream, ppb = mb["delta"].to_numpy(), 2
    else:
        stream, ppb = bucket_pnl(pos, eff["simulation"]["bucket"], value_col).to_numpy(), 1
    bl = auto_block_length(stream)
    cum = (simulate_cum_mtm(mb["delta"].to_numpy(), mb["trough"].to_numpy(), n_paths, horizon, bl, rng)
           if use_float else simulate_cum_pnl(stream, n_paths, horizon, bl, rng))
    st = edge_stats(stream, bl, np.random.default_rng(seed + 1), s0=eff["edge"]["s0"])

    # S5b: k* per kebijakan edge
    pols = ["retain", "shrink", "shrink_point", "zero"] + (["custom"] if eff["edge"]["policy"] == "custom" else [])
    by_policy = {p: {} for p in pols}
    for a in alphas:
        for p, sol in exposure_limits_by_policy(cum, capital, x_pct, a, st, seed + 2, pols, ppb).items():
            by_policy[p][f"alpha_{a}"] = {"k_star": sol["k_star"], "lot_star": k_to_lot(sol["k_star"], ref_lot), "status": sol["status"]}
    headline, why = _headline_policy(eff, state_dep)
    head_cum = apply_edge_policy(cum, st, headline, np.random.default_rng(seed + 2), eff["edge"]["custom_mu"], ppb)
    curve = exposure_curve(head_cum, capital, grid, x_pct)
    dd = max_drawdown_pct(capital + k_eval * head_cum)
    q = {f"p{int(p * 100)}": float(np.quantile(dd, p)) for p in (0.5, 0.9, 0.95, 0.99)}
    ak = f"alpha_{eff['question']['alpha']}"
    ordered = all(by_policy["zero"][a]["k_star"] <= by_policy["shrink_point"][a]["k_star"] * (1 + 1e-6)
                  and by_policy["shrink_point"][a]["k_star"] <= by_policy["retain"][a]["k_star"] * (1 + 1e-6) for a in by_policy["zero"])

    # S7: integritas ledger
    deal_total = deals[deals["position_id"].isin(pos["position_id"]) & (deals["symbol"] != "")][["profit", "commission", "swap", "fee"]].sum().sum()
    chk_pos = abs(pos["net_pnl"].sum() - deal_total) < 1e-9 * (1 + abs(deal_total))
    chk_bkt = abs(bucket_pnl(pos).sum() - pos["net_pnl"].sum()) < 1e-9 * (1 + abs(deal_total))
    return {
        "schema_version": "mc-report/0.3.0", "illustrative_placeholder": False,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": {"single_symbol": True, "symbol": symbol, "timeframe": eff["timeframe"], "account_type": "hedging",
                  "account_mode": eff["account"]["mode"], "risk_scope": risk_scope, "covers_other_symbols": False},
        "config": {"config_hash": config_hash(eff), "changed_from_default": v["changed_from_default"]},
        "question": {"x_pct": x_pct, "alpha_levels": alphas, "horizon": eff["question"]["horizon"]},
        "ledger": {"data_origin": "real", "unit_of_resampling": f"time_block_{eff['simulation']['bucket']}", "pnl_unit": value_col,
                   "assembly_counts": counts, "balance_operations": {**bal, "reference_capital": {"value": capital, "source": "user" if cap_cfg else sug["reason"]}},
                   "overlap_diagnostics": overlap_diagnostics(pos),
                   "data_sufficiency": {"tier": "UNCALIBRATED", "n_positions": int(len(pos)), "n_buckets": int(len(stream)), "thresholds_status": "not_calibrated (OI-19)"},
                   "floating_pnl": {"included": bool(use_float), "label": "ESTIMATE" if use_float else None}},
        "sizing": {"declared_mode": declared, "dynamic_scope": eff["sizing"]["dynamic_scope"] if declared == "DYNAMIC_LOT" else None,
                   "evaluation_lot": eval_lot, "reference_lot": ref_lot, "unit": unit, "per_strategy": per_strategy,
                   "thresholds_status": "provisional (E-15)", "tail_reliability": "UNRELIABLE" if tail_unreliable else "RELIABLE"},
        "assumptions": {"mode": "ledger_time_block", "block_length": {"method": "politis_white_auto", "value": bl},
                        "edge_policy": {"policy": eff["edge"]["policy"], "one_sided": True, "s0_annual_sharpe_prior": st["s0"],
                                        "mu_hat": st["mu_hat"], "se_of_mean": st["se"], "lambda": st["lambda"],
                                        "mu_used": st["mu_shrunk"], "posterior_sd": st["post_sd"]},
                        "capital": {"initial": capital, "peak_includes_initial_capital": True}},
        "results": {"n_paths_total": n_paths,
                    "metrics": {"at_exposure_k": k_eval, "max_drawdown_pct": {"quantiles": q}},
                    "exposure_analysis": {"x_pct": x_pct, "unit": unit, "reference_lot": ref_lot, "factor_grid": grid,
                                          "headline_policy": headline, "p_dd_gt_x": {str(k): c for k, c in curve.items()},
                                          "exposure_limit": {"headline_policy": headline, "headline_policy_reason": why, "by_policy": by_policy},
                                          "edge_dependence": {"point_variants_ordered": bool(ordered),
                                                              "headline_below_k_zero": bool(by_policy[headline][ak]["k_star"] < by_policy["zero"][ak]["k_star"] - 1e-9)}}},
        "validation": {"ledger_integrity": {"status": "PASS" if (chk_pos and chk_bkt) else "FAIL",
                                            "checks": ["sum_positions_equals_sum_deals", "sum_buckets_equals_sum_positions", "balance_ops_excluded"]},
                       "edge_policy_ordering": {"status": "PASS" if ordered else "FAIL"},
                       "coverage_test": {"status": "NOT_RUN"}},
        "validity": {"status": "FRESH"},
    }


def report_text_summary(rep):
    """Ringkasan TEKS untuk panel kontrol (tanpa chart). Hanya membaca field kontrak report v0.3."""
    sc, sz = rep["scope"], rep["sizing"]
    el = rep["results"]["exposure_analysis"]["exposure_limit"]
    lines = [f"{sc['symbol']} | akun {sc['account_mode']} | risk_scope {sc['risk_scope']}",
             f"lot evaluasi {sz['evaluation_lot']} | headline {el['headline_policy']} ({el['headline_policy_reason']}) | ekor {sz['tail_reliability']}"]
    pols = el["by_policy"]
    for a in sorted(next(iter(pols.values()))):
        cells = [f"{p} k*={v[a]['k_star']:.3f} (lot {v[a]['lot_star']})" for p, v in pols.items()]
        lines.append(f"  {a}: " + " | ".join(cells))
    val = ", ".join(f"{k}={v['status']}" for k, v in rep["validation"].items())
    lines.append("validasi: " + val)
    warn = [w for d in sz["per_strategy"].values() for w in d["mismatch_warnings"]]
    if warn:
        lines.append("peringatan sizing: " + "; ".join(warn))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mclab")
    ap.add_argument("config")
    ap.add_argument("--deals", required=True)
    ap.add_argument("--bars")
    ap.add_argument("--schema", default="param_schema.json")
    ap.add_argument("--out", default="report.json")
    ap.add_argument("--paths", type=int, default=20_000)
    ap.add_argument("--balance-now", type=float)
    a = ap.parse_args(argv)
    schema = json.load(open(a.schema, encoding="utf-8"))
    cfg = json.load(open(a.config, encoding="utf-8"))
    rep = run_ledger_pipeline(load_deals_csv(a.deals), load_bars_csv(a.bars) if a.bars else None, cfg, schema, a.paths, a.balance_now)
    write_report(rep, a.out)
    return rep


if __name__ == "__main__":
    main()
