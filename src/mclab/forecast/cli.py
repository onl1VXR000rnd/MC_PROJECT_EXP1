"""CLI Mode F: ea-audit (F1), shadow (F4-F5), forecast-status."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np


def add_parser(subparsers):
    p = subparsers.add_parser("ea-audit", help="F1: audit arah EA + fan forecast dari deals/bars")
    p.add_argument("--deals", default=None)
    p.add_argument("--bars", default=None)
    p.add_argument("--symbol", default=None)
    p.add_argument("--magic", type=int, action="append", default=None)
    p.add_argument("--horizon-bars", type=int, default=16)
    p.add_argument("--n-perm", type=int, default=2000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default=None)
    p.add_argument("--json", action="store_true", dest="as_json")
    p.set_defaults(func=run_ea_audit)

    ps = subparsers.add_parser("shadow", help="F4-F5: shadow forward ledger")
    ps.add_argument("--path", default="runs/forecast/shadow.jsonl")
    ps.add_argument("--append", default=None, help="path to record JSON to append")
    ps.add_argument("--evaluate", action="store_true")
    ps.add_argument("--json", action="store_true", dest="as_json")
    ps.set_defaults(func=run_shadow)

    pt = subparsers.add_parser("forecast-status", help="status klaim arah dari bukti")
    pt.add_argument("--evidence", default=None)
    pt.add_argument("--shadow", default=None)
    pt.add_argument("--json", action="store_true", dest="as_json")
    pt.set_defaults(func=run_status)
    return p


def _emit(payload, path, as_json=False):
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
    if as_json or not path:
        print(text)
    else:
        print(f"ditulis -> {path}")


def run_ea_audit(args) -> int:
    from mclab.data.ledger import assemble_positions
    from mclab.data.source import load_inputs
    from mclab.evidence import build_evidence, write_evidence
    from mclab.forecast.audit import directional_audit
    from mclab.forecast.fan import forecast_fan
    from mclab.forecast.metrics import bh_fdr
    from mclab.forecast.status import _thr, ea_skill_status

    loaded = load_inputs(
        {"symbol": args.symbol, "connector": {"source": "mt5_api"}},
        deals_path=args.deals,
        bars_path=args.bars,
    )
    deals, bars = loaded["deals"], loaded["bars"]
    if deals is None or bars is None or not len(bars):
        raise ValueError("ea-audit: butuh --deals dan --bars (atau terminal MT5)")
    pos, _ = assemble_positions(deals)
    if args.magic:
        pos = pos[pos["magic"].isin(args.magic)]
    if args.symbol:
        pos = pos[pos["symbol"] == args.symbol]
    thr = _thr(None)
    symbol = args.symbol or (str(pos["symbol"].iloc[0]) if len(pos) else str(deals["symbol"].iloc[0]))

    audit, status = None, {"status": "INSUFFICIENT_DATA", "reasons": ["no_positions"]}
    if len(pos):
        px = bars.set_index("time")["open" if "open" in bars.columns else "close"]
        sides = np.where(pos["side"].to_numpy() == 0, 1.0, -1.0)
        audit = directional_audit(
            pos["open_time"], sides, px, args.horizon_bars, n_perm=args.n_perm, rng=np.random.default_rng(args.seed)
        )
        if np.isfinite(audit["p_value"]):
            p_adj = float(bh_fdr([audit["p_value"]], q=thr["fdr_q"])["p_adj"][0])
            status = ea_skill_status(
                {
                    "n_eff": audit["n_eff"],
                    "mean_signed_return": audit["mean_signed_return"],
                    "p_adj": p_adj,
                },
                thr,
            )
            audit["p_adj"] = p_adj
        else:
            status = {"status": "INSUFFICIENT_DATA", "reasons": ["too_few_entries"]}
        status = {**status, "source": "EA_AUDIT"}

    fan = forecast_fan(bars, seed=args.seed)
    fan["symbol"] = symbol
    as_of = fan.get("as_of")
    h1 = next((h for h in fan["horizons"] if h["horizon_bars"] == 1), fan["horizons"][0])
    signal = {"p_up": h1.get("p_up_last"), "p_ref": h1.get("p_ref_last")} if h1.get("p_up_last") is not None else None
    forecast_skill_status = status.get("status", "INSUFFICIENT_DATA")
    forecast = {
        "status": "NOT_AVAILABLE" if not signal else ("OK" if forecast_skill_status == "DEMONSTRATED" else "DEGRADED"),
        "symbol": symbol,
        "as_of": as_of,
        "drift_source": "ledger",
        "directional_skill": status if audit is not None else {"status": "INSUFFICIENT_DATA", "source": "EA_AUDIT"},
        "signal": signal,
        "setups": {},
        "fan": fan,
    }
    payload = {"audit": audit, "status": forecast["directional_skill"], "forecast": forecast, "fan": fan}
    out = args.out or f"runs/forecast/ea-audit-{datetime.now(UTC).strftime('%Y%m%d')}.json"
    _emit(payload, out, args.as_json)
    ev = build_evidence(
        "forecast_audit",
        f"ea-audit-{symbol}-{datetime.now(UTC).strftime('%Y%m%d')}",
        seed=args.seed,
        inputs={
            "deals": args.deals or "mt5_api",
            "bars": args.bars or "mt5_api",
            "symbol": symbol,
            "magic": args.magic,
            "horizon_bars": args.horizon_bars,
        },
        outcome="OK",
        findings=[f"status={forecast['directional_skill']['status']}"],
        artifacts=[out],
    )
    write_evidence(ev, str(out) + ".evidence.json")
    return 0


def run_shadow(args) -> int:
    from mclab.forecast.shadow import append_shadow, evaluate_shadow, read_shadow

    if args.append:
        record = json.loads(Path(args.append).read_text(encoding="utf-8"))
        appended = append_shadow(args.path, record)
        payload = {"appended": appended, "n": len(read_shadow(args.path))}
        _emit(payload, None, as_json=True)
        return 0
    records = read_shadow(args.path)
    payload = evaluate_shadow(records)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def run_status(args) -> int:
    from mclab.forecast.shadow import evaluate_shadow, read_shadow
    from mclab.forecast.status import forecast_status

    evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8")) if args.evidence else None
    shadow = None
    if args.shadow:
        shadow = evaluate_shadow(read_shadow(args.shadow))
    payload = forecast_status(evidence=evidence, shadow=shadow)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0
