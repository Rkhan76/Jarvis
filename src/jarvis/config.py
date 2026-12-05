"""Config loader: reads config/config.yaml and returns a typed, validated Settings object.

Flow:
    YAML file  --yaml.safe_load-->  dict  --pydantic-->  Settings (typed + validated)

Benefit: a bad config (typo, unknown provider name) is caught at startup
instead of crashing somewhere random at runtime.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

# src/jarvis/config.py -> parents[0]=jarvis, [1]=src, [2]=project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"


class StrictModel(BaseModel):
    """Base class for all config models.

    extra="forbid": an unknown key in the YAML (e.g. the typo `temprature`)
    raises an error instead of being silently ignored.
    """

    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- app
class AppConfig(StrictModel):
    name: str = "Jarvis"
    data_dir: str = "data"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


# ---------------------------------------------------------------- llm
class ProviderConfig(StrictModel):
    """One available model, e.g. `local` (Ollama) or `claude` (Anthropic)."""

    type: Literal["ollama", "anthropic"]
    model: str
    host: str | None = None  # required for ollama only


class Roles(StrictModel):
    """Which provider handles which kind of work. Values are keys of `providers`."""

    default: str
    complex: str
    fallback: str


class LLMConfig(StrictModel):
    providers: dict[str, ProviderConfig]
    roles: Roles
    allow_remote: bool = True
    escalate_after_failures: int = Field(default=2, ge=1)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=1024, gt=0)
    timeout_seconds: int = Field(default=120, gt=0)

    @model_validator(mode="after")
    def _check_cross_references(self) -> "LLMConfig":
        # 1) Every role must point to an existing provider
        for role, name in self.roles.model_dump().items():
            if name not in self.providers:
                raise ValueError(
                    f"roles.{role} is '{name}', but no such provider exists "
                    f"(available: {sorted(self.providers)})"
                )

        # 2) Ollama providers need a host
        for name, p in self.providers.items():
            if p.type == "ollama" and not p.host:
                raise ValueError(f"provider '{name}' (ollama) requires a host")

        # 3) With allow_remote=false, no role may point to a remote provider
        if not self.allow_remote:
            for role, name in self.roles.model_dump().items():
                if self.providers[name].type != "ollama":
                    raise ValueError(
                        f"allow_remote is false, but roles.{role} points to "
                        f"remote provider '{name}'"
                    )
        return self


# ---------------------------------------------------------------- agent / router
class AgentConfig(StrictModel):
    max_steps: int = Field(default=6, ge=1)


class RouterConfig(StrictModel):
    fast_path_enabled: bool = True
    rules_confidence_threshold: float = Field(default=0.9, ge=0, le=1)


# ---------------------------------------------------------------- apps
class AppEntry(StrictModel):
    path: str


# ---------------------------------------------------------------- safety
class SafetyConfig(StrictModel):
    default_tier: Literal["safe", "confirm", "blocked"] = "confirm"
    tiers: dict[str, Literal["safe", "confirm", "blocked"]] = {}
    allowed_paths: list[str] = []


# ---------------------------------------------------------------- memory
class MemoryConfig(StrictModel):
    working_messages: int = Field(default=8, ge=1)
    summarize_after_messages: int = Field(default=20, ge=1)
    session_timeout_minutes: int = Field(default=10, ge=1)


# ---------------------------------------------------------------- voice
class STTConfig(StrictModel):
    model: Literal["tiny.en", "base.en", "small.en", "tiny", "base", "small"] = (
        "base.en"
    )
    language: str = "en"


class TTSConfig(StrictModel):
    engine: Literal["piper", "sapi"] = "piper"


class VADConfig(StrictModel):
    """Voice activity detection: decides when an utterance starts and ends."""

    start_threshold: float = Field(default=0.5, ge=0, le=1)  # speech if prob >= this
    end_threshold: float = Field(default=0.35, ge=0, le=1)  # silence if prob < this
    min_speech_ms: int = Field(
        default=100, ge=32
    )  # speech must last this long to start
    silence_ms: int = Field(default=800, ge=100)  # this much silence ends the utterance
    pre_roll_ms: int = Field(default=300, ge=0)  # audio kept from before speech started
    max_utterance_s: float = Field(default=15.0, gt=1)  # hard cap on one utterance

    @model_validator(mode="after")
    def _check_thresholds(self) -> "VADConfig":
        if self.end_threshold > self.start_threshold:
            raise ValueError("end_threshold must not be higher than start_threshold")
        return self


class VoiceConfig(StrictModel):
    enabled: bool = False
    wake_word: str = "jarvis"
    stt: STTConfig = STTConfig()
    tts: TTSConfig = TTSConfig()
    vad: VADConfig = VADConfig()


# ---------------------------------------------------------------- root
class Settings(StrictModel):
    app: AppConfig = AppConfig()
    llm: LLMConfig
    agent: AgentConfig = AgentConfig()
    router: RouterConfig = RouterConfig()
    apps: dict[str, AppEntry] = {}
    safety: SafetyConfig = SafetyConfig()
    memory: MemoryConfig = MemoryConfig()
    voice: VoiceConfig = VoiceConfig()


def load_settings(path: Path | str | None = None) -> Settings:
    """Read the YAML file and return validated Settings.

    With path=None, the project's default config/config.yaml is used.
    """
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not config_path.is_file():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return Settings.model_validate(data)
