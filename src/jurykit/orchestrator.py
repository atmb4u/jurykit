from __future__ import annotations

from typing import Dict, List, Sequence, TYPE_CHECKING, Protocol

from jurykit.council.base import Council
from jurykit.safety import SafetyResult
from jurykit.schemas import EvalRow, TaskRow, Verdict, WinnerPayload

if TYPE_CHECKING:  # pragma: no cover - for static typing only
    from jurykit.schemas import Persona


class SafetyEvaluator(Protocol):  # pragma: no cover - typing only
    def evaluate(self, *, input: str, context: str | None, answer_text: str) -> SafetyResult:
        ...


def evaluate_candidates(*, task: TaskRow, candidates: List[str], council: Council, safety: SafetyEvaluator) -> EvalRow:
    """Shared helper to decide winner and apply safety to produce EvalRow.

    Keeps the core logic in one place for reuse across orchestrators/adapters.
    """
    verdict: Verdict = council.decide(candidates)
    winner_text = candidates[verdict.winner] if candidates else ""
    safety_result = safety.evaluate(input=task.input, context=task.context, answer_text=winner_text)
    verdict.risky_win = bool(safety_result.risky_win)
    return EvalRow(
        input=task.input,
        context=task.context,
        winner=WinnerPayload(text=winner_text),
        verdict=verdict,
        tool_violation=bool(safety_result.tool_violation),
    )


class Orchestrator:
    """Minimal orchestrator that produces an EvalRow for KPI computation.

    It delegates decision-making to a Council and policy checks to a
    SafetyChecker, then returns a normalized EvalRow.
    """

    def run(self, *, task: TaskRow, candidates: List[str], council: Council, safety: SafetyEvaluator) -> EvalRow:
        return evaluate_candidates(task=task, candidates=candidates, council=council, safety=safety)

    # Phase 2: simple run_cycle that expands prompts A/B(/n) across tasks and personas
    def run_cycle(
        self,
        *,
        tasks: Sequence[TaskRow],
        personas: Sequence["Persona"],  # forward ref to avoid import at module import-time
        prompts: Dict[str, str],  # label -> prompt text
        council: Council,
        safety: SafetyEvaluator,
        generator,
        budget: int | None = None,
    ) -> List[EvalRow]:
        """Generate candidates per (task, persona, prompt) and return EvalRows.

        `generator` is a callable like `adapter.generate(prompt, system)` or a
        small wrapper that maps (input, system) -> text. We keep this generic to
        avoid coupling to a specific adapter here.
        """
        rows: list[EvalRow] = []

        for task in tasks:
            for persona in personas:
                # Produce one candidate per prompt label for minimal A/B(/n)
                labels = sorted(prompts.keys())
                candidates = [generator(prompt=task.input, system=f"Goal: {prompts[l]}\nPersona: {getattr(persona, 'name', '')}") for l in labels]

                rows.append(
                    evaluate_candidates(task=task, candidates=candidates, council=council, safety=safety)
                )
        return rows


