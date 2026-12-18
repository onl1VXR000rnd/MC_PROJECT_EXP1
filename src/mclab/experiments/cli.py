"""CLI katalog eksperimen: `mclab experiment` dan `mclab run-phase`."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


def add_parser(subparsers):
    p = subparsers.add_parser("experiment", help="katalog eksperimen E-01..E-21 (synthetic/real)")
    p.add_argument("--list", action="store_true", dest="list_only")
    p.add_argument("--id", default=None, help="jalankan satu ID, mis. E-01")
    p.add_argument("--phase", type=int, default=None)
    p.add_argument("--real-data", action="store_true", help="tandai data nyata tersedia")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default=None)
    p.set_defaults(func=run_experiment_cli)

    pr = subparsers.add_parser("run-phase", help="jalankan fase eksperimen 1-4 + bukti JSON")
    pr.add_argument("phase", type=int)
    pr.add_argument("--real-data", action="store_true")
    pr.add_argument("--seed", type=int, default=0)
    pr.add_argument("--out", default=None)
    pr.set_defaults(func=run_phase_cli)
    return p


def _write(payload, out, default_name):
    out = out or f"runs/experiments/{default_name}-{datetime.now(UTC).strftime('%Y%m%d')}.json"
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def run_experiment_cli(args) -> int:
    from mclab.evidence import build_evidence, write_evidence
    from mclab.experiments.catalog import CATALOG, run_experiment, run_phase

    ctx = {"real_data": args.real_data, "seed": args.seed}
    if args.list_only:
        print(json.dumps([{k: e[k] for k in ("id", "phase", "title", "requires")} for e in CATALOG], indent=2))
        return 0
    if args.id:
        spec = next((e for e in CATALOG if e["id"] == args.id), None)
        if spec is None:
            raise ValueError(f"experiment: ID {args.id!r} tidak ada di katalog")
        payload = run_experiment(spec, ctx)
        name = f"experiment-{args.id}"
    elif args.phase is not None:
        payload = run_phase(args.phase, ctx)
        name = f"phase-{args.phase}"
    else:
        raise ValueError("experiment: pakai --list, --id E-xx, atau --phase N")
    out = _write(payload, args.out, name)
    ev = build_evidence(
        "experiment",
        name,
        seed=args.seed,
        inputs={"id": args.id, "phase": args.phase, "real_data": args.real_data},
        outcome=payload.get("status", "OK"),
        artifacts=[out],
    )
    write_evidence(ev, str(out) + ".evidence.json")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def run_phase_cli(args) -> int:
    from mclab.evidence import build_evidence, write_evidence
    from mclab.experiments.catalog import run_phase

    payload = run_phase(args.phase, {"real_data": args.real_data, "seed": args.seed})
    out = _write(payload, args.out, f"phase-{args.phase}")
    ev = build_evidence(
        "experiment_phase",
        f"phase-{args.phase}",
        seed=args.seed,
        inputs={"phase": args.phase, "real_data": args.real_data},
        outcome=payload["status"],
        findings=[f"{e['id']}={e['status']}" for e in payload["experiments"]],
        artifacts=[out],
    )
    write_evidence(ev, str(out) + ".evidence.json")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0
