from __future__ import annotations


def test_agent_lazy_wrapper_delegates_to_real_agent(monkeypatch):
    import types

    captured = {}

    class FakeRealAgent:
        def __init__(self, instructions, model=None, tools=None):  # type: ignore[no-untyped-def]
            captured["init"] = (instructions, model, tools)

        def respond(self, prompt: str) -> str:  # type: ignore[override]
            return f"OK:{prompt}"

    def fake_import(name):  # type: ignore[no-untyped-def]
        if name == "jurykit.agent.base":
            mod = types.SimpleNamespace()
            mod.Agent = FakeRealAgent
            return mod
        raise ImportError("unexpected import")

    import importlib

    monkeypatch.setattr(importlib, "import_module", fake_import, raising=True)

    from jurykit.agent import Agent  # type: ignore

    agent = Agent(instructions="You are helpful.")
    out = agent.respond("hi")
    assert out == "OK:hi"
    assert captured["init"][0] == "You are helpful."



