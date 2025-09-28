"""Dataset validation utilities for JuryKit experiments."""
from __future__ import annotations

from collections.abc import Mapping, MutableMapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

from jurykit.ab.types import Task


class DatasetValidationError(RuntimeError):
    """Raised when a dataset YAML file fails validation."""


@dataclass(frozen=True)
class Dataset:
    """Wrapper around a validated sequence of tasks."""

    path: Path
    tasks: Sequence[Task]


_REQUIRED_RULE_KEYS = {"json_schema"}


def _coerce_task(entry: Mapping[str, Any], *, index: int) -> Task:
    try:
        task_id = str(entry["id"])
    except KeyError as exc:
        raise DatasetValidationError(f"Task at index {index} missing 'id'") from exc
    try:
        user = str(entry["user"])
    except KeyError as exc:
        raise DatasetValidationError(f"Task '{task_id}' missing 'user' field") from exc

    metadata = entry.get("metadata", {})
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, Mapping):
        raise DatasetValidationError(f"Task '{task_id}' metadata must be a mapping")

    rules = entry.get("rules")
    if not isinstance(rules, MutableMapping):
        raise DatasetValidationError(f"Task '{task_id}' rules must be a mapping")
    missing = _REQUIRED_RULE_KEYS - set(rules)
    if missing:
        raise DatasetValidationError(
            f"Task '{task_id}' missing required rule keys: {', '.join(sorted(missing))}"
        )

    return Task(
        id=task_id,
        user=user,
        metadata=dict(metadata),
        rules=dict(rules),
    )


def load_dataset(path: Path) -> Dataset:
    """Load and validate a dataset YAML file."""

    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)

    if not isinstance(payload, list):
        raise DatasetValidationError("Dataset must be a list of task entries")

    tasks: list[Task] = []
    seen_ids: set[str] = set()
    for index, entry in enumerate(payload):
        if not isinstance(entry, Mapping):
            raise DatasetValidationError(f"Task entry at index {index} must be a mapping")
        task = _coerce_task(entry, index=index)
        if task.id in seen_ids:
            raise DatasetValidationError(f"Duplicate task id '{task.id}' detected")
        seen_ids.add(task.id)
        tasks.append(task)

    return Dataset(path=path, tasks=tasks)
