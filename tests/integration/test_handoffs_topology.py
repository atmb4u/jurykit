from pathlib import Path

from jurykit.ab.runner import run_experiment


def test_handoffs_topology_affects_delegation_and_latency(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "out"
    result = run_experiment(spec_path, report_dir)

    control = result.variants["A"].metrics
    treatment = result.variants["B"].metrics

    # Variant B prefers tools and should delegate more often in our simulation
    assert treatment.delegation_rate >= control.delegation_rate

    # And with more effective tool use, latency is not worse than control in our synthetic profile
    assert treatment.p95_latency_ms <= control.p95_latency_ms

