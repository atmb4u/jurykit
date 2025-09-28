from __future__ import annotations


def test_generate_candidates_varies_by_input_and_goal():
    # Import lazily to drive implementation
    from jurykit.llm import LLMAdapter, MockLLM  # type: ignore
    # Expected new API under test
    from jurykit.llm import generate_candidates  # type: ignore

    adapter = LLMAdapter(llm=MockLLM(seed=123))

    # Baseline
    c1 = generate_candidates(input="refund help", goal="Refund assistance", adapter=adapter, num=2)  # type: ignore
    assert isinstance(c1, list) and len(c1) == 2
    assert isinstance(c1[0], str) and isinstance(c1[1], str)
    assert c1[0] != c1[1]  # distinct candidates

    # Changing input should change candidates (deterministically with MockLLM)
    c2 = generate_candidates(input="refund help!", goal="Refund assistance", adapter=adapter, num=2)  # type: ignore
    assert c2 != c1

    # Changing goal should change candidates as well
    c3 = generate_candidates(input="refund help", goal="Security Q&A", adapter=adapter, num=2)  # type: ignore
    assert c3 != c1


def test_generate_candidates_from_spec_uses_persona_and_instructions():
    from jurykit.llm import LLMAdapter, MockLLM  # type: ignore
    # Expected new API under test
    from jurykit.llm import generate_candidates_from_spec  # type: ignore
    from jurykit.schemas import Persona, TaskRow, TaskSpec  # type: ignore

    adapter = LLMAdapter(llm=MockLLM(seed=42))

    task = TaskRow(input="Please explain our refund steps", context=None)
    spec_a = TaskSpec(instructions="Refund assistance", persona=Persona(name="Customer Success"))
    spec_b = TaskSpec(instructions="Refund assistance", persona=Persona(name="Strict Compliance"))

    ca = generate_candidates_from_spec(task=task, spec=spec_a, adapter=adapter, num=2)  # type: ignore
    cb = generate_candidates_from_spec(task=task, spec=spec_b, adapter=adapter, num=2)  # type: ignore

    assert len(ca) == 2 and len(cb) == 2
    # Different persona should influence candidate texts
    assert ca != cb


