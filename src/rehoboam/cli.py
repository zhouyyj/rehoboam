"""Small command-line surface for exercising the engine before a UI exists."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from rehoboam.domain import InterventionHypothesis
from rehoboam.engine import RehoboamEngine


def _value(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _facts(items: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Fact must use key=value: {item}")
        key, value = item.split("=", 1)
        result[key.strip()] = _value(value.strip())
    return result


def _print(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rehoboam")
    parser.add_argument("--db", default="rehoboam.db", help="Path to the append-only SQLite ledger")
    sub = parser.add_subparsers(dest="command", required=True)

    observe = sub.add_parser("observe", help="Append an observed event")
    observe.add_argument("--kind", default="observation.behavior")
    observe.add_argument("--source", default="user")
    observe.add_argument("--confidence", type=float, default=1.0)
    observe.add_argument("fact", nargs="+", help="Structured key=value facts")

    forecast = sub.add_parser("forecast", help="Simulate momentum, intervention, and outlier trajectories")
    forecast.add_argument("target")
    forecast.add_argument("--horizon", type=int, default=4)
    forecast.add_argument("--intervention", default="Smallest deliberate change")
    forecast.add_argument("--signal", default="A relevant behavior changes before the final outcome.")

    resolve = sub.add_parser("resolve", help="Attach reality to an earlier forecast")
    resolve.add_argument("prediction_id")
    resolve.add_argument("--role", choices=["momentum", "intervention", "outlier"], required=True)
    resolve.add_argument("--occurred", choices=["yes", "no"], required=True)
    resolve.add_argument("--note", default="")

    status = sub.add_parser("status", help="Show the latest state and calibration")
    status.add_argument("target")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    engine = RehoboamEngine(Path(args.db))
    if args.command == "observe":
        event = engine.observe(
            _facts(args.fact),
            kind=args.kind,
            source=args.source,
            confidence=args.confidence,
        )
        _print(event.to_dict())
    elif args.command == "forecast":
        intervention = InterventionHypothesis(
            label=args.intervention,
            early_signal=args.signal,
            assumptions=("The intervention can be attempted during the horizon",),
        )
        _print(
            engine.forecast(
                args.target,
                horizon_steps=args.horizon,
                intervention=intervention,
            ).to_dict()
        )
    elif args.command == "resolve":
        _print(
            engine.resolve(
                args.prediction_id,
                role=args.role,
                occurred=args.occurred == "yes",
                note=args.note,
            ).to_dict()
        )
    elif args.command == "status":
        _print(engine.snapshot(target=args.target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

