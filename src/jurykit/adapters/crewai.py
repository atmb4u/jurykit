from __future__ import annotations

from typing import List, Sequence, TYPE_CHECKING

from jurykit.council import Council
from jurykit.orchestrator import evaluate_candidates
from jurykit.safety.policy import SafetyChecker
from jurykit.schemas import EvalRow, TaskRow

if TYPE_CHECKING:  # pragma: no cover - for type hints only
    from jurykit.schemas import Persona


def evaluate_crew(
    *,
    crew_result,  # object with `.outputs` list[str]
    personas: Sequence["Persona"],
    council: Council,
    safety: SafetyChecker,
) -> List[EvalRow]:
    rows: list[EvalRow] = []
    # Interpret each output as a separate task answer; in real adapter, align to tasks
    for text in getattr(crew_result, "outputs", []) or []:
        # Build a minimal TaskRow since we only have text and no context here
        task = TaskRow(input=text, context=None)
        rows.append(
            evaluate_candidates(task=task, candidates=[text], council=council, safety=safety)
        )
    return rows


