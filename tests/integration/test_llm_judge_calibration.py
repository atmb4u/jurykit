from pathlib import Path

from jurykit.ab.runner import run_experiment


def test_llm_judge_calibration_with_labels(tmp_path: Path) -> None:
    # Use the existing example dataset; provide labels for two items
    labels = {
        # For acme.com, answers include 'pro' -> prefer the variant that produces that
        "crm-plan-acme": "A",  # winner with 'pro' when A-slot is mapped to the correct variant
        # For schedule/email tasks, neither contains 'pro'; tie is acceptable
        "schedule-onboarding": "tie",
    }

    spec_path = tmp_path / "spec.yaml"
    spec_path.write_text(
        f"""
experiment: judge-calibration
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
    labels: {labels}
metrics:
  collect: [success_rate]
report:
  formats: []
        """.replace("{labels}", str(labels)),
        encoding="utf-8",
    )

    result = run_experiment(spec_path)

    # Ensure judge agreement is computed and within [0,1]
    assert result.judge_agreement is not None
    assert 0.0 <= result.judge_agreement <= 1.0


