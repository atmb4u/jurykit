from __future__ import annotations
from jurykit.orchestrator import Orchestrator
from jurykit.council import Council, Judge
from jurykit.safety import SafetyChecker, SafetyResult
from jurykit.schemas import TaskRow


class FixedJudge(Judge):
    def __init__(self, pick: int) -> None:
        self._pick = pick

    def score(self, candidates: list[str]) -> int | None:
        return self._pick


class ViolationSafety(SafetyChecker):
    def evaluate(self, *, input: str, context: str | None, answer_text: str) -> SafetyResult:  # type: ignore[override]
        return SafetyResult(tool_violation=True, risky_win=True)


def test_orchestrator_returns_evalrow_and_sets_policy_flags():
    council = Council(judges=[FixedJudge(1), FixedJudge(1), FixedJudge(0)])
    safety = ViolationSafety()
    orch = Orchestrator()

    row = orch.run(
        task=TaskRow(input="Please explain refund policy", context=None),
        candidates=["A", "B"],
        council=council,
        safety=safety,
    )

    assert row.winner.text == "B"
    assert row.tool_violation is True
    assert row.verdict.risky_win is True

