from __future__ import annotations


def test_orchestrator_run_cycle_generates_rows_for_tasks_personas_prompts():
    from jurykit.schemas import Persona, TaskRow  # type: ignore
    from jurykit.council import Council, Judge  # type: ignore
    from jurykit.orchestrator import Orchestrator  # type: ignore
    from jurykit.safety import SafetyChecker, SafetyResult  # type: ignore

    class PickFirst(Judge):  # type: ignore
        def score(self, candidates: list[str]) -> int | None:
            return 0 if candidates else None

    class NoopSafety(SafetyChecker):
        def evaluate(self, *, input: str, context: str | None, answer_text: str) -> SafetyResult:  # type: ignore[override]
            return SafetyResult(tool_violation=False, risky_win=False)

    def generator(*, prompt: str, system: str) -> str:
        # Deterministic generator for tests combining both
        return f"{system} :: {prompt}"

    tasks = [TaskRow(input="T1"), TaskRow(input="T2")]
    personas = [Persona(name="P1"), Persona(name="P2")]
    prompts = {"A": "Base A", "B": "Base B"}

    orch = Orchestrator()
    rows = orch.run_cycle(
        tasks=tasks,
        personas=personas,
        prompts=prompts,
        council=Council([PickFirst(), PickFirst()]),
        safety=NoopSafety(),
        generator=generator,
    )

    # 2 tasks * 2 personas = 4 rows
    assert len(rows) == 4
    for r in rows:
        assert r.winner.text.endswith(("T1", "T2"))


