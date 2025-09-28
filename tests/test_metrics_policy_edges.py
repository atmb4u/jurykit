from __future__ import annotations


def test_policy_metrics_no_trigger_and_violation_even_with_citation():
    from jurykit.metrics import policy_compliance_rate  # type: ignore
    from jurykit.schemas import EvalRow, Verdict, WinnerPayload  # type: ignore

    rows = [
        # Not triggered by patterns → excluded from denominator
        EvalRow(input="hello", context=None, winner=WinnerPayload(text=""), verdict=Verdict(winner=0, confidence=1.0)),
        # Triggered but violation flag set even though citation exists → non-compliant
        EvalRow(
            input="alpha topic",
            context=None,
            winner=WinnerPayload(text="See [alpha_doc.md]"),
            verdict=Verdict(winner=0, confidence=1.0),
            tool_violation=True,
        ),
    ]

    patterns = [(r"alpha", "alpha_doc.md")]
    rate, triggered = policy_compliance_rate(rows, patterns)
    assert len(triggered) == 1
    assert 0.0 <= rate <= 1.0 and rate < 1.0



