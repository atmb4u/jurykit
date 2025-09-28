from jurykit.ab.judges.llm_responses import LLMDecision, LLMResponsesJudge
from jurykit.ab.types import Task


def test_llm_judge_deterministic_rubric_pro_preference() -> None:
    task = Task(id="t1", user="u", rules={})
    judge = LLMResponsesJudge({})

    a = {"answer": "acme is on the pro plan", "reasoning": "looked up in CRM"}
    b = {"answer": "acme is on some plan", "reasoning": "looked up in CRM"}

    decision = judge.evaluate_pair(task=task, variant_a_output=a, variant_b_output=b)
    assert isinstance(decision, LLMDecision)
    assert decision.winner == "A"
    assert decision.confidence >= 0.5


def test_llm_judge_reasoning_length_breaks_ties() -> None:
    task = Task(id="t2", user="u", rules={})
    judge = LLMResponsesJudge({})

    a = {"answer": "generic", "reasoning": "short"}
    b = {"answer": "generic", "reasoning": "a much longer explanation"}

    decision = judge.evaluate_pair(task=task, variant_a_output=a, variant_b_output=b)
    assert decision.winner == "B"


def test_llm_judge_all_equal_tie() -> None:
    task = Task(id="t3", user="u", rules={})
    judge = LLMResponsesJudge({})
    a = {"answer": "generic", "reasoning": "same"}
    b = {"answer": "generic", "reasoning": "same"}

    decision = judge.evaluate_pair(task=task, variant_a_output=a, variant_b_output=b)
    assert decision.winner == "tie"


def test_llm_decision_schema_enforced() -> None:
    # Invalid winner should raise
    try:
        LLMDecision(winner="X", reasons="bad", confidence=0.5)
    except ValueError:
        return
    raise AssertionError("Expected ValueError for invalid winner")


