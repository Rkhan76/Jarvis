import copy

import pytest
from pydantic import ValidationError

from jarvis.config import Settings, load_settings


def valid_data() -> dict:
    """A small valid config dict. Each test copies it and breaks one thing."""
    return {
        "llm": {
            "providers": {
                "local": {
                    "type": "ollama",
                    "model": "qwen3",
                    "host": "http://localhost:11434",
                },
                "claude": {"type": "anthropic", "model": "claude-sonnet-5-5"},
            },
            "roles": {"default": "local", "complex": "claude", "fallback": "claude"},
        }
    }


def test_real_config_file_loads():
    # The project's actual config/config.yaml must be valid too
    settings = load_settings()
    assert settings.llm.roles.default in settings.llm.providers


def test_valid_config_and_defaults():
    s = Settings.model_validate(valid_data())
    assert s.llm.providers["local"].type == "ollama"
    assert s.llm.temperature == 0.2  # default applied
    assert s.agent.max_steps == 6  # whole section was missing, default applied


def test_unknown_provider_type_rejected():
    data = valid_data()
    data["llm"]["providers"]["local"]["type"] = "gemini"
    with pytest.raises(ValidationError):
        Settings.model_validate(data)


def test_role_pointing_to_missing_provider_rejected():
    data = valid_data()
    data["llm"]["roles"]["complex"] = "nonexistent"
    with pytest.raises(ValidationError, match="no such provider exists"):
        Settings.model_validate(data)


def test_ollama_without_host_rejected():
    data = valid_data()
    del data["llm"]["providers"]["local"]["host"]
    with pytest.raises(ValidationError, match="requires a host"):
        Settings.model_validate(data)


def test_allow_remote_false_blocks_remote_roles():
    data = valid_data()
    data["llm"]["allow_remote"] = False  # but `complex` is still 'claude' (remote)
    with pytest.raises(ValidationError, match="allow_remote is false"):
        Settings.model_validate(data)

    # pointing every role to the local provider should pass
    ok = copy.deepcopy(data)
    ok["llm"]["roles"] = {"default": "local", "complex": "local", "fallback": "local"}
    Settings.model_validate(ok)


def test_typo_in_key_rejected():
    data = valid_data()
    data["llm"]["temprature"] = 0.5  # typo
    with pytest.raises(ValidationError):
        Settings.model_validate(data)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_settings(tmp_path / "nope.yaml")
