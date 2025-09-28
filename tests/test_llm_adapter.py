def test_mock_llm_is_deterministic_and_adapter_shapes_output():
    # Import lazily to drive implementation
    from jurykit.llm import LLMAdapter, MockLLM  # type: ignore

    mock = MockLLM(seed=123)
    adapter = LLMAdapter(llm=mock)

    out1 = adapter.generate("Hello")
    out2 = adapter.generate("Hello")

    # Deterministic given same seed & input
    assert out1 == out2
    assert isinstance(out1, str) and len(out1) > 0

    # Changing input changes output but stays deterministic across calls
    out3 = adapter.generate("Hello!")
    assert out3 != out1
    assert adapter.generate("Hello!") == out3


