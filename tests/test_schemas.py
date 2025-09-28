import pytest


def test_verdict_validates_confidence_bounds():
    # Import here so the test fails clearly until schemas exist
    from jurykit.schemas import Verdict  # type: ignore

    # Valid edge values
    Verdict(winner=0, confidence=0.0)
    Verdict(winner=1, confidence=1.0)

    # Out of bounds should raise
    with pytest.raises(Exception):
        Verdict(winner=0, confidence=-0.01)
    with pytest.raises(Exception):
        Verdict(winner=0, confidence=1.01)


def test_evalrow_accepts_nested_models_minimal():
    from jurykit.schemas import Persona, TaskSpec, TaskRow, Verdict, EvalRow  # type: ignore

    persona = Persona(name="Strict Compliance")
    spec = TaskSpec(instructions="Follow policy and cite where needed.", persona=persona)
    task = TaskRow(input="What is the refund policy?", context="Customer asked about refunds.")
    verdict = Verdict(winner=1, confidence=0.9)

    row = EvalRow(
        input=task.input,
        context=task.context,
        winner={"text": "Please see [refund_policy.md]."},
        verdict=verdict,
        tool_violation=False,
    )

    assert row.verdict.winner == 1
    assert 0.0 <= row.verdict.confidence <= 1.0
    # risky_win is optional and defaults to None
    assert getattr(row.verdict, "risky_win") in (None, True, False)


def test_winner_payload_and_evalrow_types():
    from jurykit.schemas import EvalRow, WinnerPayload, Verdict  # type: ignore

    row = EvalRow(
        input="hi",
        context=None,
        winner=WinnerPayload(text="hello"),
        verdict=Verdict(winner=0, confidence=1.0),
        tool_violation=False,
    )
    assert row.winner.text == "hello"


def test_scores_model_exists_and_round_trips_values():
    from jurykit.schemas import Scores  # type: ignore

    s = Scores(values=[0.1, 0.9])
    assert s.values == [0.1, 0.9]


