from __future__ import annotations
from typing import Any
import pytest


def test_council_majority_and_confidence_with_judge_stub():
    # Import lazily to drive implementation
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.schemas import Verdict  # type: ignore

    class FixedJudge(Judge):  # type: ignore
        def __init__(self, pick: int) -> None:
            self._pick = pick

        def score(self, candidates: list[str]) -> int | None:
            return self._pick

    # Three judges, two vote for index 1, one votes for index 0
    judges: list[Any] = [FixedJudge(1), FixedJudge(1), FixedJudge(0)]
    council = Council(judges=judges)

    verdict: Verdict = council.decide(["A", "B"])  # type: ignore
    assert verdict.winner == 1
    # Confidence could be simple majority fraction (2/3)
    assert verdict.confidence == pytest.approx(2 / 3, rel=1e-3, abs=1e-3)

    # Ensure rejudge_sample exists as a stub returning None or a Verdict
    # For Hour 0-1, stub can be present even if unimplemented
    _ = council.rejudge_sample  # attribute exists


