from __future__ import annotations

import json
from pathlib import Path

from jurykit.ab.runner import run_experiment


def test_report_json_includes_trace_links(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "out"

    _ = run_experiment(spec_path, report_dir)

    payload = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))

    assert "variants" in payload and payload["variants"], "variants missing in report.json"
    for name, summary in payload["variants"].items():
        samples = summary.get("sample_episodes", [])
        # We expect at least one sample episode per variant in the example experiment
        assert samples, f"no samples for variant {name}"
        for sample in samples:
            link = sample.get("trace_link", "")
            task_id = sample.get("task_id", "")
            assert link.startswith("trace://"), f"unexpected trace link format: {link!r}"
            assert task_id and task_id in link, "trace link should embed the task id"


def test_html_contains_trace_links(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/tool_behavior.yaml")
    report_dir = tmp_path / "out"

    _ = run_experiment(spec_path, report_dir)

    html = (report_dir / "index.html").read_text(encoding="utf-8")
    # At least one trace link is rendered in the samples section
    assert "trace://" in html


