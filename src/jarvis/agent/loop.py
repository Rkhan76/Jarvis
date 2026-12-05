"""The agent loop: model -> tool -> result -> model, until it answers in plain text.

    user text
       |
       v
    model.chat(history, tools) --- no tool calls ---> final answer
       |
       | tool calls
       v
    registry.run(call)  -> result text appended as a "tool" message
       |
       +--> back to the model (at most `max_steps` rounds)

The model writes the final sentence *after* it has seen the tool result, so it
reports what really happened ("I couldn't find VLC") and never promises ahead.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from jarvis.llm.base import ChatMessage, LLMProvider, ToolCall, Usage
from jarvis.tools import ToolRegistry

SYSTEM_PROMPT = (
    "You are Jarvis, a concise voice assistant running on the user's Windows laptop.\n"
    "- To act on the PC, call a tool. Never claim an action is done unless a tool result says so.\n"
    "- After the tool result arrives, reply in one short spoken sentence that says what you did, "
    'for example: "Opening VLC and playing Inception."\n'
    "- To play or watch a movie/video, call play_media with the title words. It finds and plays it.\n"
    "- If a tool returns an error, say plainly what went wrong. Do not invent results.\n"
    "- For questions that need no tool, just answer briefly."
)

MAX_STEPS_MESSAGE = "I couldn't finish that within the allowed number of steps."

# Called after every tool run: (call, result). Used for printing and, later, audit logs.
ToolObserver = Callable[[ToolCall, str], None]


@dataclass
class AgentResult:
    answer: str
    steps: int = 0  # model calls made
    tool_runs: list[tuple[ToolCall, str]] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)  # summed over all model calls
    hit_step_limit: bool = False


def _add(total: Usage, new: Usage) -> Usage:
    return Usage(
        prompt_tokens=total.prompt_tokens + new.prompt_tokens,
        completion_tokens=total.completion_tokens + new.completion_tokens,
        total_seconds=total.total_seconds + new.total_seconds,
        load_seconds=total.load_seconds + new.load_seconds,
        generation_seconds=total.generation_seconds + new.generation_seconds,
    )


def run_agent(
    provider: LLMProvider,
    registry: ToolRegistry,
    history: list[ChatMessage],
    *,
    max_steps: int,
    on_tool: ToolObserver | None = None,
) -> AgentResult:
    """Run one user turn. `history` must already end with the user's message.

    New assistant/tool messages are appended to `history`, so the next turn
    sees everything that happened. LLMError from the provider propagates.
    """
    result = AgentResult(answer="")
    specs = registry.specs()

    for _ in range(max_steps):
        response = provider.chat(history, specs)
        result.steps += 1
        result.usage = _add(result.usage, response.usage)
        history.append(response.message)

        if not response.tool_calls:
            result.answer = response.text
            return result

        for call in response.tool_calls:
            output = registry.run(call)
            result.tool_runs.append((call, output))
            if on_tool:
                on_tool(call, output)
            history.append(
                ChatMessage(role="tool", content=output, tool_name=call.name)
            )

    result.answer = MAX_STEPS_MESSAGE
    result.hit_step_limit = True
    history.append(ChatMessage(role="assistant", content=MAX_STEPS_MESSAGE))
    return result
