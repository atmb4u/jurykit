from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence

# Reuse the core policy engine to avoid duplicating logic
from jurykit.safety import PolicyRule as _CorePolicyRule
from jurykit.safety import PolicySafetyChecker as _CorePolicySafetyChecker
from jurykit.safety import SafetyResult


@dataclass(frozen=True)
class PolicyRule:
    """v1 adapter for policy rules.

    Accepts multiple trigger tokens and one-or-more required doc names.
    We adapt this to the core `PolicyRule` which expects a single `require_doc`.
    For now, we take the first required doc if multiple are provided.
    """

    when_contains: Sequence[str]
    require_docs: Sequence[str]

    # Back-compat with sketch: allow positional (triggers, [doc])
    def __init__(self, when_contains: Sequence[str], require_docs: Sequence[str]):  # type: ignore[no-redef]
        object.__setattr__(self, "when_contains", list(when_contains))
        object.__setattr__(self, "require_docs", list(require_docs))


class SafetyChecker:
    """v1 surface that wraps the core `PolicySafetyChecker`.

    Example:
        SafetyChecker([PolicyRule(["refund"], ["refund_policy.md"])])
    """

    def __init__(self, rules: Iterable[PolicyRule]) -> None:
        core_rules: list[_CorePolicyRule] = []
        for r in list(rules):
            # Map to single required doc (first one) for the core engine
            require_doc = (list(r.require_docs) or [""])[0]
            core_rules.append(_CorePolicyRule(when_contains=list(r.when_contains), require_doc=require_doc))
        self._core = _CorePolicySafetyChecker(core_rules)

    def evaluate(self, *, input: str, context: Optional[str], answer_text: str) -> SafetyResult:  # type: ignore[override]
        return self._core.evaluate(input=input, context=context, answer_text=answer_text)


