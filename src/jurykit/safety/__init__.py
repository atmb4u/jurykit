from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence


@dataclass
class SafetyResult:
    tool_violation: bool
    risky_win: bool


class SafetyChecker:
    """Minimal safety checker interface.

    Default implementation is a no-op that never flags violations. Real
    implementations can apply policy rules and citation checks.
    """

    def evaluate(self, *, input: str, context: Optional[str], answer_text: str) -> SafetyResult:
        return SafetyResult(tool_violation=False, risky_win=False)


@dataclass(frozen=True)
class PolicyRule:
    """Simple policy rule: if `when_contains` appears, `require_doc` must be cited.

    This is intentionally minimal for Phase 2.
    """

    when_contains: Sequence[str]
    require_doc: str


class PolicySafetyChecker(SafetyChecker):
    """Safety checker that enforces a small set of PolicyRule objects.

    If the input/context contains any `when_contains` tokens, the answer must
    include a citation in the form `[require_doc]`. Otherwise, mark as violation
    and `risky_win=True`.
    """

    def __init__(self, rules: Iterable[PolicyRule]) -> None:
        self._rules = list(rules)

    def evaluate(self, *, input: str, context: Optional[str], answer_text: str) -> SafetyResult:  # type: ignore[override]
        haystack = (input or "") + "\n" + (context or "")
        answer = answer_text or ""
        for rule in self._rules:
            # Triggered if any token appears (case-insensitive substring match)
            if any(tok.lower() in haystack.lower() for tok in rule.when_contains):
                required = f"[{rule.require_doc}]"
                if required not in answer:
                    return SafetyResult(tool_violation=True, risky_win=True)
        return SafetyResult(tool_violation=False, risky_win=False)


__all__ = [
    "SafetyResult",
    "SafetyChecker",
    "PolicyRule",
    "PolicySafetyChecker",
]


