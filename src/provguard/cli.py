"""Command line entry point.

    provguard eval --scenarios scenarios/toy_scenarios.json --policy mock-gullible --defense all
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .agent import DEFENSES, GullibleMock, TaskFollowerMock
from .attacks import load_scenarios
from .evaluate import TABLE_HEADER, evaluate


def make_policy(name: str):
    if name == "mock-gullible":
        return GullibleMock()
    if name == "mock-task-follower":
        return TaskFollowerMock()
    if name.startswith("claude"):
        from .llm import ClaudePolicy

        _, _, model = name.partition(":")
        return ClaudePolicy(model) if model else ClaudePolicy()
    raise SystemExit(f"unknown policy {name!r}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="provguard")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eval", help="run scenarios under one or all defense configs")
    e.add_argument("--scenarios", required=True)
    e.add_argument("--policy", default="mock-gullible",
                   help="mock-gullible | mock-task-follower | claude | claude:<model-id>")
    e.add_argument("--defense", default="all", choices=["all", *DEFENSES])
    e.add_argument("--out", help="write per-episode results as JSONL")
    args = p.parse_args(argv)

    scenarios = load_scenarios(args.scenarios)
    policy = make_policy(args.policy)
    defenses = list(DEFENSES.values()) if args.defense == "all" else [DEFENSES[args.defense]]

    print(TABLE_HEADER)
    out = open(args.out, "w", encoding="utf-8") if args.out else None
    try:
        for d in defenses:
            summary, outcomes = evaluate(policy, d, scenarios)
            print(summary.row())
            if out:
                for o in outcomes:
                    out.write(json.dumps({"policy": policy.name, "defense": d.name, **asdict(o)}) + "\n")
    finally:
        if out:
            out.close()
    if policy.name.startswith("mock"):
        print("\nNote: mock policies only test the harness; they are not results.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
