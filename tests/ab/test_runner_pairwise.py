from pathlib import Path

from jurykit.ab.runner import run_experiment


def test_runner_records_pairwise_order_and_decision(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.yaml"
    spec_path.write_text(
        """
experiment: pairwise-smoke
dataset: examples/datasets/basic.yaml
agent_factory: examples.agent_factory:make_agent
runs: 1
seed: 7
variants:
  A:
    description: control
  B:
    description: treatment
judges:
  - type: rule
    checks:
      - kind: json_schema
  - type: llm
report:
  formats: []
        """,
        encoding="utf-8",
    )

    result = run_experiment(spec_path)

    # We should have pairwise records for at least one task
    assert result.pairwise, "Expected at least one pairwise record"
    rec = result.pairwise[0]
    # Slot mapping must contain both A and B and map to existing variants
    assert set(rec.slot_to_variant.keys()) == {"A", "B"}
    assert set(rec.slot_to_variant.values()).issubset(set(result.variants.keys()))
    # Winner must be in the allowed set
    assert rec.decision.winner in {"A", "B", "tie"}


