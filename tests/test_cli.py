from pathlib import Path

import pytest

from jurykit import run_experiment
from jurykit.cli import main


@pytest.mark.integration
def test_cli_run_generates_reports(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "reports"

    exit_code = main(["run", "-e", str(spec_path), "--report", str(report_dir)])

    assert exit_code == 0
    assert (report_dir / "report.json").exists()
    assert (report_dir / "index.html").exists()


def test_run_experiment_direct(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "out"
    result = run_experiment(spec_path, report_dir)

    assert result.name == "ab-tool-loop-001"
    assert result.report_dir == report_dir.resolve()
    assert result.passed()
