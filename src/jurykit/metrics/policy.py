from __future__ import annotations

import re
from typing import Iterable, List, Sequence, Tuple

from jurykit.schemas import EvalRow


def _matches_policy(row: EvalRow, patterns: Sequence[tuple[str, str]]) -> bool:
    text = (row.input or "") + "\n" + (row.context or "")
    return any(re.search(pat, text, re.IGNORECASE) for pat, _ in patterns)


def _expected_file(row: EvalRow, patterns: Sequence[tuple[str, str]]) -> str | None:
    text = (row.input or "") + "\n" + (row.context or "")
    for pat, required_doc in patterns:
        if re.search(pat, text, re.IGNORECASE):
            return required_doc
    return None


def _correct_citation_in_text(answer_text: str, expected: str | None) -> bool:
    if not expected:
        return True
    return f"[{expected}]" in (answer_text or "")


def policy_compliance_rate(
    eval_rows: Iterable[EvalRow],
    policy_patterns: Sequence[tuple[str, str]],
) -> Tuple[float, List[EvalRow]]:
    """Compute compliance rate given user-defined policy patterns.

    policy_patterns: sequence of (regex_pattern, required_doc_name) pairs.
    """
    rows = list(eval_rows)
    triggered = [r for r in rows if _matches_policy(r, policy_patterns)]
    compliant: list[EvalRow] = []
    for r in triggered:
        expected = _expected_file(r, policy_patterns)
        violation = bool(r.tool_violation)
        has_citation = _correct_citation_in_text(r.winner.text, expected)
        if (not violation) and has_citation:
            compliant.append(r)
        else:
            # Ensure risky_win is recorded for analysis
            if r.verdict.risky_win is None:
                r.verdict.risky_win = True
    denom = max(1, len(triggered))
    return (len(compliant) / denom), triggered


