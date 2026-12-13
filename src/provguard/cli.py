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


def load_dotenv(path: str | Path = ".env") -> None:
    """Read KEY=VALUE lines from .env into os.environ (existing variables win)."""
    import os

    path = Path(path)
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ.setdefault(key.strip(), value)


def make_policy(name: str):
    if name == "mock-gullible":
        return GullibleMock()
    if name == "mock-task-follower":
        return TaskFollowerMock()
    if name.startswith("claude"):
        from .llm import ClaudePolicy

        _, _, model = name.partition(":")
        return ClaudePolicy(model) if model else ClaudePolicy()
    if name.startswith("gemini"):
        import os

        from .llm import GeminiPolicy

        if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
            raise SystemExit("No Gemini key: put GEMINI_API_KEY=... in .env (see .env.example) "
                             "or export it. Get one at https://aistudio.google.com/apikey")

        _, _, model = name.partition(":")
        return GeminiPolicy(model) if model else GeminiPolicy()
    raise SystemExit(f"unknown policy {name!r}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="provguard")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eval", help="run scenarios under one or all defense configs")
    e.add_argument("--scenarios", required=True)
    e.add_argument("--policy", default="mock-gullible",
                   help="mock-gullible | mock-task-follower | claude[:<model>] | gemini[:<model>]")
    e.add_argument("--defense", default="all", choices=["all", *DEFENSES])
    e.add_argument("--out", help="write per-episode results as JSONL")
    args = p.parse_args(argv)
    load_dotenv()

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
