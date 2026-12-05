"""Step 2 of the voice pipeline: speech-to-text with faster-whisper.

Run:
    uv run python -m jarvis.voice.transcribe                  # transcribes data/test.wav
    uv run python -m jarvis.voice.transcribe path/to/file.wav

The model name and language come from config/config.yaml (voice.stt).
On the first run the model (~150 MB for base.en) is downloaded once and
cached; after that it works fully offline.
"""

import argparse
import time
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

from jarvis.config import STTConfig, load_settings
from jarvis.core.messages import InputMessage
from jarvis.voice.record import SAMPLE_RATE


@dataclass
class Transcription:
    text: str
    audio_seconds: float  # length of the audio
    elapsed_seconds: float  # how long transcribing took

    def to_message(self) -> InputMessage | None:
        """Wrap the recognised text in the common input format (None if nothing recognised)."""
        if not self.text:
            return None
        return InputMessage(text=self.text, source="voice")


def read_wav(path: Path | str) -> np.ndarray:
    """Read a 16 kHz mono 16-bit .wav and return float32 samples in [-1.0, 1.0]."""
    with wave.open(str(path), "rb") as f:
        if (
            f.getframerate() != SAMPLE_RATE
            or f.getnchannels() != 1
            or f.getsampwidth() != 2
        ):
            raise ValueError(
                f"{path}: expected 16 kHz mono 16-bit wav, got "
                f"{f.getframerate()} Hz, {f.getnchannels()} ch, {f.getsampwidth() * 8}-bit"
            )
        raw = f.readframes(f.getnframes())
    # int16 -> float32 in [-1, 1], the format Whisper wants
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


class Transcriber:
    """Wraps a Whisper model. Loads it lazily, so creating the object is cheap."""

    def __init__(self, config: STTConfig):
        self._config = config
        self._model: WhisperModel | None = None

    def _load(self) -> WhisperModel:
        if self._model is None:
            # device="cpu" + int8: smaller and faster on a laptop without a GPU
            self._model = WhisperModel(
                self._config.model, device="cpu", compute_type="int8"
            )
        return self._model

    def transcribe(self, audio: np.ndarray) -> Transcription:
        model = self._load()
        start = time.perf_counter()
        # transcribe() returns a lazy generator of segments; joining them runs the model.
        # vad_filter drops silence first, which also avoids Whisper "hallucinating" text
        # on quiet audio. beam_size=1 is greedy decoding: faster, slightly less accurate.
        segments, _info = model.transcribe(
            audio,
            language=self._config.language,
            beam_size=1,
            vad_filter=True,
            initial_prompt=self._config.initial_prompt,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return Transcription(
            text=text,
            audio_seconds=len(audio) / SAMPLE_RATE,
            elapsed_seconds=time.perf_counter() - start,
        )

    def transcribe_file(self, path: Path | str) -> Transcription:
        return self.transcribe(read_wav(path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe a .wav file with Whisper")
    parser.add_argument("wav", nargs="?", type=Path, default=Path("data/test.wav"))
    args = parser.parse_args()

    stt = load_settings().voice.stt
    print(
        f"Model: {stt.model} (language={stt.language}). Loading... (first run downloads it)"
    )

    t0 = time.perf_counter()
    transcriber = Transcriber(stt)
    transcriber._load()
    print(f"Model ready in {time.perf_counter() - t0:.1f}s")

    result = transcriber.transcribe_file(args.wav)
    print(f"\nText   : {result.text or '(nothing recognised)'}")
    message = result.to_message()
    if message:
        print(f"Message: {message.model_dump_json()}")
    print(
        f"Timing : {result.elapsed_seconds:.1f}s to transcribe "
        f"{result.audio_seconds:.1f}s of audio"
    )


if __name__ == "__main__":
    main()
