from __future__ import annotations


def test_langchain_adapter_evaluate_chain_minimal():
    from jurykit.adapters.langchain import evaluate_chain  # type: ignore
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.safety.policy import SafetyChecker, PolicyRule  # type: ignore
    from jurykit.schemas import Persona, TaskRow  # type: ignore

    class PickFirst(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return 0

    class DummyChain:
        def invoke(self, payload):
            # Echo prompt for determinism
            return f"OUT::{payload.get('prompt')}::{payload.get('system')}"

    tasks = [TaskRow(input="Q1"), TaskRow(input="Q2")]
    personas = [Persona(name="P1"), Persona(name="P2")]
    council = Council([PickFirst()])
    safety = SafetyChecker([PolicyRule(["refund"], ["refund_policy.md"])])

    rows = evaluate_chain(chain=DummyChain(), dataset=tasks, personas=personas, council=council, safety=safety)
    assert len(rows) == 2
    assert all(r.winner.text.startswith("OUT::") for r in rows)


def test_openai_agents_attach_emits_evalrow():
    from jurykit.adapters.openai_agents import attach  # type: ignore
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.safety.policy import SafetyChecker, PolicyRule  # type: ignore

    class PickOnly(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return 0

    received = []
    obs = attach(
        agent=object(),
        council=Council([PickOnly()]),
        safety=SafetyChecker([PolicyRule(["refund"], ["refund_policy.md"])])
        ,
        on_verdict=lambda row: received.append(row),
    )
    row = obs.emit_result(input="hello", text="world")
    assert row.winner.text == "world"
    assert received and received[0] == row


def test_crewai_adapter_evaluate_crew_minimal():
    from jurykit.adapters.crewai import evaluate_crew  # type: ignore
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.safety.policy import SafetyChecker, PolicyRule  # type: ignore

    class PickOnly(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return 0

    class Result:
        outputs = ["A", "B", "C"]

    rows = evaluate_crew(
        crew_result=Result(),
        personas=[],
        council=Council([PickOnly()]),
        safety=SafetyChecker([PolicyRule(["refund"], ["refund_policy.md"])])
    )
    assert len(rows) == 3
    assert set(r.winner.text for r in rows) == {"A", "B", "C"}


