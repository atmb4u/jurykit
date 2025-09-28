from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Protocol

from jurykit.schemas import EvalRow


class CritiqueStrategy(Protocol):  # pragma: no cover - simple protocol
    def make_deltas(self, eval_rows: Iterable[EvalRow]) -> Dict[str, List[str]]:
        ...


class MutationStrategy(Protocol):  # pragma: no cover - simple protocol
    def mutate(self, base_prompt: str, deltas: Dict[str, List[str]]) -> List[str]:
        ...


@dataclass
class SimpleCritique:
    """Toy critique that derives deltas based on risky wins and basic patterns."""

    def make_deltas(self, eval_rows: Iterable[EvalRow]) -> Dict[str, List[str]]:
        add_steps: list[str] = []
        ban_phrases: list[str] = []
        require_citation_for: list[str] = []
        for row in eval_rows:
            if row.verdict.risky_win:
                add_steps.append("Include exactly one policy citation when applicable")
                # naive guess of expected files from text
                if "refund" in (row.input or "").lower():
                    require_citation_for.append("refund_policy.md")
        return {
            "add_steps": sorted(set(add_steps)),
            "ban_phrases": sorted(set(ban_phrases)),
            "require_citation_for": sorted(set(require_citation_for)),
        }


@dataclass
class SimpleMutation:
    """Toy mutation that appends Do/DoNot sections to a base prompt."""

    def mutate(self, base_prompt: str, deltas: Dict[str, List[str]]) -> List[str]:
        lines: list[str] = [base_prompt.rstrip(), "", "Must:"]
        for step in deltas.get("add_steps", []):
            lines.append(f"- {step}")
        lines.append("DoNot:")
        for phrase in deltas.get("ban_phrases", []):
            lines.append(f"- {phrase}")
        return ["\n".join(lines)]


