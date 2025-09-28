"""Core dataclasses and helpers describing JuryKit experiments using OpenAI Agents SDK."""
from __future__ import annotations

from collections.abc import Iterable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass, field
from importlib import import_module
from pathlib import Path
from typing import Any, Protocol

import yaml  # type: ignore[import-untyped]

try:
    from openai.agents import Agent as OpenAIAgent  # type: ignore
    OPENAI_AGENTS_AVAILABLE = True
except ImportError:
    OPENAI_AGENTS_AVAILABLE = False
    OpenAIAgent = Any  # Fallback type


class AgentFactory(Protocol):
    """Callable that returns a configured Agent for a given variant."""

    def __call__(self, variant: str, **overrides: Any) -> Any:
        ...


@dataclass(frozen=True)
class Task:
    """Single dataset entry to be evaluated during an experiment."""

    id: str
    user: str
    rules: Mapping[str, Any]
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class VariantSpec:
    """Configuration overrides for a specific experiment variant."""

    name: str
    description: str = ""
    overrides: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class JudgeSpec:
    """Judge configuration as declared in the experiment spec."""

    type: str
    config: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MetricsGates:
    """Gate thresholds applied to aggregated metrics."""

    require_no_accuracy_drop: bool = False
    max_p95_latency_ms: float | None = None
    max_tokens_delta_pct: float | None = None


@dataclass(frozen=True)
class MetricsSpec:
    """Metrics collection configuration."""

    collect: Sequence[str] = field(default_factory=list)
    gates: MetricsGates = field(default_factory=MetricsGates)


@dataclass(frozen=True)
class ReportSpec:
    """Output report configuration."""

    formats: Sequence[str] = field(default_factory=lambda: ["json"])
    sample_count: int = 0


@dataclass(frozen=True)
class ExperimentSpec:
    """Fully parsed experiment specification."""

    name: str
    dataset_path: Path
    agent_factory_path: str
    runs: int
    seed: int
    variants: Mapping[str, VariantSpec]
    judges: Sequence[JudgeSpec]
    metrics: MetricsSpec
    report: ReportSpec

    def resolve_agent_factory(self) -> AgentFactory:
        """Import and return the configured agent factory."""

        module_path, _, attr = self.agent_factory_path.partition(":")
        if not module_path or not attr:
            raise ValueError(
                f"agent_factory must be in 'module:path' format, got {self.agent_factory_path!r}"
            )
        module = import_module(module_path)
        factory = getattr(module, attr, None)
        if factory is None:
            raise AttributeError(f"Factory '{attr}' not found in module '{module_path}'")
        if not callable(factory):
            raise TypeError(f"Resolved factory '{attr}' from '{module_path}' is not callable")
        # We expose a Protocol, but we cannot guarantee runtime type for dynamic imports.
        # Casting to AgentFactory conveys intent to the type checker.
        return factory  # type: ignore[no-any-return]


def _ensure_path(base: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path

    # Prefer resolution relative to the spec file directory when present
    candidate = (base / path).resolve()
    if candidate.exists():
        return candidate

    # Fallback: allow resolution relative to current working directory
    cwd_candidate = (Path.cwd() / path).resolve()
    if cwd_candidate.exists():
        return cwd_candidate

    # Default to spec-relative path even if it doesn't yet exist (caller may create it)
    return candidate


def load_experiment_spec(path: Path) -> ExperimentSpec:
    """Load and validate an experiment specification from YAML."""

    with path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)

    if not isinstance(raw, MutableMapping):
        raise ValueError("Experiment spec must be a mapping")

    name = str(raw.get("experiment") or "experiment-unnamed")
    dataset = raw.get("dataset")
    if not isinstance(dataset, str):
        raise ValueError("Experiment spec requires 'dataset' path")
    agent_factory = raw.get("agent_factory")
    if not isinstance(agent_factory, str):
        raise ValueError("Experiment spec requires 'agent_factory' path")

    runs = int(raw.get("runs", 1))
    seed = int(raw.get("seed", 0))

    variants_raw = raw.get("variants")
    if not isinstance(variants_raw, MutableMapping) or not variants_raw:
        raise ValueError("Experiment spec requires at least one variant entry")
    variants: dict[str, VariantSpec] = {}
    for name_key, payload in variants_raw.items():
        if not isinstance(payload, MutableMapping):
            raise ValueError(f"Variant '{name_key}' must be a mapping")
        description = str(payload.get("description", ""))
        overrides = payload.get("overrides", {})
        if not isinstance(overrides, Mapping):
            raise ValueError(f"Variant '{name_key}' overrides must be a mapping")
        variants[str(name_key)] = VariantSpec(
            name=str(name_key),
            description=description,
            overrides=dict(overrides),
        )

    judges_raw = raw.get("judges", [])
    judges: list[JudgeSpec] = []
    if not isinstance(judges_raw, Iterable):
        raise ValueError("'judges' must be a sequence")
    for entry in judges_raw:
        if not isinstance(entry, MutableMapping):
            raise ValueError("Each judge entry must be a mapping")
        judge_type = str(entry.get("type"))
        # Preserve arbitrary configuration for non-rule judges (e.g., llm)
        cfg: dict[str, Any] = {k: v for k, v in entry.items() if k != "type"}
        # Normalise checks if provided
        if "checks" in cfg:
            checks = cfg["checks"]
            if not isinstance(checks, Iterable):
                raise ValueError("Judge 'checks' must be a sequence")
            cfg["checks"] = list(checks)
        judges.append(JudgeSpec(type=judge_type, config=cfg))

    metrics_raw = raw.get("metrics", {})
    if not isinstance(metrics_raw, MutableMapping):
        raise ValueError("'metrics' block must be a mapping")
    collect = metrics_raw.get("collect", [])
    if not isinstance(collect, Iterable):
        raise ValueError("metrics.collect must be a sequence")
    gates_raw = metrics_raw.get("gates", {})
    if not isinstance(gates_raw, Mapping):
        raise ValueError("metrics.gates must be a mapping")
    gates = MetricsGates(
        require_no_accuracy_drop=bool(gates_raw.get("require_no_accuracy_drop", False)),
        max_p95_latency_ms=(
            float(gates_raw["max_p95_latency_ms"])
            if "max_p95_latency_ms" in gates_raw
            else None
        ),
        max_tokens_delta_pct=(
            float(gates_raw["max_tokens_delta_pct"])
            if "max_tokens_delta_pct" in gates_raw
            else None
        ),
    )
    metrics = MetricsSpec(collect=list(collect), gates=gates)

    report_raw = raw.get("report", {})
    if not isinstance(report_raw, Mapping):
        raise ValueError("'report' block must be a mapping")
    formats = report_raw.get("formats", ["json"])
    if not isinstance(formats, Iterable):
        raise ValueError("report.formats must be a sequence")
    samples = report_raw.get("samples", {})
    sample_count = 0
    if isinstance(samples, Mapping):
        sample_count = int(samples.get("include", 0))
    elif isinstance(samples, int):
        sample_count = int(samples)
    report = ReportSpec(formats=list(formats), sample_count=sample_count)

    base_dir = path.parent
    dataset_path = _ensure_path(base_dir, dataset)

    return ExperimentSpec(
        name=name,
        dataset_path=dataset_path,
        agent_factory_path=agent_factory,
        runs=runs,
        seed=seed,
        variants=variants,
        judges=judges,
        metrics=metrics,
        report=report,
    )


@dataclass(frozen=True)
class OpenAIAgentConfig:
    """Configuration for creating OpenAI Agent instances."""

    name: str
    instructions: str
    model: str = "gpt-4.1-mini"
    tools: Sequence[Any] = field(default_factory=list)
    output_schema: Any = None
    tool_resources: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    model_settings: Mapping[str, Any] = field(default_factory=dict)
    guardrails: Mapping[str, Any] = field(default_factory=dict)
    tool_use: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AgentSessionConfig:
    """Configuration for agent session management."""

    max_concurrent_sessions: int = 10
    session_timeout_seconds: int = 300
    retry_attempts: int = 3
    enable_tracing: bool = True
    trace_sample_rate: float = 1.0
