from datetime import UTC

import pytest
from pydantic import ValidationError

from jarvis.core.messages import InputMessage
from jarvis.core.text_input import parse_line
from jarvis.voice.transcribe import Transcription


def test_message_basic_and_timestamp_is_utc():
    m = InputMessage(text="open brave", source="text")
    assert m.text == "open brave"
    assert m.source == "text"
    assert m.timestamp.tzinfo is UTC


def test_text_is_stripped():
    assert InputMessage(text="  hello  ", source="voice").text == "hello"


@pytest.mark.parametrize("bad", ["", "   ", "\n"])
def test_empty_text_rejected(bad):
    with pytest.raises(ValidationError):
        InputMessage(text=bad, source="text")


def test_unknown_source_rejected():
    with pytest.raises(ValidationError):
        InputMessage(text="hi", source="carrier-pigeon")


def test_message_is_immutable():
    m = InputMessage(text="hi", source="text")
    with pytest.raises(ValidationError):
        m.text = "changed"


def test_parse_line():
    m = parse_line("play music")
    assert m is not None and m.source == "text" and m.text == "play music"
    assert parse_line("   ") is None


def test_transcription_to_message():
    t = Transcription(
        text="play Inception in VLC", audio_seconds=3.0, elapsed_seconds=0.5
    )
    m = t.to_message()
    assert m is not None and m.source == "voice"

    empty = Transcription(text="", audio_seconds=3.0, elapsed_seconds=0.5)
    assert empty.to_message() is None
