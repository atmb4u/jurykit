from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple
import importlib


class Agent:
    """Lazy wrapper around the OpenAI Agents SDK-backed Agent.

    This avoids importing optional heavy dependencies at module import time,
    which keeps tests and environments without the SDK working. The real agent
    is only imported and constructed when `respond()` is called.
    """

    def __init__(
        self,
        instructions: str,
        model: Optional[str] = None,
        tools: Optional[Dict[str, Callable[..., Any]]] = None,
    ) -> None:
        self._init_args: Tuple[str, Optional[str], Optional[Dict[str, Callable[..., Any]]]] = (
            instructions,
            model,
            tools,
        )
        self._real: Any = None

    def _ensure_real(self) -> None:
        if self._real is not None:
            return
        try:
            module = importlib.import_module("jurykit.agent.base")
            RealAgent = getattr(module, "Agent")
            self._real = RealAgent(*self._init_args)
        except Exception:
            # Keep a None real agent to allow import in environments without the SDK
            self._real = None

    def respond(self, prompt: str) -> str:
        self._ensure_real()
        if self._real is None:
            # Graceful no-op when SDK is unavailable
            return ""
        return self._real.respond(prompt)


__all__ = ["Agent"]
