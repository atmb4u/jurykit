from pathlib import Path

from jurykit.ab.runner import run_experiment


def test_example_experiment_passes_gates(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "out"
    result = run_experiment(spec_path, report_dir)

    control = result.variants["A"]
    treatment = result.variants["B"]

    assert treatment.metrics.success_rate >= control.metrics.success_rate
    assert treatment.metrics.tokens_total < control.metrics.tokens_total
    assert all(gate.passed for gate in result.gates)
    assert len(treatment.samples) == 4
    assert (report_dir / "report.json").exists()
    assert (report_dir / "index.html").exists()
