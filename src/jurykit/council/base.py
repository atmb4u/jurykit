from __future__ import annotations

from collections import Counter
from typing import List, Optional

from jurykit.schemas import Verdict


class Judge:
    """Abstract judge interface for scoring candidate outputs.

    Implementors should override `score(candidates)` and return the index of the
    chosen candidate or `None` to abstain.
    """

    def score(self, candidates: List[str]) -> Optional[int]:  # pragma: no cover - interface
        raise NotImplementedError


class Council:
    """Aggregates multiple `Judge`s to reach a verdict.

    Decision rule (minimal v1):
      - Each judge returns an index; abstentions are ignored.
      - Winner is the index with the highest vote count (ties broken by the
        smallest index to keep behavior deterministic).
      - Confidence is majority fraction: votes_for_winner / total_votes.
    """

    def __init__(self, judges: List[Judge]) -> None:
        self._judges = judges

    def decide(self, candidates: List[str]) -> Verdict:
        votes: list[int] = []
        for judge in self._judges:
            pick = judge.score(candidates)
            if isinstance(pick, int):
                votes.append(pick)

        if not votes:
            # Default to index 0 with zero confidence if all abstain
            return Verdict(winner=0, confidence=0.0)

        counts = Counter(votes)
        # Determine winner with deterministic tie-breaker (lowest index)
        max_votes = max(counts.values())
        winners = sorted([idx for idx, c in counts.items() if c == max_votes])
        winner = winners[0]
        confidence = max_votes / len(votes)
        return Verdict(winner=winner, confidence=confidence)

    def rejudge_sample(self, *args, **kwargs):  # pragma: no cover - stub for API shape
        """Optional API for rejudging a sample; intentionally a stub in v0.1."""
        return None


