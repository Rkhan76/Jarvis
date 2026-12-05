"""Voice activity detection (VAD): is a person speaking right now?

Two pieces:

* StreamingVAD       - Silero model: audio chunk -> probability that it contains speech.
* UtteranceDetector  - pure state machine: turns a stream of (chunk, probability) into
                       complete utterances. It knows nothing about microphones, so it is
                       easy to test with fake probabilities.
"""

import math
from collections import deque

import numpy as np
from faster_whisper.vad import get_vad_model

from jarvis.config import VADConfig
from jarvis.voice.record import SAMPLE_RATE

CHUNK_SAMPLES = (
    512  # the Silero model processes 512 samples (32 ms at 16 kHz) at a time
)
CHUNK_MS = CHUNK_SAMPLES * 1000 // SAMPLE_RATE  # 32
CONTEXT_SAMPLES = 64  # the model also wants the last 64 samples of the previous chunk


class StreamingVAD:
    """Silero VAD that remembers state between chunks (needed for stable results).

    NOTE: faster-whisper only exposes the model in a stateless, batch-oriented way, so
    we drive its ONNX `session` directly. That relies on a faster-whisper internal; if a
    future version changes it, tests/test_vad.py will fail and this class must be adapted.
    """

    def __init__(self) -> None:
        self._session = get_vad_model().session
        self.reset()

    def reset(self) -> None:
        """Forget everything. Call before starting a new listening session."""
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, CONTEXT_SAMPLES), dtype=np.float32)

    def prob(self, chunk: np.ndarray) -> float:
        """Speech probability (0..1) for one int16 chunk of exactly CHUNK_SAMPLES samples."""
        if chunk.shape != (CHUNK_SAMPLES,):
            raise ValueError(
                f"expected {CHUNK_SAMPLES} samples, got shape {chunk.shape}"
            )
        x = (chunk.astype(np.float32) / 32768.0)[None, :]
        model_input = np.concatenate([self._context, x], axis=1)  # (1, 576)
        out, self._h, self._c = self._session.run(
            None, {"input": model_input, "h": self._h, "c": self._c}
        )
        self._context = x[:, -CONTEXT_SAMPLES:]
        return float(np.asarray(out).reshape(-1)[0])


class UtteranceDetector:
    """Collects chunks into utterances using speech probabilities.

        idle ──(enough consecutive speech)──> recording ──(enough silence)──> utterance done

    * Pre-roll: audio from just BEFORE speech was detected is kept, so the first word
      is not cut off.
    * Hysteresis: speech starts at `start_threshold` but only ends below the lower
      `end_threshold`, so small dips inside a sentence do not cut it in half.
    """

    def __init__(self, cfg: VADConfig) -> None:
        self._cfg = cfg
        self._start_chunks = math.ceil(cfg.min_speech_ms / CHUNK_MS)
        self._silence_chunks = math.ceil(cfg.silence_ms / CHUNK_MS)
        self._max_chunks = int(cfg.max_utterance_s * 1000 / CHUNK_MS)
        pre_roll_chunks = math.ceil(cfg.pre_roll_ms / CHUNK_MS)
        # The chunks that triggered the start are already in the buffer, so add them.
        self._idle_buffer: deque[np.ndarray] = deque(
            maxlen=pre_roll_chunks + self._start_chunks
        )
        self._reset()

    def _reset(self) -> None:
        self._recording = False
        self._chunks: list[np.ndarray] = []
        self._speech_run = 0
        self._silence_run = 0
        self._idle_buffer.clear()

    @property
    def recording(self) -> bool:
        """True while an utterance is in progress."""
        return self._recording

    def feed(self, chunk: np.ndarray, prob: float) -> np.ndarray | None:
        """Give one chunk and its speech probability.

        Returns the finished utterance (int16 array) when it ends, otherwise None.
        """
        if not self._recording:
            self._idle_buffer.append(chunk)
            self._speech_run = (
                self._speech_run + 1 if prob >= self._cfg.start_threshold else 0
            )
            if self._speech_run >= self._start_chunks:
                self._recording = True
                self._chunks = list(
                    self._idle_buffer
                )  # pre-roll + the triggering chunks
                self._silence_run = 0
            return None

        self._chunks.append(chunk)
        self._silence_run = (
            self._silence_run + 1 if prob < self._cfg.end_threshold else 0
        )
        if (
            self._silence_run >= self._silence_chunks
            or len(self._chunks) >= self._max_chunks
        ):
            utterance = np.concatenate(self._chunks)
            self._reset()
            return utterance
        return None
