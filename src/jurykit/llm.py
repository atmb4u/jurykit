"""LLM adapter interface and a deterministic MockLLM for tests.

Usage in tests:
    from jurykit.llm import LLMAdapter, MockLLM
    mock = MockLLM(seed=123)
    adapter = LLMAdapter(llm=mock)
    out = adapter.generate("Hello")

The mock is deterministic across calls for the same seed and input.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Any, Mapping, Optional


class BaseLLM:
    """Simple protocol for LLMs used by the adapter."""

    def generate(self, prompt: str, system: Optional[str] = None) -> str:  # pragma: no cover - interface
        raise NotImplementedError


class MockLLM(BaseLLM):
    """Deterministic mock LLM for tests and offline demos.

    It combines a fixed RNG seeded by the provided seed and a stable hash of
    the input to produce consistent pseudo-text.
    """

    def __init__(self, seed: int = 0) -> None:
        self._seed = int(seed)

    @staticmethod
    def _stable_hash(text: str) -> int:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        # Use 16 hex digits for a stable 64-bit int
        return int(digest[:16], 16)

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        base = f"{system or ''}\n{prompt}"
        rnd = random.Random(self._seed ^ self._stable_hash(base))
        # Build a short deterministic pseudo-sentence
        words = [
            "alpha",
            "bravo",
            "charlie",
            "delta",
            "echo",
            "foxtrot",
            "golf",
            "hotel",
            "india",
            "juliet",
            "kilo",
            "lima",
            "mike",
            "november",
            "oscar",
            "papa",
            "quebec",
            "romeo",
            "sierra",
            "tango",
            "uniform",
            "victor",
            "whiskey",
            "xray",
            "yankee",
            "zulu",
        ]
        picked = [rnd.choice(words) for _ in range(8)]
        return " ".join(picked)


class LiteLLM(BaseLLM):
    """LiteLLM-backed implementation to support many providers via a single API.

    This class uses `litellm.completion` with chat-style messages so that the
    optional `system` string is applied as a system prompt, and the `prompt`
    string is sent as the user message. Provider selection is driven entirely
    by the `model` string and environment variables expected by LiteLLM
    (e.g., `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc.).

    Minimal example:

        adapter = LLMAdapter(
            llm=LiteLLM(model="gpt-4o-mini", temperature=0.2),
        )
        text = adapter.generate("Say hi", system="You are helpful")

    The constructor accepts a small set of common parameters and arbitrary
    provider-specific keyword arguments, which will be forwarded to LiteLLM.
    """

    def __init__(
        self,
        *,
        model: str,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        extra_args: Optional[Mapping[str, object]] = None,
    ) -> None:
        self._model = model
        self._temperature = float(temperature)
        self._max_tokens = int(max_tokens) if max_tokens is not None else None
        # Store as a plain dict for safe expansion while keeping types strict
        self._extra_args: dict[str, object] = dict(extra_args or {})

    def generate(self, prompt: str, system: Optional[str] = None) -> str:  # type: ignore[override]
        try:
            # Local import to avoid hard dependency at import-time
            from litellm import completion  # type: ignore
        except Exception as exc:  # pragma: no cover - exercised in environments without litellm
            raise RuntimeError(
                "LiteLLM is not installed. Install with `uv pip install -e .[llms]` or add `litellm` to your environment."
            ) from exc

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        kwargs: dict[str, object] = {
            "model": self._model,
            "messages": messages,
            "temperature": self._temperature,
        }
        if self._max_tokens is not None:
            kwargs["max_tokens"] = self._max_tokens
        if self._extra_args:
            kwargs.update(self._extra_args)

        response: Any = completion(**kwargs)

        # Robustly extract text across providers / response shapes
        try:
            choice0: Any = response.choices[0]
            msg: Any = getattr(choice0, "message", None)
            if isinstance(msg, dict):
                content = msg.get("content", "")
                return str(content)
            if msg is not None:
                content = getattr(msg, "content", None)
                if isinstance(content, str):
                    return content
                return str(msg)
            text = getattr(choice0, "text", None)
            if isinstance(text, str):
                return text
        except Exception:
            # Fall through to generic stringify below
            pass
        return str(response)

@dataclass
class LLMAdapter:
    """Tiny adapter surface expected by the library.

    Public method:
        generate(prompt: str, system: Optional[str] = None) -> str
    """

    llm: BaseLLM

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        return self.llm.generate(prompt=prompt, system=system)



# ---- Candidate generation helpers (Phase 2) ----

def _build_system_goal(goal: Optional[str], persona_name: Optional[str]) -> str:
    parts: list[str] = []
    if goal:
        parts.append(f"Goal: {goal}")
    if persona_name:
        parts.append(f"Persona: {persona_name}")
    return "\n".join(parts) if parts else ""


def generate_candidates(*, input: str, goal: str, adapter: LLMAdapter, num: int = 2) -> list[str]:
    """Generate N candidate responses deterministically from input and goal.

    Distinctness is achieved by appending an index hint to the prompt; with
    `MockLLM`, this yields deterministic variety across candidates.
    """
    system = _build_system_goal(goal=goal, persona_name=None)
    results: list[str] = []
    for i in range(int(max(1, num))):
        hint = f"\nVariant: {i+1}"
        text = adapter.generate(prompt=f"{input}{hint}", system=system)
        results.append(text)
    return results


def generate_candidates_from_spec(*, task, spec, adapter: LLMAdapter, num: int = 2) -> list[str]:  # type: ignore[override]
    """Generate candidates using `TaskRow` and `TaskSpec` (instructions+persona)."""
    # Local import to avoid a runtime dependency at import-time
    try:  # pragma: no cover - import is trivial and exercised by tests
        from jurykit.schemas import TaskRow, TaskSpec  # type: ignore
    except Exception:  # pragma: no cover
        TaskRow = object  # type: ignore
        TaskSpec = object  # type: ignore

    _ = TaskRow, TaskSpec  # satisfy linters without hard dependency

    persona_name = getattr(getattr(spec, "persona", None), "name", None)
    goal = getattr(spec, "instructions", "")
    system = _build_system_goal(goal=goal, persona_name=persona_name)
    input_text = getattr(task, "input", "")

    results: list[str] = []
    for i in range(int(max(1, num))):
        hint = f"\nVariant: {i+1} — {persona_name or 'Generic'}"
        text = adapter.generate(prompt=f"{input_text}{hint}", system=system)
        results.append(text)
    return results

