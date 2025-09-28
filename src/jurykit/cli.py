"""Command line entry points for JuryKit."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from jurykit.ab.runner import run_experiment_sync


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jurykit", description="Run JuryKit experiments")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Execute an experiment specification")
    run_parser.add_argument(
        "-e",
        "--experiment",
        required=True,
        help="Path to the experiment YAML specification",
    )
    run_parser.add_argument(
        "--report",
        required=False,
        default="out",
        help="Directory where reports should be written",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        result = run_experiment_sync(args.experiment, args.report)
        return 0 if result.passed() else 1

    parser.error(f"Unknown command {args.command!r}")
    return 1


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    sys.exit(main())
