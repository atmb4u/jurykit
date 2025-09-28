from __future__ import annotations


def test_generate_candidates_min_one_variant_when_num_is_zero():
    from jurykit.llm import LLMAdapter, MockLLM, generate_candidates  # type: ignore

    adapter = LLMAdapter(llm=MockLLM(seed=1))
    out = generate_candidates(input="x", goal="y", adapter=adapter, num=0)
    assert isinstance(out, list) and len(out) == 1



