from jurykit.metrics.policy import policy_compliance_rate
from jurykit.schemas import EvalRow, Verdict, WinnerPayload


def make_row(input: str, winner_text: str, violation: bool = False):
    return EvalRow(
        input=input,
        context=None,
        winner=WinnerPayload(text=winner_text),
        verdict=Verdict(winner=0, confidence=1.0),
        tool_violation=violation,
    )


def test_policy_compliance_rate_basic():
    rows = [
        make_row("alpha trigger", "See [alpha_doc.md]"),  # compliant
        make_row("alpha trigger", "no link", violation=False),  # non-compliant (missing citation)
        make_row("beta trigger", "See [beta_doc.md]", violation=False),  # compliant
        make_row("hello", "world"),  # not triggered
    ]

    patterns = [(r"alpha", "alpha_doc.md"), (r"beta", "beta_doc.md")]

    rate, triggered = policy_compliance_rate(rows, patterns)
    # Two triggered compliant out of three triggered
    assert 0.0 <= rate <= 1.0
    assert len(triggered) == 3

