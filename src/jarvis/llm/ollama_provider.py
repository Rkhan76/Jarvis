"""Provider adapter for a local Ollama server."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import ollama

from jarvis.config import ProviderConfig
from jarvis.llm.base import (
    ChatMessage,
    LLMError,
    LLMProvider,
    LLMResponse,
    StreamChunk,
    ToolCall,
    ToolSpec,
    Usage,
)

NS = 1e9  # Ollama reports durations in nanoseconds


def _to_ollama_message(m: ChatMessage) -> dict[str, Any]:
    out: dict[str, Any] = {"role": m.role, "content": m.content}
    if m.tool_calls:
        out["tool_calls"] = [
            {"function": {"name": tc.name, "arguments": tc.arguments}}
            for tc in m.tool_calls
        ]
    if m.tool_name:
        out["tool_name"] = m.tool_name
    return out


def _to_ollama_tool(t: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": t.name,
            "description": t.description,
            "parameters": t.parameters,
        },
    }


def _usage(resp: Any) -> Usage:
    return Usage(
        prompt_tokens=resp.prompt_eval_count or 0,
        completion_tokens=resp.eval_count or 0,
        total_seconds=(resp.total_duration or 0) / NS,
        load_seconds=(resp.load_duration or 0) / NS,
        generation_seconds=(resp.eval_duration or 0) / NS,
    )


class OllamaProvider(LLMProvider):
    def __init__(
        self,
        name: str,
        config: ProviderConfig,
        *,
        temperature: float,
        max_tokens: int,
        timeout_seconds: float,
        client: Any = None,  # injectable so tests do not need a real server
    ) -> None:
        self.name = name
        self.model = config.model
        self._host = config.host
        self._client = client or ollama.Client(
            host=config.host, timeout=timeout_seconds
        )
        # `think` is deliberately not sent: we use a non-thinking model (see README)
        self._options = {"temperature": temperature, "num_predict": max_tokens}

    @contextmanager
    def _translate_errors(self) -> Iterator[None]:
        """Turn Ollama / network errors into one readable LLMError."""
        try:
            yield
        except ConnectionError as e:
            raise LLMError(
                f"Cannot reach Ollama at {self._host}. Is it running? "
                f"(start the Ollama app, or run `ollama serve`)"
            ) from e
        except ollama.ResponseError as e:
            if e.status_code == 404:
                raise LLMError(
                    f"Model '{self.model}' is not installed. Run: ollama pull {self.model}"
                ) from e
            raise LLMError(f"Ollama error: {e}") from e

    def chat(
        self, messages: list[ChatMessage], tools: list[ToolSpec] | None = None
    ) -> LLMResponse:
        with self._translate_errors():
            resp = self._client.chat(
                model=self.model,
                messages=[_to_ollama_message(m) for m in messages],
                tools=[_to_ollama_tool(t) for t in tools] if tools else None,
                options=self._options,
            )
        msg = resp.message
        return LLMResponse(
            message=ChatMessage(
                role="assistant",
                content=msg.content or "",
                tool_calls=[
                    ToolCall(
                        name=tc.function.name, arguments=dict(tc.function.arguments)
                    )
                    for tc in (msg.tool_calls or [])
                ],
            ),
            usage=_usage(resp),
            provider=self.name,
            model=self.model,
        )

    def stream(self, messages: list[ChatMessage]) -> Iterator[StreamChunk]:
        with self._translate_errors():
            for part in self._client.chat(
                model=self.model,
                messages=[_to_ollama_message(m) for m in messages],
                options=self._options,
                stream=True,
            ):
                text = part.message.content or ""
                # Only the final part (done=True) carries the timing / token counts
                yield StreamChunk(text=text, usage=_usage(part) if part.done else None)
