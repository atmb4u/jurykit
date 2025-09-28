"""Synthetic tracing adapter for JuryKit's example environment."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from jurykit.ab.metrics import EpisodeMetrics


@dataclass(frozen=True)
class ToolCallTrace:
    """Represents a single tool invocation executed by an agent."""

    name: str
    success: bool
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int


@dataclass(frozen=True)
class EpisodeTrace:
    """Aggregate of events for a single agent episode."""

    trace_link: str
    tool_calls: tuple[ToolCallTrace, ...]
    completion_tokens: int
    prompt_tokens: int
    latency_ms: float
    steps: int
    parse_error: bool = False
    guardrail_blocked: bool = False
    delegated: bool = False

    def to_metrics(self, *, success: bool) -> EpisodeMetrics:
        tool_calls = len(self.tool_calls)
        tool_errors = sum(1 for call in self.tool_calls if not call.success)
        prompt_tokens = self.prompt_tokens + sum(call.prompt_tokens for call in self.tool_calls)
        completion_tokens = self.completion_tokens + sum(
            call.completion_tokens for call in self.tool_calls
        )
        return EpisodeMetrics(
            success=success,
            tool_calls=tool_calls,
            tool_errors=tool_errors,
            steps=self.steps,
            latency_ms=self.latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            parse_error=self.parse_error,
            guardrail_block=self.guardrail_blocked,
            delegated=self.delegated,
        )


def summarise(
    traces: Iterable[EpisodeTrace], success_map: Mapping[str, bool]
) -> list[EpisodeMetrics]:
    """Summarise a collection of traces into metrics usable by reducers."""

    metrics: list[EpisodeMetrics] = []
    for trace in traces:
        success = success_map.get(trace.trace_link, False)
        metrics.append(trace.to_metrics(success=success))
    return metrics
