from __future__ import annotations

from typing import Callable

from jurykit.council import Council
from jurykit.safety.policy import SafetyChecker
from jurykit.schemas import EvalRow, Verdict, WinnerPayload


# Re-export the core Agent to avoid duplication and keep a single source of truth.
try:  # pragma: no cover - exercised in environments with the SDK
    from jurykit.agent.base import Agent  # type: ignore
except Exception:  # pragma: no cover
    # If the core agent cannot import (e.g., optional dependency missing), expose a stub
    class Agent:  # type: ignore
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "OpenAI Agents SDK not available. Install with `uv pip install -e .[agents]`."
            )


def attach(*, agent, council: Council, safety: SafetyChecker, on_verdict: Callable[[EvalRow], None] | None = None):
    """Attach a minimal observer to an Agents SDK-like `agent`.

    Users can call `emit_result(input=..., text=...)` to produce a single-eval row.
    """

    class _Observer:
        def emit_result(self, *, input: str, context: str | None = None, text: str) -> EvalRow:
            candidates = [text]
            verdict = council.decide(candidates)
            winner_text = candidates[verdict.winner]
            safety_result = safety.evaluate(input=input, context=context, answer_text=winner_text)
            verdict.risky_win = bool(safety_result.risky_win)
            row = EvalRow(
                input=input,
                context=context,
                winner=WinnerPayload(text=winner_text),
                verdict=verdict,
                tool_violation=bool(safety_result.tool_violation),
            )
            if on_verdict:
                on_verdict(row)
            return row

    return _Observer()


