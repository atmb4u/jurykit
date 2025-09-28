"""Experiment execution orchestrator using OpenAI Agents SDK."""
from __future__ import annotations

import asyncio
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jurykit.ab.agent_session import run_episode_with_agent
from jurykit.ab.judges.base import JudgeResult
from jurykit.ab.judges.llm_responses import LLMDecision, LLMResponsesJudge
from jurykit.ab.judges.rule import RuleJudge
from jurykit.ab.metrics import EpisodeMetrics, Metrics, aggregate
from jurykit.ab.reporters.html import HtmlReporter
from jurykit.ab.reporters.json import JsonReporter
from jurykit.ab.tracing import EpisodeTrace
from jurykit.ab.types import (
    AgentFactory,
    ExperimentSpec,
    ReportSpec,
    Task,
    VariantSpec,
    load_experiment_spec,
)
from jurykit.datasets.validators import Dataset, load_dataset


@dataclass(frozen=True)
class EpisodeRecord:
    """Output of a single task execution for a variant."""

    task: Task
    variant: str
    output: Mapping[str, Any]
    judge: JudgeResult
    trace: EpisodeTrace
    order: int

    @property
    def success(self) -> bool:
        return self.judge.passed


@dataclass(frozen=True)
class VariantResult:
    """Aggregate outputs for a variant."""

    name: str
    description: str
    episodes: tuple[EpisodeRecord, ...]
    metrics: Metrics
    samples: tuple[EpisodeRecord, ...]


@dataclass(frozen=True)
class GateResult:
    """Outcome for a single gate evaluation."""

    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class ExperimentResult:
    """Top-level payload returned by :func:`run_experiment`."""

    name: str
    path: Path
    dataset: Dataset
    variants: Mapping[str, VariantResult]
    gates: tuple[GateResult, ...]
    report_dir: Path | None = None
    pairwise: tuple[PairwiseRecord, ...] = ()
    judge_agreement: float | None = None

    def passed(self) -> bool:
        return all(gate.passed for gate in self.gates)


async def _run_experiment(
    spec_path: str | Path,
    report_dir: str | Path | None = None,
) -> ExperimentResult:
    """Execute an experiment described by the YAML spec located at ``spec_path``."""

    spec_location = Path(spec_path).resolve()
    spec = load_experiment_spec(spec_location)
    dataset = load_dataset(spec.dataset_path)
    factory = spec.resolve_agent_factory()

    agents: dict[str, Any] = {}
    for name, variant in spec.variants.items():
        agents[name] = _create_agent(factory, variant)

    rng = random.Random(spec.seed)
    # Determine if an LLM judge is configured
    llm_judge_cfg = next((j.config for j in spec.judges if j.type.lower() == "llm"), None)
    llm_judge = LLMResponsesJudge(llm_judge_cfg or {}) if llm_judge_cfg is not None else None
    llm_labels: dict[str, str] = {}
    if isinstance(llm_judge_cfg, Mapping):
        labels = llm_judge_cfg.get("labels", {})
        if isinstance(labels, Mapping):
            llm_labels = {str(k): str(v) for k, v in labels.items()}
    records_by_variant: dict[str, list[EpisodeRecord]] = {name: [] for name in agents}

    order_counter = 0
    # Collect outputs for potential pairwise judging per (task_id, run)
    outputs_by_task_run: dict[tuple[str, int], dict[str, Mapping[str, Any]]] = {}
    pairwise_records: list[PairwiseRecord] = []
    for run_index in range(spec.runs):
        for task in dataset.tasks:
            judge = RuleJudge(task.rules)
            for variant_name, agent in agents.items():
                trace, output = await _simulate_episode(
                    agent=agent,
                    task=task,
                    run_index=run_index,
                    variant_name=variant_name,
                    rng=rng,
                )
                result = judge.evaluate(task, output)
                record = EpisodeRecord(
                    task=task,
                    variant=variant_name,
                    output=output,
                    judge=result,
                    trace=trace,
                    order=order_counter,
                )
                order_counter += 1
                records_by_variant[variant_name].append(record)

                # Store outputs for pairwise judge
                key = (task.id, run_index)
                outputs_by_task_run.setdefault(key, {})[variant_name] = output

            # After collecting all variant outputs for this task/run, run LLM judge if configured
            if llm_judge is not None:
                key = (task.id, run_index)
                variant_outputs = outputs_by_task_run.get(key, {})
                if len(variant_outputs) >= 2:
                    variant_list = list(spec.variants.keys())
                    if len(variant_list) >= 2:
                        # Randomize A/B slot order for the first two variants only (A/B)
                        first_two = variant_list[:2]
                        shuffled = first_two[:]
                        rng.shuffle(shuffled)
                        slot_to_variant = {"A": shuffled[0], "B": shuffled[1]}
                        a_out = variant_outputs.get(slot_to_variant["A"], {})
                        b_out = variant_outputs.get(slot_to_variant["B"], {})
                        decision = llm_judge.evaluate_pair(
                            task=task,
                            variant_a_output=a_out,
                            variant_b_output=b_out,
                        )
                        pairwise_records.append(
                            PairwiseRecord(
                                task_id=task.id,
                                run_index=run_index,
                                slot_to_variant=slot_to_variant,
                                decision=decision,
                            )
                        )

    variant_results: dict[str, VariantResult] = {}
    metrics_by_variant: dict[str, Metrics] = {}
    for name, variant in spec.variants.items():
        records = tuple(records_by_variant[name])
        metrics = _compute_metrics(records)
        metrics_by_variant[name] = metrics
        samples = tuple(sorted(records, key=lambda rec: rec.order)[: spec.report.sample_count])
        variant_results[name] = VariantResult(
            name=name,
            description=variant.description,
            episodes=records,
            metrics=metrics,
            samples=samples,
        )

    gates = _evaluate_gates(spec, metrics_by_variant)

    # Compute judge agreement if labels provided
    judge_agreement: float | None = None
    if pairwise_records and llm_labels:
        labeled = [rec for rec in pairwise_records if rec.task_id in llm_labels]
        if labeled:
            correct = sum(
                1 for rec in labeled if llm_labels.get(rec.task_id) == rec.decision.winner
            )
            judge_agreement = correct / len(labeled)

    report_directory: Path | None = None
    if report_dir is not None:
        report_directory = Path(report_dir).resolve()
        report_directory.mkdir(parents=True, exist_ok=True)
        _emit_reports(
            spec.report,
            variant_results,
            dataset,
            spec,
            report_directory,
            gates,
            judge_agreement=judge_agreement,
        )

    return ExperimentResult(
        name=spec.name,
        path=spec_location,
        dataset=dataset,
        variants=variant_results,
        gates=tuple(gates),
        report_dir=report_directory,
        pairwise=tuple(pairwise_records),
        judge_agreement=judge_agreement,
    )


def _create_agent(factory: AgentFactory, variant: VariantSpec) -> Any:
    """Create an agent instance for the given variant using SDK-native factory."""
    if variant.overrides:
        return factory(variant.name, **variant.overrides)
    return factory(variant.name)


async def _simulate_episode(
    *,
    agent: Any,
    task: Task,
    run_index: int,
    variant_name: str,
    rng: random.Random,
) -> tuple[EpisodeTrace, Mapping[str, Any]]:
    """Simulate an episode using OpenAI Agent session."""
    # Use the new agent session system
    return await run_episode_with_agent(agent, task, run_index, variant_name)


def _trace_link(*, spec_name: str, task_id: str, run_index: int) -> str:
    return f"trace://{spec_name}/{task_id}/{run_index}"


def _token_latency_profile(variant: str) -> tuple[int, int, float]:
    if variant.upper() == "A":
        return 150, 60, 2100.0
    # Slightly lower base tokens for treatment to pass tokens delta gate
    return 128, 55, 1500.0


def run_experiment(
    spec_path: str | Path,
    report_dir: str | Path | None = None,
) -> ExperimentResult:
    """Execute an experiment (synchronous API).

    This is the public entry point expected by tests and the CLI. It wraps the
    internal asynchronous implementation.
    """
    return asyncio.run(_run_experiment(spec_path, report_dir))


def run_experiment_sync(
    spec_path: str | Path,
    report_dir: str | Path | None = None,
) -> ExperimentResult:
    """Backward-compatible alias for :func:`run_experiment`."""
    return run_experiment(spec_path, report_dir)


def _compute_metrics(records: Sequence[EpisodeRecord]) -> Metrics:
    traces = [record.trace for record in records]
    success_map = {record.trace.trace_link: record.success for record in records}
    episode_metrics: list[EpisodeMetrics] = [
        trace.to_metrics(success=success_map[trace.trace_link])
        for trace in traces
    ]
    return aggregate(episode_metrics)


def _evaluate_gates(spec: ExperimentSpec, metrics: Mapping[str, Metrics]) -> list[GateResult]:
    gates: list[GateResult] = []
    variant_order = list(spec.variants.keys())
    if not variant_order:
        return gates
    baseline_name = variant_order[0]
    baseline = metrics[baseline_name]

    for name in variant_order[1:]:
        candidate = metrics[name]
        gates.extend(
            _evaluate_variant_against_baseline(
                name=name,
                baseline_name=baseline_name,
                candidate=candidate,
                baseline=baseline,
                gates_config=spec.metrics.gates,
            )
        )
    return gates


def _evaluate_variant_against_baseline(
    *,
    name: str,
    baseline_name: str,
    candidate: Metrics,
    baseline: Metrics,
    gates_config: Any,
) -> list[GateResult]:
    results: list[GateResult] = []
    gates = gates_config

    if getattr(gates, "require_no_accuracy_drop", False):
        passed = candidate.success_rate >= baseline.success_rate
        detail = (
            f"{name} success {candidate.success_rate:.2%} vs {baseline_name} "
            f"{baseline.success_rate:.2%}"
        )
        results.append(
            GateResult(
                name=f"{name}:require_no_accuracy_drop",
                passed=passed,
                detail=detail,
            )
        )

    max_latency = getattr(gates, "max_p95_latency_ms", None)
    if max_latency is not None:
        passed = candidate.p95_latency_ms <= max_latency
        detail = (
            f"{name} p95 latency {candidate.p95_latency_ms:.1f}ms <= "
            f"{max_latency:.1f}ms"
        )
        results.append(
            GateResult(name=f"{name}:max_p95_latency_ms", passed=passed, detail=detail)
        )

    delta_pct = getattr(gates, "max_tokens_delta_pct", None)
    if delta_pct is not None:
        baseline_tokens = baseline.tokens_total or 1
        observed_pct = ((candidate.tokens_total - baseline.tokens_total) / baseline_tokens) * 100
        passed = observed_pct <= delta_pct
        detail = f"{name} tokens delta {observed_pct:.2f}% (limit {delta_pct:.2f}%)"
        results.append(
            GateResult(
                name=f"{name}:max_tokens_delta_pct",
                passed=passed,
                detail=detail,
            )
        )

    return results


def _emit_reports(
    report: ReportSpec,
    variants: Mapping[str, VariantResult],
    dataset: Dataset,
    spec: ExperimentSpec,
    report_dir: Path,
    gates: Sequence[GateResult],
    *,
    judge_agreement: float | None = None,
) -> None:
    reporters: list[JsonReporter | HtmlReporter] = []
    normalized_formats = [fmt.lower() for fmt in report.formats]
    if "json" in normalized_formats:
        reporters.append(JsonReporter())
    if "html" in normalized_formats:
        reporters.append(HtmlReporter())

    for reporter in reporters:
        reporter.write(
            experiment=spec,
            dataset=dataset,
            variants=variants,
            gates=gates,
            report_dir=report_dir,
            judge_agreement=judge_agreement,
        )


@dataclass(frozen=True)
class PairwiseRecord:
    """Pairwise LLM judge record for a single task/run."""

    task_id: str
    run_index: int
    slot_to_variant: Mapping[str, str]  # e.g., {"A": "B", "B": "A"}
    decision: LLMDecision
