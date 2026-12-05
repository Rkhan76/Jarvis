"""Tool definitions and the registry that runs them.

A `Tool` is a plain Python function plus a JSON Schema describing its arguments.
The model only ever sees the `ToolSpec` (name, description, schema). When it asks
for a tool, the registry validates the call, runs it, and always returns a string
(errors included) so the agent loop can hand the result straight back to the model.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from jarvis.llm.base import ToolCall, ToolSpec


class ToolError(Exception):
    """A tool failed in a way the model should hear about (bad app name, file missing...)."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    func: Callable[..., str]
    parameters: dict[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )

    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.name, description=self.description, parameters=self.parameters
        )


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool

    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[ToolSpec]:
        return [t.spec() for t in self._tools.values()]

    def run(self, call: ToolCall) -> str:
        """Run a tool call. Never raises: failures come back as text for the model."""
        tool = self._tools.get(call.name)
        if tool is None:
            return f"Error: unknown tool '{call.name}'. Available: {', '.join(self._tools)}"

        required = tool.parameters.get("required", [])
        missing = [name for name in required if name not in call.arguments]
        if missing:
            return f"Error: missing argument(s) for {call.name}: {', '.join(missing)}"

        allowed = set(tool.parameters.get("properties", {}))
        unexpected = set(call.arguments) - allowed
        if unexpected:
            return f"Error: unexpected argument(s) for {call.name}: {', '.join(sorted(unexpected))}"

        try:
            return tool.func(**call.arguments)
        except ToolError as e:
            return f"Error: {e}"
        except Exception as e:  # noqa: BLE001 - a tool bug must not kill the agent loop
            return f"Error: {call.name} failed ({type(e).__name__}: {e})"
