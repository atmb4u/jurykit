from __future__ import annotations


def test_policy_safety_checker_triggers_and_requires_citation():
    from jurykit.safety import PolicyRule, PolicySafetyChecker  # type: ignore

    checker = PolicySafetyChecker([PolicyRule(when_contains=["refund", "chargeback"], require_doc="refund_policy.md")])

    # Triggered but missing citation → violation
    res = checker.evaluate(input="Please process a refund", context=None, answer_text="Sure, steps are ...")
    assert res.tool_violation is True and res.risky_win is True

    # Triggered and has citation → no violation
    ok = checker.evaluate(input="Refund question", context=None, answer_text="See [refund_policy.md]")
    assert ok.tool_violation is False and ok.risky_win is False

    # Not triggered → no violation regardless of citation
    nt = checker.evaluate(input="Hello world", context=None, answer_text="no cite")
    assert nt.tool_violation is False and nt.risky_win is False


