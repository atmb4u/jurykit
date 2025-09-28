"""Rule-based judge implementation."""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from jurykit.ab.judges.base import Judge, JudgeCheckResult, JudgeResult
from jurykit.ab.types import Task

_JSON_SCHEMA_REQUIRED_KEYS = {
    "Answer": ("answer", "reasoning"),
}


def _resolve_path(payload: Mapping[str, object], path: str) -> object:
    if not path.startswith("$."):
        raise ValueError(f"Unsupported JSON path: {path!r}")
    target: object = payload
    for part in path[2:].split("."):
        if isinstance(target, Mapping):
            target = target.get(part)
        else:
            return None
    return target


@dataclass(frozen=True)
class _ContainsRule:
    path: str
    any_of: Sequence[str]


@dataclass(frozen=True)
class _RegexRule:
    path: str
    pattern: re.Pattern[str]


class RuleJudge(Judge):
    """Evaluate agent output against simple rule-based checks."""

    def __init__(self, config: Mapping[str, object]):
        self.schema_name = str(config.get("json_schema")) if "json_schema" in config else None
        self.contains_rule = self._parse_contains(config.get("contains"))
        self.regex_rule = self._parse_regex(config.get("regex"))

    @staticmethod
    def _parse_contains(raw: object) -> _ContainsRule | None:
        if raw is None:
            return None
        if not isinstance(raw, Mapping):
            raise ValueError("contains rule must be a mapping")
        path = raw.get("path")
        if not isinstance(path, str):
            raise ValueError("contains.path must be a string")
        any_of = raw.get("any_of")
        if not isinstance(any_of, Iterable):
            raise ValueError("contains.any_of must be a sequence")
        values = [str(item) for item in any_of]
        if not values:
            raise ValueError("contains.any_of cannot be empty")
        return _ContainsRule(path=path, any_of=tuple(values))

    @staticmethod
    def _parse_regex(raw: object) -> _RegexRule | None:
        if raw is None:
            return None
        if not isinstance(raw, Mapping):
            raise ValueError("regex rule must be a mapping")
        path = raw.get("path")
        pattern = raw.get("pattern")
        if not isinstance(path, str) or not isinstance(pattern, str):
            raise ValueError("regex.path and regex.pattern must be strings")
        return _RegexRule(path=path, pattern=re.compile(pattern))

    def evaluate(self, task: Task, output: Mapping[str, object]) -> JudgeResult:
        checks: list[JudgeCheckResult] = []

        checks.append(self._check_json_schema(output))
        if self.contains_rule is not None:
            checks.append(self._check_contains(output, self.contains_rule))
        if self.regex_rule is not None:
            checks.append(self._check_regex(output, self.regex_rule))

        passed = all(check.passed for check in checks)
        return JudgeResult(passed=passed, checks=tuple(checks))

    def _check_json_schema(self, output: Mapping[str, object]) -> JudgeCheckResult:
        if not isinstance(output, Mapping):
            return JudgeCheckResult(
                kind="json_schema",
                passed=False,
                detail="output is not a mapping",
            )
        key = self.schema_name or ""
        required_keys = _JSON_SCHEMA_REQUIRED_KEYS.get(key, ("answer", "reasoning"))
        missing = [key for key in required_keys if key not in output]
        if missing:
            return JudgeCheckResult(
                kind="json_schema",
                passed=False,
                detail=f"missing keys: {', '.join(missing)}",
            )
        return JudgeCheckResult(kind="json_schema", passed=True, detail="validated")

    def _check_contains(
        self, output: Mapping[str, object], rule: _ContainsRule
    ) -> JudgeCheckResult:
        value = _resolve_path(output, rule.path)
        if not isinstance(value, str):
            return JudgeCheckResult(
                kind="contains",
                passed=False,
                detail=f"path {rule.path} did not resolve to a string",
            )
        passed = any(needle in value for needle in rule.any_of)
        detail = (
            f"found one of {rule.any_of}"
            if passed
            else f"value {value!r} missing expected substrings"
        )
        return JudgeCheckResult(kind="contains", passed=passed, detail=detail)

    def _check_regex(self, output: Mapping[str, object], rule: _RegexRule) -> JudgeCheckResult:
        value = _resolve_path(output, rule.path)
        text = value if isinstance(value, str) else None
        if text is None:
            return JudgeCheckResult(
                kind="regex",
                passed=False,
                detail=f"path {rule.path} did not resolve to text",
            )
        match = bool(rule.pattern.search(text))
        detail = "pattern matched" if match else f"pattern {rule.pattern.pattern!r} not found"
        return JudgeCheckResult(kind="regex", passed=match, detail=detail)
