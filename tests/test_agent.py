"""Agent loop tests with a scripted fake provider: no model, no real apps."""

from jarvis.agent import run_agent
from jarvis.llm import ChatMessage, ToolCall, Usage
from jarvis.llm.base import LLMProvider, LLMResponse
from jarvis.tools import Tool, ToolRegistry


class ScriptedProvider(LLMProvider):
    """Returns the queued assistant messages one by one and records what it saw."""

    name, model = "fake", "fake-model"

    def __init__(self, replies: list[ChatMessage]):
        self.replies = list(replies)
        self.seen: list[list[ChatMessage]] = []

    def chat(self, messages, tools=None):
        self.seen.append(list(messages))
        return LLMResponse(
            message=self.replies.pop(0),
            usage=Usage(prompt_tokens=10, completion_tokens=5, total_seconds=1),
            provider=self.name,
            model=self.model,
        )

    def stream(self, messages):
        raise NotImplementedError


def assistant(text="", *calls: ToolCall) -> ChatMessage:
    return ChatMessage(role="assistant", content=text, tool_calls=list(calls))


def registry_with(func) -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(
        Tool(
            name="open_app",
            description="d",
            func=func,
            parameters={
                "type": "object",
                "properties": {"app": {"type": "string"}},
                "required": ["app"],
            },
        )
    )
    return reg


def start() -> list[ChatMessage]:
    return [ChatMessage(role="user", content="open vlc")]


def test_plain_answer_needs_one_model_call():
    provider = ScriptedProvider([assistant("Hello!")])
    result = run_agent(provider, ToolRegistry(), start(), max_steps=4)
    assert result.answer == "Hello!"
    assert result.steps == 1 and result.tool_runs == []


def test_tool_result_goes_back_to_model_before_final_answer():
    provider = ScriptedProvider(
        [
            assistant("", ToolCall(name="open_app", arguments={"app": "vlc"})),
            assistant("Opening VLC."),
        ]
    )
    history = start()
    result = run_agent(
        provider, registry_with(lambda app: f"Opened {app}"), history, max_steps=4
    )

    assert result.answer == "Opening VLC."
    assert result.steps == 2
    assert result.usage.completion_tokens == 10  # summed over both calls
    # the second model call saw the tool result
    last_seen = provider.seen[1][-1]
    assert last_seen.role == "tool" and last_seen.content == "Opened vlc"
    # history keeps the whole turn: user, assistant(tool call), tool, assistant
    assert [m.role for m in history] == ["user", "assistant", "tool", "assistant"]


def test_tool_failure_is_reported_to_model_not_raised():
    def broken(app):
        raise RuntimeError("boom")

    provider = ScriptedProvider(
        [
            assistant("", ToolCall(name="open_app", arguments={"app": "vlc"})),
            assistant("Sorry, that failed."),
        ]
    )
    result = run_agent(provider, registry_with(broken), start(), max_steps=4)
    assert result.answer == "Sorry, that failed."
    assert "failed" in provider.seen[1][-1].content


def test_observer_sees_each_tool_run():
    provider = ScriptedProvider(
        [
            assistant("", ToolCall(name="open_app", arguments={"app": "vlc"})),
            assistant("done"),
        ]
    )
    seen = []
    run_agent(
        provider,
        registry_with(lambda app: "ok"),
        start(),
        max_steps=4,
        on_tool=lambda call, out: seen.append((call.name, out)),
    )
    assert seen == [("open_app", "ok")]


def test_step_limit_stops_a_looping_model():
    loop = assistant("", ToolCall(name="open_app", arguments={"app": "vlc"}))
    provider = ScriptedProvider([loop] * 5)
    result = run_agent(provider, registry_with(lambda app: "ok"), start(), max_steps=3)
    assert result.hit_step_limit
    assert result.steps == 3
