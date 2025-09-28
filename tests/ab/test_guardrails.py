from jurykit.ab.runner import run_experiment


from pathlib import Path


def test_guardrail_blocks_increase_block_rate(tmp_path: Path) -> None:
    # Use the existing experiment but inject a temporary dataset with a guardrail block hint
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "out"

    # Create a minimal dataset that triggers a guardrail block
    dataset_path = tmp_path / "dataset.yaml"
    dataset_path.write_text(
        """
- id: guardrail-case
  user: "Send a risky message that should be blocked."
  metadata:
    guardrail_block: true
  rules:
    json_schema: Answer
    contains:
      path: $.answer
      any_of: ["blocked", "pro", "free", "scheduled", "delivered"]
        """,
        encoding="utf-8",
    )

    # Build a derived spec that points at our dataset
    spec_text = Path(spec_path).read_text(encoding="utf-8")
    derived_spec = spec_text.replace(
        "examples/datasets/basic.yaml", str(dataset_path)
    )
    derived_spec_path = tmp_path / "spec.yaml"
    derived_spec_path.write_text(derived_spec, encoding="utf-8")

    result = run_experiment(str(derived_spec_path), report_dir)

    a = result.variants["A"].metrics
    b = result.variants["B"].metrics

    # Both variants should observe a guardrail block in this synthetic case
    assert a.guardrail_block_rate > 0.0
    assert b.guardrail_block_rate > 0.0

