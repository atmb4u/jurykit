from __future__ import annotations

from typing import List, Sequence

from jurykit.council import Council
from jurykit.orchestrator import evaluate_candidates
from jurykit.safety.policy import SafetyChecker
from jurykit.schemas import EvalRow, TaskRow


def evaluate_chain(
    *,
    chain,  # Runnable-like object with .invoke(prompt) or __call__
    dataset: Sequence[TaskRow],
    personas: Sequence["Persona"],
    council: Council,
    safety: SafetyChecker,
) -> List[EvalRow]:
    def _call_chain(prompt: str, system: str | None = None) -> str:
        # very thin shim: prefer .invoke, else call
        if hasattr(chain, "invoke"):
            return str(chain.invoke({"prompt": prompt, "system": system}))
        return str(chain(prompt))

    rows: list[EvalRow] = []
    for task in dataset:
        # A/B prompts minimal: use persona name to alter system
        candidates = [
            _call_chain(prompt=task.input, system=f"Persona: {getattr(p, 'name', '')}")
            for p in personas
        ]
        rows.append(
            evaluate_candidates(task=task, candidates=candidates, council=council, safety=safety)
        )
    return rows


