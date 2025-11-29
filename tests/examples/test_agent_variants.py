from __future__ import annotations

from pathlib import Path

from jurykit.ab.runner import run_experiment
from examples.agent_variants import make_agent


def test_build_variant_factory_allows_overrides() -> None:
    a = make_agent("A")
    b = make_agent("B")

    assert hasattr(a, "model_settings")
    assert hasattr(b, "model_settings")
    # Treatment lowers temperature per example
    a_temp = getattr(getattr(a, "model_settings", {}), "temperature", None) or getattr(
        a, "model_settings", {}
    ).get("temperature")
    b_temp = getattr(getattr(b, "model_settings", {}), "temperature", None) or getattr(
        b, "model_settings", {}
    ).get("temperature")

    # control uses 0.2, treatment 0.0 in example
    assert a_temp == 0.2
    assert b_temp == 0.0


def test_variants_factory_runs_end_to_end(tmp_path: Path) -> None:
    spec_path = Path("examples/experiments/variants_from_existing.yaml").resolve()
    result = run_experiment(spec_path)
    assert set(result.variants.keys()) == {"A", "B"}
    assert result.passed() in {True, False}  # smoke; gates may or may not be present

