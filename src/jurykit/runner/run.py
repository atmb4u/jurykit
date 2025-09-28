from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence

from jurykit.council import Council
from jurykit.orchestrator import Orchestrator as _CoreOrchestrator
from jurykit.safety.policy import SafetyChecker
from jurykit.schemas import EvalRow, TaskRow


@dataclass
class Orchestrator:
    """v1-sketched Orchestrator wrapper.

    Stores council and safety, and provides a `run_cycle` API compatible with
    the public sketch. Critique/Mutation are currently accepted but unused in
    the minimal implementation.
    """

    council: Council
    safety: SafetyChecker
    critique: object | None = None
    mutation: object | None = None

    def __post_init__(self) -> None:  # pragma: no cover - trivial wiring
        self._core = _CoreOrchestrator()

    def run_cycle(
        self,
        tasks: Sequence[TaskRow],
        personas: Sequence["Persona"],  # forward ref only
        prompts: Dict[str, str],
        *,
        budget: Optional[int] = None,
    ) -> List[EvalRow]:
        # Build a simple generator compatible with the core `run_cycle`.
        def _generator(*, prompt: str, system: str) -> str:
            # minimal deterministic combination for tests
            return f"{system} :: {prompt}"

        return self._core.run_cycle(
            tasks=tasks,
            personas=personas,
            prompts=prompts,
            council=self.council,
            safety=self.safety,
            generator=_generator,
            budget=budget,
        )


