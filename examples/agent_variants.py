"""Example: build variants from an existing Agent instance quickly.

This example demonstrates how a developer who already has a concrete Agent object can
derive A/B variants using :func:`jurykit.build_variant_factory` without rewriting their
factory logic.
"""
from __future__ import annotations

from typing import Any

from jurykit import build_variant_factory

# Reuse the existing example agent as the base object (variant "A")
from examples.agent_factory import make_agent as make_example_agent  # noqa: E402


def _base_agent() -> Any:
    # Start from the existing example control agent
    return make_example_agent("A")


def make_agent_with_variations(variant: str, **overrides: Any) -> Any:
    """Return an Agent variant derived from an existing base Agent.

    Variants defined here intentionally demonstrate both override and mutator styles.
    """

    base = _base_agent()

    variations = {
        # Control: no-op identity (keeps the original base agent)
        "A": lambda a: a,
        # Treatment: lower temperature and nudge instructions
        "B": {
            "name": "JuryKit Example Agent (A/B via variants)",
            "model_settings": {"temperature": 0.0},
            "instructions": getattr(base, "instructions", "")
            + "\nPrefer calling the CRM lookup before drafting the answer.",
        },
    }

    factory = build_variant_factory(base, variations)
    return factory(variant, **overrides)


# Backwards-friendly alias when used from CLI YAML
make_agent = make_agent_with_variations


