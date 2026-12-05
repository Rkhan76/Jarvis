"""TTS tests: the PowerShell call is faked, nothing is spoken."""

import subprocess

import pytest

from jarvis.config import TTSConfig
from jarvis.voice import tts
from jarvis.voice.tts import SapiSpeaker, create_speaker


def test_text_goes_through_environment_not_the_command(monkeypatch):
    calls = []
    monkeypatch.setattr(
        tts.subprocess, "run", lambda cmd, **kw: calls.append((cmd, kw))
    )

    evil = r'hello"; Remove-Item -Recurse C:\ #'
    SapiSpeaker(rate=2).speak(evil)

    cmd, kw = calls[0]
    assert evil not in " ".join(cmd)  # never pasted into the script
    assert kw["env"]["JARVIS_TTS_TEXT"] == evil
    assert kw["env"]["JARVIS_TTS_RATE"] == "2"


def test_blank_text_is_not_spoken(monkeypatch):
    calls = []
    monkeypatch.setattr(tts.subprocess, "run", lambda *a, **kw: calls.append(a))
    SapiSpeaker().speak("   ")
    assert calls == []


def test_speech_failure_does_not_raise(monkeypatch, capsys):
    def boom(*a, **kw):
        raise subprocess.CalledProcessError(1, "powershell")

    monkeypatch.setattr(tts.subprocess, "run", boom)
    SapiSpeaker().speak("hi")  # must not raise
    assert "could not speak" in capsys.readouterr().out


def test_factory():
    assert isinstance(create_speaker(TTSConfig(engine="sapi")), SapiSpeaker)
    assert create_speaker(TTSConfig(enabled=False)) is None
    with pytest.raises(NotImplementedError):
        create_speaker(TTSConfig(engine="piper"))


def test_kokoro_missing_model_files_do_not_crash(tmp_path, capsys):
    from jarvis.voice.tts import KokoroSpeaker

    speaker = KokoroSpeaker(
        str(tmp_path / "no.onnx"), str(tmp_path / "no.bin"), "af_heart", 1.0
    )
    speaker.speak("hi")  # must not raise
    assert "Kokoro file missing" in capsys.readouterr().out


def test_factory_builds_kokoro():
    from jarvis.voice.tts import KokoroSpeaker

    assert isinstance(create_speaker(TTSConfig(engine="kokoro")), KokoroSpeaker)
