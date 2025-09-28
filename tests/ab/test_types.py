from pathlib import Path

import pytest

from jurykit.ab.types import ExperimentSpec, load_experiment_spec
from jurykit.datasets.validators import DatasetValidationError, load_dataset


def test_load_dataset_success() -> None:
    dataset = load_dataset(Path("examples/datasets/basic.yaml"))
    assert len(dataset.tasks) >= 4
    assert dataset.tasks[0].id.startswith("crm")


def test_load_dataset_missing_rules(tmp_path: Path) -> None:
    dataset_path = tmp_path / "broken.yaml"
    dataset_path.write_text(
        "- id: missing-rules\n  user: hi\n  metadata: {}\n",
        encoding="utf-8",
    )
    with pytest.raises(DatasetValidationError):
        load_dataset(dataset_path)


def test_load_experiment_spec(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.yaml"
    spec_path.write_text(
        """
experiment: example-spec
dataset: dataset.yaml
agent_factory: examples.agent_factory:make_agent
runs: 2
seed: 9
variants:
  A:
    description: control
  B:
    description: treatment
judges:
  - type: rule
    checks:
      - kind: json_schema
metrics:
  collect: [success_rate]
  gates:
    require_no_accuracy_drop: true
report:
  formats: [json]
  samples: 2
        """
    ,
        encoding="utf-8",
    )

    spec = load_experiment_spec(spec_path)

    assert isinstance(spec, ExperimentSpec)
    assert spec.name == "example-spec"
    assert spec.dataset_path.name == "dataset.yaml"
    assert "A" in spec.variants and "B" in spec.variants
    assert spec.metrics.gates.require_no_accuracy_drop is True
    assert spec.report.sample_count == 2
