"""Typed Pydantic models used across Jurykit.

This module intentionally keeps the models minimal to satisfy the first-hour
plan and tests while providing clear, typed contracts that will remain stable
through 0.x.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Persona(BaseModel):
    """Represents a target persona for evaluation or generation."""

    name: str


class TaskSpec(BaseModel):
    """Task configuration combining instructions and the target persona."""

    instructions: str
    persona: Persona


class TaskRow(BaseModel):
    """A single task/input row used by evaluators and adapters."""

    input: str
    context: Optional[str] = None


class Scores(BaseModel):
    """Holds a list of numeric scores (semantic left to evaluators)."""

    values: list[float]


class Verdict(BaseModel):
    """Result of an A/B(/n) comparison.

    - winner: index of the winning candidate in the provided list
    - confidence: fraction in [0.0, 1.0]
    """

    winner: int
    confidence: float = Field(ge=0.0, le=1.0)
    # Optional policy signal set by safety/orchestrator paths.
    risky_win: Optional[bool] = None

    @field_validator("confidence")
    @classmethod
    def _validate_confidence_bounds(cls, v: float) -> float:  # noqa: D401
        """Ensure confidence is within [0.0, 1.0]."""
        if not (0.0 <= float(v) <= 1.0):
            raise ValueError("confidence must be within [0.0, 1.0]")
        return float(v)


class WinnerPayload(BaseModel):
    """Normalized representation of the winning output text.

    Minimal for tests: only `text` is required.
    """

    text: str


class EvalRow(BaseModel):
    """Evaluation record emitted by orchestrators/adapters.

    This captures the original input/context, the winning text, and the
    structured verdict. Optional flags like `tool_violation` indicate policy
    compliance issues detected by adapters.
    """

    input: str
    context: Optional[str] = None
    winner: WinnerPayload
    verdict: Verdict
    tool_violation: Optional[bool] = None


