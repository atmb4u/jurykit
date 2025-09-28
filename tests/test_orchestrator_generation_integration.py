from __future__ import annotations


def test_orchestrator_with_generated_candidates_and_policy_flags():
    # Lazy imports to drive implementation while keeping tests self-contained
    from jurykit.llm import LLMAdapter, MockLLM  # type: ignore
    from jurykit.llm import generate_candidates  # type: ignore
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.orchestrator import Orchestrator  # type: ignore
    from jurykit.safety import SafetyChecker, SafetyResult  # type: ignore
    from jurykit.schemas import TaskRow  # type: ignore

    class Prefers_shorter_text(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            if not candidates:
                return None
            lengths = [len(c) for c in candidates]
            return min(range(len(candidates)), key=lambda i: lengths[i])

    class SimpleRefundPolicy(SafetyChecker):
        def evaluate(self, *, input: str, context: str | None, answer_text: str) -> SafetyResult:  # type: ignore[override]
            # Mark violation if refund keyword present but missing expected citation
            trigger = "refund" in (input or "").lower()
            missing_cite = "[refund_policy.md]" not in (answer_text or "")
            violation = trigger and missing_cite
            return SafetyResult(tool_violation=bool(violation), risky_win=bool(violation))

    adapter = LLMAdapter(llm=MockLLM(seed=7))

    # Generate 3 candidates dynamically from input+goal
    candidates = generate_candidates(
        input="Need refund details", goal="Refund assistance", adapter=adapter, num=3  # type: ignore
    )
    assert len(candidates) == 3

    council = Council(judges=[Prefers_shorter_text(), Prefers_shorter_text()])
    safety = SimpleRefundPolicy()
    orch = Orchestrator()

    row = orch.run(
        task=TaskRow(input="Need refund details"),
        candidates=candidates,
        council=council,
        safety=safety,
    )

    assert row.winner.text in candidates
    # If the winner lacks the citation while refund is triggered, we flag it
    if "[refund_policy.md]" not in row.winner.text:
        assert row.tool_violation is True
        assert row.verdict.risky_win is True


