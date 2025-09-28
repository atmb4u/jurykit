"""Metrics aggregation helpers for JuryKit experiments."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class EpisodeMetrics:
    """Per-episode statistics captured by the tracing adapter."""

    success: bool
    tool_calls: int
    tool_errors: int
    steps: int
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    parse_error: bool
    guardrail_block: bool
    delegated: bool = False

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(frozen=True)
class Metrics:
    """Aggregated metrics reported for each variant."""

    success_rate: float
    steps_p95: float
    tool_success_rate: float
    p95_latency_ms: float
    tokens_total: int
    parse_error_rate: float
    guardrail_block_rate: float
    delegation_rate: float


def _percentile(values: Sequence[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, ceil(percentile / 100 * len(ordered)) - 1)
    return float(ordered[index])


def aggregate(episodes: Iterable[EpisodeMetrics]) -> Metrics:
    snapshot = list(episodes)
    total = len(snapshot)
    if total == 0:
        return Metrics(0.0, 0.0, 0.0, 0.0, 0, 0.0, 0.0, 0.0)

    success_count = sum(1 for episode in snapshot if episode.success)
    steps_values = [float(ep.steps) for ep in snapshot]
    latency_values = [float(ep.latency_ms) for ep in snapshot]
    # kept for clarity
    tokens_total = sum(ep.total_tokens for ep in snapshot)
    parse_errors = sum(1 for ep in snapshot if ep.parse_error)
    guardrail_blocks = sum(1 for ep in snapshot if ep.guardrail_block)
    delegations = sum(1 for ep in snapshot if ep.delegated)

    # Compute the tool success rate as the mean of per-episode success ratios
    # to avoid overweighting episodes with many tool attempts.
    per_episode_rates = [
        ((ep.tool_calls - ep.tool_errors) / ep.tool_calls) if ep.tool_calls else 1.0
        for ep in snapshot
    ]
    tool_success_rate = sum(per_episode_rates) / total

    return Metrics(
        success_rate=success_count / total,
        steps_p95=_percentile(steps_values, 95.0),
        tool_success_rate=tool_success_rate,
        p95_latency_ms=_percentile(latency_values, 95.0),
        tokens_total=tokens_total,
        parse_error_rate=parse_errors / total,
        guardrail_block_rate=guardrail_blocks / total,
        delegation_rate=delegations / total,
    )
