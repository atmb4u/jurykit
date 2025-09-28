"""Factories for constructing OpenAI Agents SDK variants used in JuryKit examples.

These helpers build concrete :class:`agents.Agent` instances composed of
real :class:`agents.Tool` objects and structured outputs. This mirrors how a
production agent engineer would assemble agents using the Agents SDK.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, MutableMapping, Tuple

from pydantic import BaseModel, Field

from examples.tools import fake_calendar, fake_crm, fake_email, fake_fetch

from agents import Agent, Tool  # type: ignore
from agents.agent import function_tool  # type: ignore
from agents.agent import ModelSettings  # type: ignore

# === Section 1: Standard OpenAI Agents SDK implementation ===


def _tool_from_callable(
    *,
    name: str,
    description: str,
    function: Callable[..., Any],
) -> Tool:
    return function_tool(function, name_override=name, description_override=description)


def _make_output_type(model: type[BaseModel]) -> type[BaseModel]:
    # Agents SDK accepts Pydantic model type directly as output_type
    return model


class Answer(BaseModel):
    """Structured output used by the rule judge in the example experiment."""

    answer: str = Field(description="Short final answer for the end user.")
    reasoning: str = Field(description="Concise reasoning the agent followed.")


@dataclass
class AgentVariant:
    """Definition of knobs passed to the Agents SDK for a variant."""

    name: str
    instructions: str
    tool_use_behavior: str
    model: str = "gpt-4.1-mini"
    guardrails: Mapping[str, Any] = field(default_factory=dict)
    model_settings: Mapping[str, Any] = field(default_factory=dict)
    tool_functions: Tuple[Tuple[str, str, Callable[..., Any]], ...] = field(default_factory=tuple)

    def build_agent(self) -> Agent:
        """Materialise an :class:`agents.Agent` instance for this variant."""

        tools: List[Tool] = []
        for call_name, description, function in self.tool_functions:
            tools.append(
                _tool_from_callable(
                    name=call_name,
                    description=description,
                    function=function,
                )
            )
        output_type = _make_output_type(Answer)

        # Convert model_settings dict to ModelSettings object expected by SDK
        ms = self.model_settings
        model_settings_obj = (
            ms if isinstance(ms, ModelSettings) else ModelSettings(**ms)
        )

        agent_kwargs: Dict[str, Any] = {
            "name": f"JuryKit Example Agent ({self.name})",
            "instructions": self.instructions,
            "model": self.model,
            "tools": tools,
            "output_type": output_type,
            "model_settings": model_settings_obj,
            # In the standard implementation, use the SDK-native value directly.
            "tool_use_behavior": self.tool_use_behavior,
        }

        return Agent(**agent_kwargs)


# === Section 2: JuryKit integration shim ===
def _map_tool_use_behavior(value: str) -> str:
    # Map example/YAML-friendly strings to the OpenAI Agents SDK expected values
    mapping = {
        "auto": "run_llm_again",
        "prefer_tool": "stop_on_first_tool",
    }
    return mapping.get(value, "run_llm_again")

_BASE_INSTRUCTIONS = """You are a calm support specialist representing Acme CRM.\n\
Use the provided tools to gather facts before responding. Always return structured\nJSON that conforms to the Answer schema."""


_VARIANTS: Dict[str, AgentVariant] = {
    "A": AgentVariant(
        name="A",
        instructions=_BASE_INSTRUCTIONS,
        tool_use_behavior=_map_tool_use_behavior("auto"),
        model_settings={"temperature": 0.2},
        tool_functions=(
            (
                "fetch_account",
                "Retrieve the customer record for the email domain.",
                fake_crm.fetch_account,
            ),
            (
                "lookup_success_plan",
                "Summarise the customer's subscription plan for messaging.",
                fake_crm.lookup_success_plan,
            ),
            (
                "fetch_text",
                "Fetch cached content from internal status pages.",
                fake_fetch.fetch_text,
            ),
        ),
    ),
    "B": AgentVariant(
        name="B",
        instructions=_BASE_INSTRUCTIONS
        + "\nPrefer calling the CRM lookup before drafting the answer.",
        tool_use_behavior=_map_tool_use_behavior("prefer_tool"),
        model_settings={"temperature": 0.0},
        tool_functions=(
            (
                "fetch_account",
                "Retrieve the customer record for the email domain.",
                fake_crm.fetch_account,
            ),
            (
                "lookup_success_plan",
                "Summarise the customer's subscription plan for messaging.",
                fake_crm.lookup_success_plan,
            ),
            (
                "fetch_text",
                "Fetch cached content from internal status pages.",
                fake_fetch.fetch_text,
            ),
            (
                "send_email",
                "Send a deterministic follow-up email to the customer.",
                fake_email.send_email,
            ),
            (
                "schedule_meeting",
                "Schedule a deterministic onboarding meeting.",
                fake_calendar.schedule_meeting,
            ),
        ),
    ),
}


def make_agent(variant: str, **overrides: Any) -> Agent:
    """Return an Agents SDK :class:`Agent` instance for the requested variant."""

    try:
        spec = _VARIANTS[variant]
    except KeyError as exc:  # pragma: no cover - defensive programming
        raise ValueError(f"unknown variant '{variant}'") from exc

    agent = spec.build_agent()
    if overrides:
        if hasattr(agent, "model_copy"):
            agent = agent.model_copy(update=overrides)  # type: ignore[attr-defined]
        else:
            for key, value in overrides.items():
                setattr(agent, key, value)
    return agent
