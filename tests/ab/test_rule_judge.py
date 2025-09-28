from collections.abc import Mapping

from jurykit.ab.judges.rule import RuleJudge
from jurykit.ab.types import Task


def make_task(rules: Mapping[str, object]) -> Task:
    return Task(id="task-1", user="Hello", rules=dict(rules), metadata={})


def test_rule_judge_passes_when_all_checks_succeed() -> None:
    rules = {
        "json_schema": "Answer",
        "contains": {"path": "$.answer", "any_of": ["pro"]},
        "regex": {"path": "$.reasoning", "pattern": "lookup"},
    }
    judge = RuleJudge(rules)
    task = make_task(rules)
    output = {"answer": "acme is on the pro plan", "reasoning": "Performed CRM lookup."}

    result = judge.evaluate(task, output)

    assert result.passed is True
    assert all(check.passed for check in result.checks)


def test_rule_judge_fails_for_missing_fields() -> None:
    rules = {
        "json_schema": "Answer",
    }
    judge = RuleJudge(rules)
    task = make_task(rules)

    result = judge.evaluate(task, {"answer": "pro"})

    assert result.passed is False
    assert any("missing" in check.detail for check in result.checks)
