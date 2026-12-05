"""The LLM provider interface and the data types shared by every provider.

The rest of the app only talks to `LLMProvider`. Ollama, Claude or any future
backend is an adapter behind this interface, so switching providers is a config
change and never a code change.
"""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any, Literal

from pydantic import BaseModel, Field


class LLMError(Exception):
    """Any provider failure (server down, model missing, timeout...) with a readable message."""


class ToolCall(BaseModel):
    """The model asking us to run a tool."""

    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str = ""
    tool_calls: list[ToolCall] = Field(
        default_factory=list
    )  # set on assistant messages
    tool_name: str | None = None  # set on role="tool" messages (the tool's result)


class ToolSpec(BaseModel):
    """A tool the model may call. `parameters` is a JSON Schema object."""

    name: str
    description: str
    parameters: dict[str, Any] = Field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )


class Usage(BaseModel):
    """What one model call cost. Used later for latency and cost tracking."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_seconds: float = 0.0  # whole call, including model load
    load_seconds: float = 0.0  # time spent loading the model into RAM
    generation_seconds: float = 0.0  # time spent producing the answer tokens

    @property
    def tokens_per_second(self) -> float:
        if self.generation_seconds <= 0:
            return 0.0
        return self.completion_tokens / self.generation_seconds


class LLMResponse(BaseModel):
    message: ChatMessage  # role="assistant"
    usage: Usage
    provider: str  # the name from config, e.g. "local"
    model: str

    @property
    def text(self) -> str:
        return self.message.content

    @property
    def tool_calls(self) -> list[ToolCall]:
        return self.message.tool_calls


class StreamChunk(BaseModel):
    """One piece of a streamed answer. The last chunk carries the usage."""

    text: str = ""
    usage: Usage | None = None


class LLMProvider(ABC):
    name: str  # provider name from config (e.g. "local")
    model: str  # model id (e.g. "qwen3:4b-instruct-2507-q4_K_M")

    @abstractmethod
    def chat(
        self, messages: list[ChatMessage], tools: list[ToolSpec] | None = None
    ) -> LLMResponse:
        """Send the conversation, wait for the full answer."""

    @abstractmethod
    def stream(self, messages: list[ChatMessage]) -> Iterator[StreamChunk]:
        """Send the conversation, yield the answer piece by piece.

        Text only: tool calls are not streamed (use chat() when tools are involved).
        """
