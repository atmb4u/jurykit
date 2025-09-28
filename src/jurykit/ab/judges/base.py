"""Abstract Judge interfaces used by JuryKit."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass

from jurykit.ab.types import Task


@dataclass(frozen=True)
class JudgeCheckResult:
    """Outcome of a single judge check."""

    kind: str
    passed: bool
    detail: str = ""


@dataclass(frozen=True)
class JudgeResult:
    """Aggregate result for all checks performed by a judge."""

    passed: bool
    checks: tuple[JudgeCheckResult, ...]


class Judge(ABC):
    """Base class for experiment judges."""

    @abstractmethod
    def evaluate(self, task: Task, output: Mapping[str, object]) -> JudgeResult:
        """Evaluate an agent output for a given task."""

        raise NotImplementedError
