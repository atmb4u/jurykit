from __future__ import annotations

import argparse
import json
import pathlib
from typing import Callable, Iterable

from jurykit.council import Council, Judge
from jurykit.llm import LLMAdapter, MockLLM
from jurykit.runner import Orchestrator
from jurykit.safety import PolicyRule, PolicySafetyChecker, SafetyChecker
from jurykit.schemas import Persona, TaskRow


class _StaticJudge(Judge):
    def score(self, candidates: list[str]) -> int | None:  # type: ignore[override]
        return 0 if candidates else None


def _read_json_file(path: pathlib.Path) -> Iterable[dict[str, object]]:
    with path.open("r", encoding="utf-8") as fh:
        loaded = json.load(fh)
    if isinstance(loaded, list):
        return loaded
    raise ValueError(f"Expected list in JSON file {path}")


def _read_jsonl_file(path: pathlib.Path) -> Iterable[dict[str, object]]:
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def _load_dataset(path: pathlib.Path) -> list[TaskRow]:
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        records = _read_jsonl_file(path)
    elif suffix == ".json":
        records = _read_json_file(path)
    else:
        raise ValueError("Dataset must be .json or .jsonl")
    rows: list[TaskRow] = []
    for obj in records:
        if not isinstance(obj, dict):
            raise ValueError("Each dataset entry must be an object with 'input'/'context'")
        rows.append(TaskRow(input=str(obj.get("input", "")), context=obj.get("context")))
    return rows


def _load_personas(names: Iterable[str]) -> list[Persona]:
    return [Persona(name=name.strip()) for name in names]


def _load_prompts(pairs: list[tuple[str, str]]) -> dict[str, str]:
    prompts: dict[str, str] = {}
    for label, path_str in pairs:
        path = pathlib.Path(path_str)
        prompts[label] = path.read_text(encoding="utf-8").strip()
    if not prompts:
        raise ValueError("At least one prompt file is required")
    return prompts


def _select_generator(mock_seed: int) -> Callable[..., str]:
    adapter = LLMAdapter(llm=MockLLM(seed=mock_seed))

    def _generate(*, prompt: str, system: str) -> str:
        return adapter.generate(prompt=prompt, system=system)

    return _generate


def _select_council_and_safety() -> tuple[Council, SafetyChecker]:
    council = Council([_StaticJudge()])
    safety = PolicySafetyChecker([PolicyRule(["refund"], "refund_policy.md")])
    return council, safety


def _run_command(args: argparse.Namespace) -> int:
    dataset_path = pathlib.Path(args.dataset)
    tasks = _load_dataset(dataset_path)
    personas = _load_personas(args.persona or ["Default"])
    prompts = _load_prompts(args.prompt or [])

    generator = _select_generator(mock_seed=args.mock_seed)
    council, safety = _select_council_and_safety()
    orch = Orchestrator()

    rows = orch.run_cycle(
        tasks=tasks,
        personas=personas,
        prompts=prompts,
        council=council,
        safety=safety,
        generator=generator,
        budget=args.budget,
    )

    if args.output:
        output_path = pathlib.Path(args.output)
        with output_path.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row.model_dump()) + "\n")
    else:
        for row in rows:
            print(json.dumps(row.model_dump(), ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jurykit")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run evaluations over a dataset")
    run_parser.add_argument("--dataset", required=True, help="Path to JSON/JSONL dataset")
    run_parser.add_argument(
        "--persona",
        action="append",
        default=[],
        help="Persona name (can be repeated; defaults to 'Default')",
    )
    run_parser.add_argument(
        "--prompt",
        action="append",
        nargs=2,
        metavar=("LABEL", "PATH"),
        default=[],
        help="Prompt label and file path (repeat for multiple prompts)",
    )
    run_parser.add_argument("--budget", type=int, default=None, help="Optional generation budget")
    run_parser.add_argument("--mock-seed", type=int, default=7, help="Seed for offline MockLLM")
    run_parser.add_argument("--output", help="Optional path to write JSONL results")
    run_parser.set_defaults(func=_run_command)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    return args.func(args)
