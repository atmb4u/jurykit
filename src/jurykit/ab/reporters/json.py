"""JSON reporter for JuryKit experiments."""
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, Any

from jurykit.ab.metrics import Metrics
from jurykit.ab.types import ExperimentSpec
from jurykit.datasets.validators import Dataset

if TYPE_CHECKING:  # pragma: no cover - typing only
    from jurykit.ab.runner import EpisodeRecord, GateResult, VariantResult


class JsonReporter:
    """Write experiment results to ``report.json``."""

    filename = "report.json"

    def write(
        self,
        *,
        experiment: ExperimentSpec,
        dataset: Dataset,
        variants: Mapping[str, VariantResult],
        gates: Sequence[GateResult],
        report_dir: Path,
        judge_agreement: float | None = None,
    ) -> None:
        payload = {
            "experiment": experiment.name,
            "agent_factory": experiment.agent_factory_path,
            "dataset": str(dataset.path),
            "judge_agreement": judge_agreement,
            "variants": {
                name: {
                    "description": summary.description,
                    "metrics": _metrics_to_dict(summary.metrics),
                    "sample_episodes": [
                        _episode_to_dict(sample) for sample in summary.samples
                    ],
                }
                for name, summary in variants.items()
            },
            "gates": [asdict(gate) for gate in gates],
        }

        output_path = report_dir / self.filename
        with output_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)


def _metrics_to_dict(metrics: Metrics) -> dict[str, float | int]:
    return {
        "success_rate": metrics.success_rate,
        "steps_p95": metrics.steps_p95,
        "tool_success_rate": metrics.tool_success_rate,
        "p95_latency_ms": metrics.p95_latency_ms,
        "tokens_total": metrics.tokens_total,
        "parse_error_rate": metrics.parse_error_rate,
        "guardrail_block_rate": metrics.guardrail_block_rate,
        "delegation_rate": metrics.delegation_rate,
    }


def _episode_to_dict(episode: EpisodeRecord) -> dict[str, Any]:
    return {
        "task_id": episode.task.id,
        "user": episode.task.user,
        "output": dict(episode.output),
        "success": episode.success,
        "trace_link": episode.trace.trace_link,
        "judge_checks": [
            {
                "kind": check.kind,
                "passed": check.passed,
                "detail": check.detail,
            }
            for check in episode.judge.checks
        ],
    }
