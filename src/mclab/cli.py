"""Command line interface for mclab.

S0 skeleton: every subcommand exists and answers --help, but fails loudly
with a clear message until the slice that implements it lands (AGENTS.md §3:
errors are never swallowed silently).
"""

from __future__ import annotations

import argparse
import sys

from mclab import __version__


def _not_available(command: str, slice_name: str) -> int:
    print(
        f"error: '{command}' is not implemented yet (planned for {slice_name}); see docs/prd/PRD-M1 Lab Core.md",
        file=sys.stderr,
    )
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mclab",
        description=(
            "Monte Carlo Lab: risk estimation over MT5 deal history (research only; no trading connectivity)."
        ),
    )
    parser.add_argument("--version", action="version", version=f"mclab {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="run the Monte Carlo pipeline and write a report.json (S1+)")
    p_run.add_argument("config", help="path to config.json")
    p_run.add_argument("--deals", required=True, help="path to deals.csv")
    p_run.add_argument("--bars", required=True, help="path to bars.csv")
    p_run.add_argument("--out", required=True, help="path to output report.json")
    p_run.add_argument("--seed", type=int, default=None, help="override base seed (must be recorded)")

    p_val = sub.add_parser("validate-config", help="validate config.json against mc-params schema (S6)")
    p_val.add_argument("config", help="path to config.json")

    p_gate = sub.add_parser("gate", help="evaluate the gate decision for a report.json (S8)")
    p_gate.add_argument("report", help="path to report.json")
    p_gate.add_argument("--live", required=True, help="path to live.json (live account state)")

    sub.add_parser("bench", help="run the performance benchmark suite (S9)")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    slice_by_command = {
        "run": "slice S1-S7",
        "validate-config": "slice S6",
        "gate": "slice S8",
        "bench": "slice S9",
    }
    slice_name = slice_by_command[args.command]
    return _not_available(args.command, slice_name)


if __name__ == "__main__":
    sys.exit(main())
