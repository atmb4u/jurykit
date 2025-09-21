from __future__ import annotations

from typing import Any, Callable

# OpenAI Agents SDK
from agents import Agent as OAAgent  # type: ignore
from agents import Runner as OARunner  # type: ignore
try:  # tools are optional
    from agents import function_tool as oa_function_tool  # type: ignore
except Exception:  # pragma: no cover
    oa_function_tool = None  # type: ignore


class Agent:
    """OpenAI Agents SDK-backed Agent.

    Initialize with instructions and optional model and tools.
    """

    def __init__(
        self,
        instructions: str,
        model: str | None = None,
        tools: dict[str, Callable[..., Any]] | None = None,
    ) -> None:
        tool_decorators: list[Any] = []
        if tools and oa_function_tool is not None:
            for _name, fn in tools.items():
                tool_decorators.append(oa_function_tool(fn))
        self._agent = OAAgent(
            name="Jurykit Agent",
            instructions=instructions,
            model=model,
            tools=tool_decorators or None,
        )

    def respond(self, prompt: str) -> str:
        result = OARunner.run_sync(self._agent, prompt)
        text = getattr(result, "final_output", None)
        if isinstance(text, str):
            return text
        text = getattr(result, "text", None) or getattr(result, "content", None)
        return str(text) if text is not None else ""
