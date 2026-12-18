"""Pipeline Mode P (engine.mode="price"): harga sintetis (W3, FINAL 10-13).

Return bar disintesis dari riwayat (shuffle / iid / stationary bootstrap / FHS-GARCH-t),
lalu posisi historis diproyeksikan ke jalur harga itu. Estimasi risiko dengan
ketidakpastian; bukan ramalan arah dan bukan klaim akurasi.
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pandas as pd

from mclab.config.validator import validate_config
from mclab.core.drawdown import max_drawdown_pct
from mclab.core.edge import edge_stats
from mclab.core.exposure import exposure_curve, exposure_limits_by_policy
from mclab.core.generators import MODELS, auto_block_length, simulate_paths
from mclab.core.hashing import config_hash
from mclab.core.lots import k_to_lot, lot_to_k
from mclab.core.sizing import SIZING_THR, sizing_diagnostics, sizing_mismatch
from mclab.core.tails import tail_risk_scenarios
from mclab.core.volmodels import fhs_paths_arch, fit_vol_model, model_risk_diagnostics
from mclab.data.balance import balance_operations, suggest_reference_capital
from mclab.data.ledger import assemble_positions, bucket_pnl, overlap_diagnostics
from mclab.data.servertime import server_time_metadata
from mclab.report.writer import SCHEMA_VERSION, build_provenance, new_report_id, to_jsonable

DEFAULT_SEED = 20261204
TF_BARS_PER_DAY = {"M1": 1440, "M5": 288, "M15": 96, "M30": 48, "H1": 24, "H4": 6, "D1": 1}
_BUCKET_RULE = {"1D": "1D", "4H": "4h", "1H": "1h"}


def _forecast_block(bars, eff, symbol, seed):
    from mclab.forecast.fan import forecast_fan, forecast_setups

    if not eff["forecast"]["enabled"]:
        return {
            "status": "NOT_AVAILABLE",
            "drift_source": eff["forecast"]["drift_source"],
            "note": "forecast.enabled=false; report ini murni estimasi risiko",
        }
    bars_per_day = TF_BARS_PER_DAY.get(eff["timeframe"], 96)
    horizons = tuple(max(1, round(d * bars_per_day)) for d in eff["forecast"]["horizons_days"])
    fan = forecast_fan(
        bars,
        horizons=horizons,
        train_min=int(eff["forecast"]["walk_forward"]["train_min"]),
        step=int(eff["forecast"]["walk_forward"]["step"]),
        seed=seed,
    )
    fan["symbol"] = symbol
    primary = max(1, round(eff["forecast"]["primary_horizon_days"] * bars_per_day))
    hrow = next((h for h in fan["horizons"] if h["horizon_bars"] == primary), fan["horizons"][0])
    skill_state = hrow.get("status", "INSUFFICIENT_DATA")
    status = (
        "NOT_AVAILABLE" if hrow.get("p_up_last") is None else ("OK" if skill_state == "DEMONSTRATED" else "DEGRADED")
    )
    setups, setup_meta = {}, None
    if hrow.get("p_up_last") is not None:
        hist = (
            bars.sort_values("time").reset_index(drop=True) if "time" in bars.columns else bars.reset_index(drop=True)
        )
        if "symbol" in hist.columns and (hist["symbol"] == symbol).any():
            hist = hist[hist["symbol"] == symbol].reset_index(drop=True)
        close = hist["close"].to_numpy(float)
        ret = np.diff(np.log(close))
        ret = ret[np.isfinite(ret)]
        if len(ret):
            sigma_step = float(np.std(ret[-min(len(ret), 500) :]))
            entry = float(close[-1])
            band = sigma_step * float(np.sqrt(primary))
            if np.isfinite(band) and band > 0 and entry > 0:
                tp_r, sl_r = float(1.5 * band), float(band)
                slippage = float(eff["forecast"]["costs"]["slippage_price"] or 0.0)
                cost_r = float(slippage / (entry * sl_r)) if entry * sl_r > 0 else 0.0
                setups = forecast_setups(
                    float(hrow["p_up_last"]),
                    float(hrow["p_ref_last"]),
                    sigma_step,
                    entry,
                    tp_r,
                    sl_r,
                    cost_r=cost_r,
                    n_paths=1000,
                    steps=primary,
                    seed=seed,
                )
                setup_meta = {
                    "entry": entry,
                    "sigma_step": sigma_step,
                    "steps": primary,
                    "tp_r": tp_r,
                    "sl_r": sl_r,
                    "cost_r": cost_r,
                    "note": "1R = 1 band sigma horizon utama; TP = 1,5R; EV dikurangi kontrol drift nol",
                }
    return {
        "status": status,
        "symbol": symbol,
        "as_of": fan.get("as_of"),
        "drift_source": eff["forecast"]["drift_source"],
        "directional_skill": {
            "status": hrow.get("status", "INSUFFICIENT_DATA"),
            "source": eff["forecast"]["source"],
            "reasons": hrow.get("reasons", []),
        },
        "signal": (
            {"p_up": hrow["p_up_last"], "p_ref": hrow["p_ref_last"]} if hrow.get("p_up_last") is not None else None
        ),
        "setups": setups,
        "setup_assumption": setup_meta,
        "fan": fan,
    }


def run_price_pipeline(
    deals,
    bars,
    cfg,
    schema,
    n_paths=20_000,
    balance_now=None,
    *,
    generator="fhs",
    vol_model="garch",
    vol_dist="t",
    emit=None,
):
    """Mode P end-to-end. Konfigurasi tidak valid => ValueError."""
    v = validate_config(cfg, schema)
    if not v["ok"]:
        raise ValueError(v["errors"])
    eff = v["effective"]
    symbol, x_pct = eff["symbol"], eff["question"]["x_pct"]
    grid = eff["simulation"]["factor_grid"]
    alphas = sorted({0.01, eff["question"]["alpha"], 0.10})
    seed = eff["seed"] if eff["seed"] is not None else DEFAULT_SEED
    if bars is None or not len(bars):
        raise ValueError("engine.mode='price' butuh --bars (riwayat harga)")

    if emit:
        emit("ASSEMBLING", pct=10, msg="price model assembly")

    hist = bars.sort_values("time").reset_index(drop=True)
    if "symbol" in hist.columns and (hist["symbol"] == symbol).any():
        hist = hist[hist["symbol"] == symbol].reset_index(drop=True)
    close = hist["close"].to_numpy(float)
    logret_pct = np.diff(np.log(close)) * 100.0
    logret_pct = logret_pct[np.isfinite(logret_pct)]
    if len(logret_pct) < 30:
        raise ValueError("Mode P butuh minimal 30 return bar untuk fit/estimasi")
    if eff["history"]["lookback_days"]:
        keep = int(eff["history"]["lookback_days"]) * TF_BARS_PER_DAY.get(eff["timeframe"], 96)
        hist = hist.tail(max(keep, 30)).reset_index(drop=True)
        close = hist["close"].to_numpy(float)
        logret_pct = np.diff(np.log(close)) * 100.0
        logret_pct = logret_pct[np.isfinite(logret_pct)]

    # posisi historis sebagai template eksposur
    pos, counts = assemble_positions(deals)
    pos = pos[pos["symbol"] == symbol]
    if eff["strategy"]["magics"]:
        pos = pos[pos["magic"].isin(eff["strategy"]["magics"])]
    if eff["strategy"]["version_from"]:
        pos = pos[pos["open_time"] >= pd.Timestamp(eff["strategy"]["version_from"])]
    bal = balance_operations(deals)
    sd = sizing_diagnostics(
        pos,
        {
            **SIZING_THR,
            "cv_near_fixed": eff["sizing"]["detect"]["cv_near_fixed"],
            "rho_abs": eff["sizing"]["detect"]["rho_abs"],
        },
    )
    declared = eff["sizing"]["mode"]
    state_dep = any(d["classification"]["state_dependent"] for d in sd.values())
    per_strategy = {}
    for magic, d in sd.items():
        c = d["classification"]
        per_strategy[f"magic={magic}|{symbol}"] = {
            **{
                k: d[k]
                for k in (
                    "n_positions",
                    "distinct_lots",
                    "lot_median",
                    "lot_cv",
                    "spearman_lot_vs_prev_result",
                    "after_loss_vs_after_win_lot_ratio",
                )
            },
            "detected_mode": c["detected_mode"],
            "state_dependent": c["state_dependent"],
            "direction": c["direction"],
            "mismatch_warnings": sizing_mismatch(declared, c["detected_mode"], c["state_dependent"]),
        }
    hist_lot = float(pos["volume"].median()) if len(pos) else 1.0
    fix_cfg = eff["sizing"]["fix_lot"]["value"]
    eval_lot = fix_cfg if declared == "FIX_LOT" and fix_cfg else hist_lot
    ref_lot = 1.0
    k_eval = lot_to_k(eval_lot, ref_lot)
    cap_cfg = eff["account"]["reference_capital"]
    if balance_now is not None:
        sug = suggest_reference_capital(balance_now, deals)
    elif bal["total_deposits"] > bal["total_withdrawals"]:
        sug = {
            "value": float(bal["total_deposits"] - bal["total_withdrawals"]),
            "reason": "deals_net_deposits",
        }
    else:
        closed = deals[deals["type"] != 2]
        realized = closed[["profit", "commission", "swap", "fee"]].sum(axis=1).cumsum()
        dd = float((realized.cummax().clip(lower=0) - realized).max()) if len(realized) else 0.0
        sug = {"value": max(1.0, dd), "reason": "estimated_from_realized_drawdown"}
    capital = cap_cfg if cap_cfg else sug["value"]
    if capital is None:
        raise ValueError("modal referensi tidak dapat diturunkan dari data; isi account.reference_capital")

    if emit:
        emit("SIMULATING", pct=30, msg=f"price model {generator}")
    if generator not in MODELS:
        raise ValueError(f"generator tidak dikenal: {generator!r}; pilihan {MODELS}")
    rng = np.random.default_rng(seed)
    fitted = None
    vol_diag = None
    if generator == "fhs":
        fitted = fit_vol_model(logret_pct, model=vol_model, dist=vol_dist)
        vol_diag = model_risk_diagnostics(logret_pct, model=vol_model, dist=vol_dist)

    contract = eff["floating"]["contract_size"] or 100.0
    last_close = float(close[-1])
    bars_per_day = TF_BARS_PER_DAY.get(eff["timeframe"], 96)
    bucket_rule = _BUCKET_RULE.get(eff["simulation"]["bucket"], "1D")
    if len(pos) == 0:
        raise ValueError("Mode P: tidak ada posisi tertutup untuk proyeksi eksposur")
    hold = ((pos["close_time"] - pos["open_time"]).dt.total_seconds() / 86400 * bars_per_day).round().astype(int)
    hold = hold.clip(1, max(1, len(close) // 2))
    sides = np.where(pos["side"].to_numpy() == 0, 1.0, -1.0)
    vol_scale = (
        (pos["volume"].to_numpy(float) / ref_lot) if eff["sizing"]["mode"] == "DYNAMIC_LOT" else np.ones(len(pos))
    )

    # jalur return per horizon unik (common random numbers)
    cache = {}
    for h in sorted(set(hold.tolist())):
        if generator == "fhs":
            raw = fhs_paths_arch(fitted, h, n_paths, int(rng.integers(0, 2**32 - 1)))
        else:
            raw = simulate_paths(generator, logret_pct, n_paths, h, rng)
        total = raw.sum(axis=1) if raw.ndim == 2 else raw
        cache[h] = np.exp(total / 100.0) - 1.0

    pnl = np.empty((n_paths, len(pos)))
    for i, h in enumerate(hold.to_numpy()):
        pnl[:, i] = sides[i] * vol_scale[i] * last_close * cache[int(h)] * contract

    bucket_keys = pos["close_time"].dt.floor(bucket_rule).to_numpy()
    uniq = np.unique(bucket_keys)
    bucket_mat = np.zeros((n_paths, len(uniq)))
    col = {key: j for j, key in enumerate(uniq)}
    for i, key in enumerate(bucket_keys):
        bucket_mat[:, col[key]] += pnl[:, i]
    cum = np.concatenate([np.zeros((n_paths, 1)), np.cumsum(bucket_mat, axis=1)], axis=1)

    hist_pos = pos.copy()
    hist_pos["volume"], hist_pos["net_pnl"] = 1.0, pos["pnl_per_lot"]
    stream = bucket_pnl(hist_pos, eff["simulation"]["bucket"], "pnl_per_lot").to_numpy()
    bl = auto_block_length(stream if len(stream) >= 3 else bucket_mat.mean(axis=0))
    st = edge_stats(
        stream if len(stream) >= 3 else bucket_mat.mean(axis=0),
        bl,
        np.random.default_rng(seed + 1),
        s0=eff["edge"]["s0"],
    )

    pols = ["retain", "shrink", "shrink_point", "zero"] + (["custom"] if eff["edge"]["policy"] == "custom" else [])
    by_policy = {p: {} for p in pols}
    for a in alphas:
        for p, sol in exposure_limits_by_policy(cum, capital, x_pct, a, st, seed + 2, pols, 1).items():
            by_policy[p][f"alpha_{a}"] = {
                "k_star": sol["k_star"],
                "lot_star": k_to_lot(sol["k_star"], ref_lot),
                "status": sol["status"],
            }
    from mclab.pipeline import _headline_policy

    headline, why = _headline_policy(eff, state_dep)
    curve = exposure_curve(cum, capital, grid, x_pct)
    dd = max_drawdown_pct(capital + k_eval * cum)
    q = {f"p{int(p * 100)}": float(np.quantile(dd, p)) for p in (0.5, 0.9, 0.95, 0.99)}
    ak = f"alpha_{eff['question']['alpha']}"
    ordered = all(
        by_policy["zero"][a]["k_star"] <= by_policy["shrink_point"][a]["k_star"] * (1 + 1e-6)
        and by_policy["shrink_point"][a]["k_star"] <= by_policy["retain"][a]["k_star"] * (1 + 1e-6)
        for a in by_policy["zero"]
    )
    deal_total = (
        deals[deals["position_id"].isin(pos["position_id"]) & (deals["symbol"] != "")][
            ["profit", "commission", "swap", "fee"]
        ]
        .sum()
        .sum()
    )
    chk_pos = abs(pos["net_pnl"].sum() - deal_total) < 1e-9 * (1 + abs(deal_total))
    chk_bkt = abs(bucket_pnl(pos).sum() - pos["net_pnl"].sum()) < 1e-9 * (1 + abs(deal_total))
    st_meta, st_warnings = server_time_metadata(eff["server_time"])
    warnings = sorted({w for d in per_strategy.values() for w in d["mismatch_warnings"]})
    warnings.extend(st_warnings)
    warnings.append("mode_p_estimates_are_model_based_not_historical_frequency")

    tail = None
    if len(logret_pct) >= 30:
        try:
            tail = tail_risk_scenarios(logret_pct, quantiles=(0.95, 0.99))
        except ValueError:
            tail = None

    if emit:
        emit("REPORTING", pct=80, msg="assembling report")
    rep = {
        "schema_version": SCHEMA_VERSION,
        "illustrative_placeholder": False,
        "report_id": new_report_id(),
        "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": {
            "single_symbol": True,
            "symbol": symbol,
            "timeframe": eff["timeframe"],
            "account_type": "hedging",
            "account_mode": eff["account"]["mode"],
            "risk_scope": "signal_only_counterfactual",
            "covers_other_symbols": False,
        },
        "provenance": build_provenance(seed, deals, bars, workers=eff["compute"]["workers"], backend="serial"),
        "config": {"config_hash": config_hash(eff), "changed_from_default": v["changed_from_default"]},
        "question": {"x_pct": x_pct, "alpha_levels": alphas, "horizon": eff["question"]["horizon"]},
        "ledger": {
            "data_origin": "real",
            "unit_of_resampling": f"bucket_{eff['simulation']['bucket']}",
            "pnl_unit": "pnl_per_lot",
            "assembly_counts": counts,
            "balance_operations": {
                **bal,
                "reference_capital": {"value": capital, "source": "user" if cap_cfg else sug["reason"]},
            },
            "overlap_diagnostics": overlap_diagnostics(pos),
            "server_time": st_meta,
            "data_sufficiency": {
                "tier": "UNCALIBRATED",
                "n_positions": len(pos),
                "n_buckets": len(uniq),
                "thresholds_status": "not_calibrated (OI-19)",
            },
            "floating_pnl": {"included": False, "label": None},
        },
        "sizing": {
            "declared_mode": declared,
            "dynamic_scope": eff["sizing"]["dynamic_scope"] if declared == "DYNAMIC_LOT" else None,
            "evaluation_lot": eval_lot,
            "reference_lot": ref_lot,
            "unit": "lot",
            "per_strategy": per_strategy,
            "thresholds_status": "provisional (E-15)",
            "tail_reliability": "RELIABLE",
        },
        "assumptions": {
            "mode": "price_model",
            "generator": generator,
            "block_length": {"method": "politis_white_auto", "value": bl},
            "edge_policy": {
                "policy": eff["edge"]["policy"],
                "one_sided": True,
                "s0_annual_sharpe_prior": st["s0"],
                "mu_hat": st["mu_hat"],
                "se_of_mean": st["se"],
                "lambda": st["lambda"],
                "mu_used": st["mu_shrunk"],
                "posterior_sd": st["post_sd"],
            },
            "capital": {"initial": capital, "peak_includes_initial_capital": True},
            "contract_size": contract,
            "drift": eff["mode_p"]["drift"],
        },
        "volatility_model": {
            "kind": generator,
            "vol_model": vol_model if generator == "fhs" else None,
            "dist": vol_dist if generator == "fhs" else None,
            "diagnostics": vol_diag,
            "tail_scenarios": tail,
            "note": "Mode P: return disintesis dari riwayat; estimasi dengan ketidakpastian",
        },
        "results": {
            "n_paths_total": n_paths,
            "metrics": {"at_exposure_k": k_eval, "max_drawdown_pct": {"quantiles": q}},
            "exposure_analysis": {
                "x_pct": x_pct,
                "unit": "lot",
                "reference_lot": ref_lot,
                "factor_grid": grid,
                "headline_policy": headline,
                "p_dd_gt_x": {str(k): c for k, c in curve.items()},
                "exposure_limit": {"headline_policy": headline, "headline_policy_reason": why, "by_policy": by_policy},
                "edge_dependence": {
                    "point_variants_ordered": bool(ordered),
                    "headline_below_k_zero": bool(
                        by_policy[headline][ak]["k_star"] < by_policy["zero"][ak]["k_star"] - 1e-9
                    ),
                },
            },
        },
        "estimate_uncertainty": {
            "mc_standard_error": {"note": "CI Wilson per titik kurva (prob_with_ci)"},
            "note": "CI hanya mencakup sampling error dan parameter uncertainty; "
            "tidak mencakup kesalahan struktur model",
        },
        "model_risk": {"edge_policy_grid": pols, "headline_policy": headline},
        "validation": {
            "ledger_integrity": {
                "status": "PASS" if (chk_pos and chk_bkt) else "FAIL",
                "checks": [
                    "sum_positions_equals_sum_deals",
                    "sum_buckets_equals_sum_positions",
                    "balance_ops_excluded",
                ],
            },
            "edge_policy_ordering": {"status": "PASS" if ordered else "FAIL"},
            "coverage_test": {"status": "NOT_RUN"},
        },
        "validity": {"status": "FRESH"},
        "usage_scope": {
            "intended_use": ["risk_estimation", "ea_audit"],
            "not_for": ["direction_forecast", "order_execution"],
            "direction_information": "none",
        },
        "warnings": warnings,
        "forecast": _forecast_block(hist, eff, symbol, seed),
    }
    return to_jsonable(rep)
