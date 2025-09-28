from __future__ import annotations


def test_council_tie_breaker_and_abstentions():
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.schemas import Verdict  # type: ignore

    class Abstain(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return None

    class Pick0(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return 0

    class Pick1(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return 1

    # Tie between 0 and 1, one abstention → lowest index wins deterministically
    c = Council([Pick0(), Pick1(), Abstain()])
    v: Verdict = c.decide(["A", "B"])
    assert v.winner == 0
    assert 0.0 <= v.confidence <= 1.0

    # All abstain → default to index 0 with zero confidence
    c2 = Council([Abstain(), Abstain()])
    v2: Verdict = c2.decide(["A", "B"])  # type: ignore
    assert v2.winner == 0 and v2.confidence == 0.0



