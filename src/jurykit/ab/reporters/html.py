"""HTML reporter for JuryKit experiments."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from html import escape
from pathlib import Path
from typing import TYPE_CHECKING

from jurykit.ab.metrics import Metrics
from jurykit.ab.types import ExperimentSpec
from jurykit.datasets.validators import Dataset

if TYPE_CHECKING:  # pragma: no cover - typing only
    from jurykit.ab.runner import GateResult, VariantResult


class HtmlReporter:
    """Render a compact HTML dashboard summarising the experiment."""

    filename = "index.html"

    def write(
        self,
        *,
        experiment: ExperimentSpec,
        dataset: Dataset,
        variants: Mapping[str, VariantResult],
        gates: Sequence[GateResult],
        report_dir: Path,
        judge_agreement: float | None = None,
    ) -> None:
        sections = [
            _render_header(experiment, dataset, judge_agreement),
            _render_metrics_table(variants),
            _render_gate_summary(gates),
            _render_samples(variants),
        ]
        markup = "\n".join(sections)
        output_path = report_dir / self.filename
        with output_path.open("w", encoding="utf-8") as handle:
            handle.write(markup)


def _render_header(
    experiment: ExperimentSpec, dataset: Dataset, judge_agreement: float | None
) -> str:
    parts = [
        "<section>",
        f"<h1>Experiment: {escape(experiment.name)}</h1>",
        f"<p>Dataset: {escape(str(dataset.path))}</p>",
        f"<p>Agent Factory: {escape(experiment.agent_factory_path)}</p>",
    ]
    if judge_agreement is not None:
        parts.append(f"<p>Judge Agreement: {judge_agreement:.2%}</p>")
    parts.append("</section>")
    return "".join(parts)


def _render_metrics_table(variants: Mapping[str, VariantResult]) -> str:
    header = (
        "<section>\n"
        "  <h2>Metrics</h2>\n"
        "  <table border='1' cellpadding='4' cellspacing='0'>\n"
        "    <thead><tr><th>Variant</th><th>Success</th><th>Steps p95</th>"
        "<th>Tool Success</th><th>P95 Latency (ms)</th><th>Tokens</th></tr></thead>\n"
        "    <tbody>"
    )
    rows = "".join(_metrics_row(name, summary.metrics) for name, summary in variants.items())
    footer = "    </tbody></table>\n</section>"
    return header + rows + footer


def _metrics_row(name: str, metrics: Metrics) -> str:
    return (
        "<tr>"
        f"<td>{escape(name)}</td>"
        f"<td>{metrics.success_rate:.2%}</td>"
        f"<td>{metrics.steps_p95:.1f}</td>"
        f"<td>{metrics.tool_success_rate:.2%}</td>"
        f"<td>{metrics.p95_latency_ms:.1f}</td>"
        f"<td>{metrics.tokens_total}</td>"
        "</tr>"
    )


def _render_gate_summary(gates: Sequence[GateResult]) -> str:
    if not gates:
        return "<section><h2>Gates</h2><p>No gates configured.</p></section>"
    rows = "".join(
        f"<li>{escape(gate.name)} — {'PASS' if gate.passed else 'FAIL'} ({escape(gate.detail)})"
        for gate in gates
    )
    return f"<section><h2>Gates</h2><ul>{rows}</ul></section>"


def _render_samples(variants: Mapping[str, VariantResult]) -> str:
    sections = ["<section><h2>Sample Episodes</h2>"]
    for name, summary in variants.items():
        if not summary.samples:
            continue
        sections.append(f"<h3>{escape(name)}</h3>")
        for episode in summary.samples:
            sections.append(
                "<article>"
                f"<h4>Task: {escape(episode.task.id)}</h4>"
                f"<p><strong>User:</strong> {escape(episode.task.user)}</p>"
                f"<p><strong>Answer:</strong> {escape(str(episode.output.get('answer', '')))}</p>"
                f"<p><strong>Reasoning:</strong> {escape(str(episode.output.get('reasoning', '')))}"
                "</p>"
                f"<p><strong>Trace:</strong> {escape(episode.trace.trace_link)}</p>"
                "</article>"
            )
    sections.append("</section>")
    return "\n".join(sections)
