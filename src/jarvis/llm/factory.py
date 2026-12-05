"""Builds the right provider object from the config."""

from typing import Literal

from jarvis.config import LLMConfig
from jarvis.llm.base import LLMProvider
from jarvis.llm.ollama_provider import OllamaProvider

Role = Literal["default", "complex", "fallback"]
ROLES: tuple[Role, ...] = ("default", "complex", "fallback")


def create_provider(llm: LLMConfig, role: Role = "default") -> LLMProvider:
    """Look up which provider the role points to, and build it."""
    name = getattr(llm.roles, role)
    cfg = llm.providers[name]

    if cfg.type == "ollama":
        return OllamaProvider(
            name,
            cfg,
            temperature=llm.temperature,
            max_tokens=llm.max_tokens,
            timeout_seconds=llm.timeout_seconds,
        )
    raise NotImplementedError(
        f"Provider type '{cfg.type}' (provider '{name}') is not implemented yet"
    )
