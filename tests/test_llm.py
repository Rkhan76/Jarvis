"""LLM provider tests. A fake Ollama client is used, so no server or model is needed."""

import httpx
import ollama
import pytest
from ollama import ChatResponse, Message
from typer.testing import CliRunner

from jarvis import cli
from jarvis.config import LLMConfig, ProviderConfig
from jarvis.llm import (
    ChatMessage,
    LLMError,
    StreamChunk,
    ToolSpec,
    Usage,
    create_provider,
)
from jarvis.llm.base import LLMProvider, LLMResponse
from jarvis.llm.ollama_provider import OllamaProvider

NS = 1_000_000_000


class FakeClient:
    """Stands in for ollama.Client. Records the call and returns canned responses."""

    def __init__(self, response=None, stream_parts=None, error=None):
        self.response = response
        self.stream_parts = stream_parts or []
        self.error = error
        self.calls: list[dict] = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        if kwargs.get("stream"):
            return iter(self.stream_parts)
        return self.response


def make_provider(client) -> OllamaProvider:
    cfg = ProviderConfig(type="ollama", model="m1", host="http://localhost:11434")
    return OllamaProvider(
        "local", cfg, temperature=0.3, max_tokens=64, timeout_seconds=5, client=client
    )


def reply(content="", tool_calls=None, **timing) -> ChatResponse:
    return ChatResponse(
        message=Message(role="assistant", content=content, tool_calls=tool_calls),
        done=True,
        **timing,
    )


# ---------------------------------------------------------------- chat()
def test_chat_maps_text_and_usage():
    resp = reply(
        "Hello!",
        prompt_eval_count=10,
        eval_count=20,
        total_duration=3 * NS,
        load_duration=1 * NS,
        eval_duration=2 * NS,
    )
    out = make_provider(FakeClient(resp)).chat([ChatMessage(role="user", content="hi")])

    assert out.text == "Hello!"
    assert out.provider == "local" and out.model == "m1"
    assert out.usage.prompt_tokens == 10
    assert out.usage.completion_tokens == 20
    assert out.usage.total_seconds == 3
    assert out.usage.load_seconds == 1
    assert out.usage.tokens_per_second == 10  # 20 tokens in 2 s


def test_chat_sends_model_options_and_messages():
    client = FakeClient(reply("ok"))
    make_provider(client).chat(
        [
            ChatMessage(role="system", content="be brief"),
            ChatMessage(role="user", content="hi"),
        ]
    )
    call = client.calls[0]
    assert call["model"] == "m1"
    assert call["options"] == {"temperature": 0.3, "num_predict": 64}
    assert call["messages"] == [
        {"role": "system", "content": "be brief"},
        {"role": "user", "content": "hi"},
    ]
    assert call["tools"] is None
    assert "think" not in call  # non-thinking model: never sent


def test_chat_converts_tool_specs_and_parses_tool_calls():
    tool_call = Message.ToolCall(
        function=Message.ToolCall.Function(name="open_app", arguments={"app": "vlc"})
    )
    client = FakeClient(reply("", tool_calls=[tool_call]))
    spec = ToolSpec(
        name="open_app",
        description="Open an app",
        parameters={"type": "object", "properties": {"app": {"type": "string"}}},
    )

    out = make_provider(client).chat(
        [ChatMessage(role="user", content="open vlc")], [spec]
    )

    assert client.calls[0]["tools"] == [
        {
            "type": "function",
            "function": {
                "name": "open_app",
                "description": "Open an app",
                "parameters": spec.parameters,
            },
        }
    ]
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].name == "open_app"
    assert out.tool_calls[0].arguments == {"app": "vlc"}


def test_tool_result_message_is_forwarded():
    client = FakeClient(reply("done"))
    make_provider(client).chat(
        [ChatMessage(role="tool", content="12:00", tool_name="get_time")]
    )
    assert client.calls[0]["messages"][0] == {
        "role": "tool",
        "content": "12:00",
        "tool_name": "get_time",
    }


# ---------------------------------------------------------------- stream()
def test_stream_yields_text_then_usage_on_last_chunk():
    parts = [
        ChatResponse(message=Message(role="assistant", content="Hel"), done=False),
        ChatResponse(message=Message(role="assistant", content="lo"), done=False),
        ChatResponse(
            message=Message(role="assistant", content=""),
            done=True,
            eval_count=5,
            eval_duration=1 * NS,
            total_duration=2 * NS,
        ),
    ]
    chunks = list(
        make_provider(FakeClient(stream_parts=parts)).stream(
            [ChatMessage(role="user", content="hi")]
        )
    )

    assert "".join(c.text for c in chunks) == "Hello"
    assert [c.usage is None for c in chunks] == [True, True, False]
    assert chunks[-1].usage.completion_tokens == 5


# ---------------------------------------------------------------- errors
def test_connection_error_gives_helpful_message():
    p = make_provider(FakeClient(error=ConnectionError("refused")))
    with pytest.raises(LLMError, match="Cannot reach Ollama"):
        p.chat([ChatMessage(role="user", content="hi")])


def test_missing_model_tells_you_how_to_pull_it():
    p = make_provider(FakeClient(error=ollama.ResponseError("not found", 404)))
    with pytest.raises(LLMError, match="ollama pull m1"):
        p.chat([ChatMessage(role="user", content="hi")])


def test_errors_are_translated_while_streaming_too():
    p = make_provider(FakeClient(error=ConnectionError("refused")))
    with pytest.raises(LLMError, match="Cannot reach Ollama"):
        list(p.stream([ChatMessage(role="user", content="hi")]))


# ---------------------------------------------------------------- factory
def llm_config(**overrides) -> LLMConfig:
    data = {
        "providers": {
            "local": {
                "type": "ollama",
                "model": "m1",
                "host": "http://localhost:11434",
            },
            "claude": {"type": "anthropic", "model": "claude-x"},
        },
        "roles": {"default": "local", "complex": "claude", "fallback": "claude"},
    }
    data.update(overrides)
    return LLMConfig.model_validate(data)


def test_factory_builds_ollama_for_default_role():
    p = create_provider(llm_config(), "default")
    assert isinstance(p, OllamaProvider)
    assert p.name == "local" and p.model == "m1"


def test_factory_anthropic_not_implemented_yet():
    with pytest.raises(NotImplementedError, match="anthropic"):
        create_provider(llm_config(), "complex")


# ---------------------------------------------------------------- CLI
class FakeProvider(LLMProvider):
    name, model = "fake", "fake-model"

    def chat(self, messages, tools=None):
        return LLMResponse(
            message=ChatMessage(role="assistant", content="pong"),
            usage=Usage(completion_tokens=1, generation_seconds=1),
            provider=self.name,
            model=self.model,
        )

    def stream(self, messages):
        yield StreamChunk(text="po")
        yield StreamChunk(
            text="ng", usage=Usage(completion_tokens=2, generation_seconds=1)
        )


def test_cli_info_lists_providers_and_roles():
    result = CliRunner().invoke(cli.app, ["info"])
    assert result.exit_code == 0
    assert "Providers" in result.output and "Roles" in result.output


def test_cli_chat_streams_answer(monkeypatch):
    monkeypatch.setattr(cli, "create_provider", lambda llm, role: FakeProvider())
    result = CliRunner().invoke(cli.app, ["chat"], input="ping\n/quit\n")
    assert result.exit_code == 0
    assert "pong" in result.output
    assert "tok/s" in result.output


def test_cli_chat_no_stream(monkeypatch):
    monkeypatch.setattr(cli, "create_provider", lambda llm, role: FakeProvider())
    result = CliRunner().invoke(cli.app, ["chat", "--no-stream"], input="ping\n/quit\n")
    assert result.exit_code == 0
    assert "pong" in result.output


def test_cli_rejects_unknown_role():
    result = CliRunner().invoke(cli.app, ["chat", "--role", "nonsense"])
    assert result.exit_code != 0


def test_httpx_is_available_for_ollama_client():
    # ollama's client builds on httpx; guards against a broken environment
    assert httpx.__version__
