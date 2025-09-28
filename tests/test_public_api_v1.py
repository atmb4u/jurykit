from __future__ import annotations


def test_v1_api_sketch_flow_runs():
    # Import following the v1 sketch in implementation_plan.md
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.safety.policy import SafetyChecker, PolicyRule  # type: ignore
    from jurykit.critique import SimpleCritique, SimpleMutation  # type: ignore
    from jurykit.runner.run import Orchestrator  # type: ignore
    from jurykit.schemas import Persona, TaskRow  # type: ignore

    class MyJudge(Judge):  # type: ignore
        def __init__(self, pick: int = 0) -> None:
            self._pick = pick

        def score(self, candidates: list[str]) -> int | None:
            return self._pick if candidates else None

    council = Council([MyJudge(0), MyJudge(1), MyJudge(1)])
    safety = SafetyChecker([PolicyRule(["refund"], ["refund_policy.md"])])
    crit = SimpleCritique()
    mutate = SimpleMutation()
    orc = Orchestrator(council, safety, crit, mutate)

    tasks = [TaskRow(input="How to request a refund?"), TaskRow(input="Say hello")]
    personas = [Persona(name="New User"), Persona(name="Expert")]
    prompts = {"A": "Be concise", "B": "Be elaborate"}

    rows = orc.run_cycle(tasks, personas, prompts, budget=100)
    assert len(rows) == len(tasks) * len(personas)
    # Ensure structure is present
    for r in rows:
        assert hasattr(r, "winner") and hasattr(r, "verdict")


