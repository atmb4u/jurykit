"""A/B testing primitives for JuryKit using OpenAI Agents SDK."""

from jurykit.ab.agent_session import run_episode_with_agent
from jurykit.ab.judges.base import Judge, JudgeResult
from jurykit.ab.judges.guardrail import GuardrailJudge
from jurykit.ab.judges.llm_responses import LLMDecision, LLMResponsesJudge
from jurykit.ab.metrics import EpisodeMetrics, Metrics
from jurykit.ab.reporters.html import HtmlReporter
from jurykit.ab.reporters.json import JsonReporter
from jurykit.ab.runner import (
    EpisodeRecord,
    ExperimentResult,
    GateResult,
    VariantResult,
    run_experiment,
    run_experiment_sync,
)
from jurykit.ab.tracing import EpisodeTrace, ToolCallTrace
from jurykit.ab.types import (
    AgentFactory,
    AgentSessionConfig,
    ExperimentSpec,
    OpenAIAgentConfig,
    Task,
    VariantSpec,
)

__all__ = [
    "AgentFactory",
    "EpisodeMetrics",
    "EpisodeRecord",
    "EpisodeTrace",
    "ExperimentResult",
    "AgentSessionConfig",
    "ExperimentSpec",
    "GateResult",
    "HtmlReporter",
    "JsonReporter",
    "GuardrailJudge",
    "LLMResponsesJudge",
    "LLMDecision",
    "Judge",
    "JudgeResult",
    "Metrics",
    "OpenAIAgentConfig",
    "run_episode_with_agent",
    "Task",
    "ToolCallTrace",
    "VariantResult",
    "VariantSpec",
    "run_experiment",
    "run_experiment_sync",
]
