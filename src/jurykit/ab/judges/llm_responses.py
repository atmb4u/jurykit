"""Deterministic pairwise LLM-style judge (local, no network).

This judge simulates a Responses API style pairwise comparison with a strict
JSON-like schema result: {winner, reasons, confidence}. It is deliberately
deterministic (temperature=0 semantics) so tests can run without network
dependencies and remain stable across environments.

Winner semantics:
- "A" or "B" when one output is preferred under the rubric
- "tie" when outputs are equivalent under the rubric

Rubric (simple, deterministic and explainable):
1. Prefer answers containing the substring "pro" over those that don't.
2. If both or neither contain "pro", prefer the one with longer reasoning.
3. If still equal, return a tie.

Labels (optional):
- The config may include a mapping of task_id -> expected winner ("A", "B",
  or "tie"). The runner uses these labels to compute judge agreement.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from jurykit.ab.types import Task


@dataclass(frozen=True)
class LLMDecision:
    """Strict result schema for pairwise judge decisions."""

    winner: str  # "A", "B", or "tie"
    reasons: str
    confidence: float  # 0.0 .. 1.0

    def __post_init__(self) -> None:
        if self.winner not in {"A", "B", "tie"}:
            raise ValueError("winner must be one of 'A', 'B', 'tie'")
        if not isinstance(self.reasons, str) or not self.reasons:
            raise ValueError("reasons must be a non-empty string")
        if not (0.0 <= float(self.confidence) <= 1.0):
            raise ValueError("confidence must be within [0.0, 1.0]")


class LLMResponsesJudge:
    """Local pairwise judge that mimics Responses API output.

    This class does not perform network calls. It evaluates the given outputs
    based on a simple rubric and returns a strict :class:`LlmDecision`.
    """

    def __init__(self, config: Mapping[str, Any] | None = None):
        self.config: Mapping[str, Any] = dict(config or {})

    def evaluate_pair(
        self,
        *,
        task: Task,
        variant_a_output: Mapping[str, Any],
        variant_b_output: Mapping[str, Any],
    ) -> LLMDecision:
        """Compare two variant outputs and return a deterministic verdict.

        The caller is responsible for recording which logical variant name
        (e.g., "A" or "B") maps to the first or second payload in this call.
        """

        a_answer = str(variant_a_output.get("answer", ""))
        b_answer = str(variant_b_output.get("answer", ""))
        a_reason = str(variant_a_output.get("reasoning", ""))
        b_reason = str(variant_b_output.get("reasoning", ""))

        a_has_pro = "pro" in a_answer.lower()
        b_has_pro = "pro" in b_answer.lower()

        # Rule 1: prefer outputs that include "pro" in the answer
        if a_has_pro and not b_has_pro:
            return LLMDecision(
                winner="A",
                reasons="Answer A indicates 'pro' while B does not.",
                confidence=0.9,
            )
        if b_has_pro and not a_has_pro:
            return LLMDecision(
                winner="B",
                reasons="Answer B indicates 'pro' while A does not.",
                confidence=0.9,
            )

        # Rule 2: prefer longer reasoning if both are otherwise equal by Rule 1
        if len(a_reason) > len(b_reason):
            return LLMDecision(
                winner="A",
                reasons="Reasoning A is more detailed than B.",
                confidence=0.6,
            )
        if len(b_reason) > len(a_reason):
            return LLMDecision(
                winner="B",
                reasons="Reasoning B is more detailed than A.",
                confidence=0.6,
            )

        # Rule 3: tie
        return LLMDecision(
            winner="tie",
            reasons="Outputs are equivalent under rubric.",
            confidence=0.5,
        )


__all__ = ["LLMResponsesJudge", "LLMDecision"]


