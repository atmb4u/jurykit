from pathlib import Path

from jurykit.ab.runner import run_experiment


def test_runner_executes_single_task(tmp_path: Path) -> None:
    dataset_path = tmp_path / "dataset.yaml"
    dataset_path.write_text(
        """
- id: crm-single
  user: "Which plan is acme.com on?"
  metadata:
    email: "ceo@acme.com"
  rules:
    json_schema: Answer
    contains:
      path: $.answer
      any_of: ["pro"]
    regex:
      path: $.reasoning
      pattern: "lookup"
        """
    ,
        encoding="utf-8",
    )

    spec_path = tmp_path / "spec.yaml"
    spec_path.write_text(
        f"""
experiment: smoke-test
dataset: {dataset_path.name}
agent_factory: examples.agent_factory:make_agent
runs: 1
variants:
  A:
    description: control
  B:
    description: treatment
judges:
  - type: rule
    checks:
      - kind: json_schema
report:
  formats: []
  samples: 1
        """
    ,
        encoding="utf-8",
    )

    result = run_experiment(spec_path)

    assert len(result.variants["A"].episodes) == 1
    assert result.variants["B"].metrics.success_rate >= result.variants["A"].metrics.success_rate
