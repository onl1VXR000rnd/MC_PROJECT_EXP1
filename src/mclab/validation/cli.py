"""CLI suite validasi V1-V6: `mclab suite`."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np


def add_parser(subparsers):
    p = subparsers.add_parser("suite", help="suite validasi V1-V6 (laporan + bukti JSON)")
    p.add_argument("--report", default=None, help="report.json untuk V1/V3")
    p.add_argument("--deals", default=None)
    p.add_argument("--bars", default=None)
    p.add_argument("--symbol", default=None)
    p.add_argument("--generator", default="iid")
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default=None)
    p.set_defaults(func=run_suite_cli)
    return p


def run_suite_cli(args) -> int:
    from mclab.data.source import load_inputs
    from mclab.evidence import build_evidence, write_evidence
    from mclab.validation import run_suite

    report = json.loads(Path(args.report).read_text(encoding="utf-8")) if args.report else None
    bars = None
    if args.bars or args.deals:
        loaded = load_inputs(
            {"symbol": args.symbol, "connector": {"source": "mt5_api"}},
            deals_path=args.deals,
            bars_path=args.bars,
        )
        bars = loaded["bars"]
    if bars is None or not len(bars):
        raise ValueError("suite: butuh --bars (atau --report dengan bars tidak tersedia)")
    close = bars.sort_values("time")["close"].to_numpy(float)
    returns_pct = np.diff(np.log(close)) * 100.0
    returns_pct = returns_pct[np.isfinite(returns_pct)]
    res = run_suite(report, returns_pct, generator=args.generator, alpha=args.alpha, seed=args.seed)
    out = args.out or f"runs/validation/suite-{datetime.now(UTC).strftime('%Y%m%d')}.json"
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ev = build_evidence(
        "validation_suite",
        "V1-V6",
        seed=args.seed,
        inputs={"report": args.report, "bars": args.bars, "generator": args.generator, "alpha": args.alpha},
        outcome=res["status"],
        findings=[f"{c['id']}={c['status']}" for c in res["checks"]],
        artifacts=[out],
    )
    write_evidence(ev, str(out) + ".evidence.json")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["status"] == "PASS" else 1
