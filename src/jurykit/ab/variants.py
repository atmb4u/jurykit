"""Agent variant utilities for quickly deriving multiple configurations from one agent.

This module provides a tiny, framework-agnostic "variation" interface that lets a
developer start with a single agent object and produce multiple variants by applying
either simple attribute overrides or custom mutator functions. The returned factory is
compatible with :class:`jurykit.ab.types.AgentFactory` so it can be plugged into
JuryKit experiments via the YAML `agent_factory` path.

Design goals:
- Require only a base agent instance (no need for a dedicated builder function)
- Support both dictionary overrides and arbitrary mutator callables
- Prefer Pydantic-style immutable updates when available (``model_copy``)
- Fall back to ``copy.deepcopy`` and attribute assignment for general Python objects
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Callable, Protocol
import copy


class _SupportsModelCopy(Protocol):
    def model_copy(self, *, update: Mapping[str, Any] | None = None, deep: bool = False) -> Any:  # pragma: no cover - protocol stub
        ...


AgentMutator = Callable[[Any], Any]


@dataclass(frozen=True)
class AgentVariation:
    """Declarative definition of a variant.

    - If ``apply`` is a mapping, it is treated as attribute overrides.
    - If ``apply`` is a callable, it receives and returns an agent instance.
    """

    name: str
    apply: Mapping[str, Any] | AgentMutator
    description: str = ""


def _has_model_copy(obj: Any) -> bool:
    return hasattr(obj, "model_copy") and callable(getattr(obj, "model_copy"))


def clone_agent(agent: Any) -> Any:
    """Return a deep clone of ``agent``.

    - Uses Pydantic ``model_copy(deep=True)`` when available
    - Falls back to ``copy.deepcopy``
    """

    if _has_model_copy(agent):  # type: ignore[return-value]
        return agent.model_copy(deep=True)  # type: ignore[attr-defined]
    return copy.deepcopy(agent)


def _apply_overrides(agent: Any, overrides: Mapping[str, Any]) -> Any:
    """Apply attribute overrides to an agent, preferring immutable updates.

    Returns a new instance when possible (Pydantic), otherwise mutates a cloned copy.
    """

    if not overrides:
        return agent

    if _has_model_copy(agent):
        # Pydantic style immutable update
        return agent.model_copy(update=dict(overrides))  # type: ignore[attr-defined]

    # Generic Python object: assign attributes on a copy
    updated = copy.deepcopy(agent)
    for key, value in overrides.items():
        setattr(updated, key, value)
    return updated


def _as_mutator(spec: Mapping[str, Any] | AgentMutator) -> AgentMutator:
    if callable(spec):  # type: ignore[call-arg]
        return spec  # type: ignore[return-value]

    overrides = dict(spec)

    def mutator(agent: Any) -> Any:
        return _apply_overrides(agent, overrides)

    return mutator


def build_variant_factory(
    base_agent: Any,
    variations: Mapping[str, Mapping[str, Any] | AgentMutator],
) -> Callable[[str], Any]:
    """Create an AgentFactory-compatible callable from a base agent and variations.

    Parameters
    ----------
    base_agent:
        The starting agent instance to clone for all variants.
    variations:
        Mapping of variant name to either a dict of attribute overrides or a mutator
        function that transforms the cloned agent and returns it.

    Returns
    -------
    Callable[[str, **overrides], Any]
        A function taking ``variant`` (e.g., "A") and optional keyword overrides.
        The function clones the base agent, applies the variant, then applies the
        provided overrides, and returns the resulting agent instance.
    """

    # Pre-compile mutators for fast lookup
    name_to_mutator: dict[str, AgentMutator] = {
        str(name): _as_mutator(spec) for name, spec in variations.items()
    }

    def factory(variant: str, **overrides: Any) -> Any:
        if variant not in name_to_mutator:
            raise ValueError(f"unknown variant '{variant}'")

        # Work from a fresh clone of the base each time
        agent = clone_agent(base_agent)

        # Apply variant-specific transformation
        agent = name_to_mutator[variant](agent)

        # Finally apply ad-hoc overrides provided by the caller/spec
        if overrides:
            agent = _apply_overrides(agent, overrides)

        return agent

    return factory


__all__ = [
    "AgentVariation",
    "AgentMutator",
    "clone_agent",
    "build_variant_factory",
]


