from pathlib import Path

import pytest

from jurykit.datasets.validators import DatasetValidationError, load_dataset


def test_duplicate_task_ids_raise(tmp_path: Path) -> None:
    dataset_path = tmp_path / "dataset.yaml"
    dataset_path.write_text(
        """
- id: duplicate
  user: "hello"
  rules:
    json_schema: Answer
- id: duplicate
  user: "again"
  rules:
    json_schema: Answer
        """
    ,
        encoding="utf-8",
    )

    with pytest.raises(DatasetValidationError):
        load_dataset(dataset_path)


def test_rules_required(tmp_path: Path) -> None:
    dataset_path = tmp_path / "dataset.yaml"
    dataset_path.write_text(
        """
- id: only
  user: "hello"
  rules:
    contains:
      path: $.answer
      any_of: ["ok"]
        """
    ,
        encoding="utf-8",
    )

    with pytest.raises(DatasetValidationError):
        load_dataset(dataset_path)
