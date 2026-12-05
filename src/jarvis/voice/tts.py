"""Text to speech: Jarvis talking back.

`Speaker.speak(text)` blocks until the sentence has been spoken. The voice loop
only opens the microphone *after* speaking, so Jarvis never hears itself.

Engine "sapi" uses the Windows built-in voices through PowerShell: free, offline,
nothing to install. The text is passed through an environment variable, never
pasted into the command, so spoken text cannot inject PowerShell code.

    uv run python -m jarvis.voice.tts "Opening VLC and playing Madagascar 2."
"""

import argparse
import os
import subprocess
from abc import ABC, abstractmethod

from jarvis.config import TTSConfig, load_settings

_SAPI_SCRIPT = (
    "Add-Type -AssemblyName System.Speech;"
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    "if ($env:JARVIS_TTS_VOICE) {"
    "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -like ('*' + $env:JARVIS_TTS_VOICE + '*') } | Select-Object -First 1;"
    "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }"
    "};"
    "$s.Rate = [int]$env:JARVIS_TTS_RATE;"
    "$s.Speak($env:JARVIS_TTS_TEXT)"
)


class Speaker(ABC):
    @abstractmethod
    def speak(self, text: str) -> None:
        """Say the text out loud and return when finished."""


class SapiSpeaker(Speaker):
    def __init__(self, rate: int = 0, voice: str | None = None) -> None:
        self._rate = rate
        self._voice = voice or ""

    def speak(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        env = {
            **os.environ,
            "JARVIS_TTS_TEXT": text,
            "JARVIS_TTS_RATE": str(self._rate),
            "JARVIS_TTS_VOICE": self._voice,
        }
        try:
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    _SAPI_SCRIPT,
                ],
                env=env,
                check=True,
                capture_output=True,
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError) as e:
            # Speech is a nicety: failing to speak must never break the assistant.
            print(f"  (could not speak: {e})")


class KokoroSpeaker(Speaker):
    """Natural local voice (Kokoro, ONNX on CPU). The model loads on first use."""

    def __init__(self, model_path: str, voices_path: str, voice: str, speed: float):
        self._model_path = model_path
        self._voices_path = voices_path
        self._voice = voice
        self._speed = speed
        self._kokoro = None

    def _load(self):
        if self._kokoro is None:
            for path in (self._model_path, self._voices_path):
                if not os.path.isfile(path):
                    raise FileNotFoundError(
                        f"Kokoro file missing: {path} (see README: voice setup)"
                    )
            from kokoro_onnx import Kokoro  # imported late: heavy

            self._kokoro = Kokoro(self._model_path, self._voices_path)
        return self._kokoro

    def synthesize(self, text: str):
        """Return (samples, sample_rate) without playing, so timing can be measured."""
        return self._load().create(
            text, voice=self._voice, speed=self._speed, lang="en-us"
        )

    def speak(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        try:
            import sounddevice as sd

            samples, rate = self.synthesize(text)
            sd.play(samples, rate)
            sd.wait()
        except Exception as e:  # noqa: BLE001 - speech must never break the assistant
            print(f"  (could not speak: {e})")


def create_speaker(config: TTSConfig) -> Speaker | None:
    """The configured speaker, or None when speech is turned off."""
    if not config.enabled:
        return None
    if config.engine == "sapi":
        return SapiSpeaker(config.rate, config.voice)
    if config.engine == "kokoro":
        return KokoroSpeaker(
            config.kokoro_model,
            config.kokoro_voices,
            config.kokoro_voice,
            config.kokoro_speed,
        )
    raise NotImplementedError(
        f"TTS engine '{config.engine}' is not implemented yet. Use 'sapi'."
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Speak a sentence with the configured voice"
    )
    parser.add_argument(
        "text", nargs="?", default="Hello, I am Jarvis. Your assistant is ready."
    )
    args = parser.parse_args()
    speaker = create_speaker(load_settings().voice.tts)
    if speaker is None:
        print("TTS is disabled in config (voice.tts.enabled: false)")
        return
    speaker.speak(args.text)


if __name__ == "__main__":
    main()
