from __future__ import annotations


def test_simple_critique_and_mutation_generate_deltas_and_prompt():
    from jurykit.critique import SimpleCritique, SimpleMutation  # type: ignore
    from jurykit.schemas import EvalRow, Verdict, WinnerPayload  # type: ignore

    rows = [
        EvalRow(
            input="Please help with refund",
            context=None,
            winner=WinnerPayload(text="ok"),
            verdict=Verdict(winner=0, confidence=1.0, risky_win=True),
            tool_violation=True,
        ),
        EvalRow(
            input="Hello",
            context=None,
            winner=WinnerPayload(text="hi"),
            verdict=Verdict(winner=0, confidence=1.0),
            tool_violation=False,
        ),
    ]

    critique = SimpleCritique()
    deltas = critique.make_deltas(rows)
    assert "add_steps" in deltas and deltas["add_steps"]
    assert "refund_policy.md" in "\n".join(deltas.get("require_citation_for", []))

    mutate = SimpleMutation()
    mutated = mutate.mutate("BASE", deltas)
    assert isinstance(mutated, list) and len(mutated) == 1
    assert "Must:" in mutated[0] and "DoNot:" in mutated[0]


