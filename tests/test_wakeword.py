"""Wake word tests: pure text logic, no audio."""

import pytest

from jarvis.config import VoiceConfig
from jarvis.voice.wakeword import strip_wake_word

ALIASES = ["service", "japanese"]


@pytest.mark.parametrize(
    ("heard", "command"),
    [
        ("Jarvis, play Madagascar 2 in VLC", "play Madagascar 2 in VLC"),
        ("Hey Jarvis, could you play Madagascar 2?", "could you play Madagascar 2?"),
        ("okay jarvis open youtube", "open youtube"),
        ("JARVIS open vlc.", "open vlc."),  # case-insensitive, keeps the rest as heard
        ("Jarvis", ""),  # woken, but nothing to do yet
        ("Hey Jarvis!", ""),
    ],
)
def test_command_is_returned_after_the_wake_word(heard, command):
    assert strip_wake_word(heard, "jarvis", ALIASES) == command


@pytest.mark.parametrize(
    "heard",
    [
        "Hey Jervis, could you play Madagascar 2",  # fuzzy: small slip
        "Hey Japanese, could you play Madagascar 2",  # alias
        "Service open vlc",  # alias
    ],
)
def test_misheard_wake_words_still_wake(heard):
    result = strip_wake_word(heard, "jarvis", ALIASES)
    assert result and "Madagascar" in heard or result == "open vlc"


@pytest.mark.parametrize(
    "heard",
    [
        "Okay.",
        "It's a lot of full toner.",
        "open vlc",
        "please ask Jarvis to open vlc",  # name must come first, not anywhere
        "Hey",
        "",
        "Is this a travel plan",  # near-miss words must not wake
    ],
)
def test_speech_without_the_wake_word_is_ignored(heard):
    assert strip_wake_word(heard, "jarvis", ALIASES) is None


def test_custom_wake_word():
    assert strip_wake_word("computer, open vlc", "computer") == "open vlc"
    assert strip_wake_word("jarvis open vlc", "computer") is None


def test_voice_config_defaults_require_the_wake_word():
    cfg = VoiceConfig()
    assert cfg.require_wake_word is True
    assert cfg.wake_aliases == []
