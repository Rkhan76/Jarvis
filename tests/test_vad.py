from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from jarvis.config import VADConfig
from jarvis.voice.record import SAMPLE_RATE
from jarvis.voice.transcribe import read_wav
from jarvis.voice.vad import CHUNK_MS, CHUNK_SAMPLES, StreamingVAD, UtteranceDetector

SPEECH, SILENCE = 0.9, 0.05


def make_chunk(value: int = 0) -> np.ndarray:
    return np.full(CHUNK_SAMPLES, value, dtype=np.int16)


def run(detector: UtteranceDetector, probs: list[float]) -> list[np.ndarray]:
    """Feed a sequence of probabilities; chunk i is filled with the value i for tracking."""
    done = []
    for i, p in enumerate(probs):
        out = detector.feed(make_chunk(i), p)
        if out is not None:
            done.append(out)
    return done


# ------------------------------------------------------------ UtteranceDetector (no model)
def cfg(**kw) -> VADConfig:
    # 96 ms = 3 chunks, 320 ms = 10 chunks
    params = {
        "min_speech_ms": 96,
        "silence_ms": 320,
        "pre_roll_ms": 96,
        "max_utterance_s": 15,
    }
    return VADConfig(**{**params, **kw})


def test_only_silence_gives_no_utterance():
    assert run(UtteranceDetector(cfg()), [SILENCE] * 100) == []


def test_speech_then_silence_gives_one_utterance():
    probs = [SILENCE] * 20 + [SPEECH] * 30 + [SILENCE] * 20
    done = run(UtteranceDetector(cfg()), probs)
    assert len(done) == 1
    # 30 speech + 10 trailing silence chunks (silence_ms) + pre-roll (3) + trigger (3 are
    # part of the 30), so it must be longer than the speech alone
    assert len(done[0]) > 30 * CHUNK_SAMPLES


def test_pre_roll_keeps_audio_before_speech_started():
    probs = [SILENCE] * 20 + [SPEECH] * 10 + [SILENCE] * 20
    utterance = run(UtteranceDetector(cfg()), probs)[0]
    first_chunk_value = utterance[0]
    # speech starts at chunk 20; trigger needs 3 chunks, pre-roll adds 3 earlier chunks,
    # so the utterance should begin at chunk 17 (20 - 3), not at chunk 20
    assert first_chunk_value == 17


def test_short_blip_is_ignored():
    probs = [SILENCE] * 10 + [SPEECH] * 2 + [SILENCE] * 30  # 2 chunks < 3 needed
    assert run(UtteranceDetector(cfg()), probs) == []


def test_short_pause_inside_sentence_does_not_split_it():
    # a 5-chunk dip (160 ms) is shorter than silence_ms (320 ms), so one utterance only
    probs = [SPEECH] * 10 + [SILENCE] * 5 + [SPEECH] * 10 + [SILENCE] * 20
    assert len(run(UtteranceDetector(cfg()), probs)) == 1


def test_long_pause_splits_into_two_utterances():
    probs = [SPEECH] * 10 + [SILENCE] * 30 + [SPEECH] * 10 + [SILENCE] * 30
    assert len(run(UtteranceDetector(cfg()), probs)) == 2


def test_max_length_cap_stops_endless_speech():
    c = cfg(max_utterance_s=2)  # 2000 ms / 32 ms = 62 chunks
    done = run(UtteranceDetector(c), [SPEECH] * 200)
    assert len(done) >= 1
    assert len(done[0]) <= int(2000 / CHUNK_MS) * CHUNK_SAMPLES


def test_hysteresis_probability_between_thresholds_keeps_recording():
    # 0.4 is below start (0.5) but above end (0.35): must not count as silence
    probs = [SPEECH] * 10 + [0.4] * 40 + [SILENCE] * 20
    done = run(UtteranceDetector(cfg()), probs)
    assert len(done) == 1
    assert len(done[0]) >= 50 * CHUNK_SAMPLES  # the 0.4 stretch was kept


def test_vad_config_rejects_end_above_start():
    with pytest.raises(ValidationError, match="end_threshold"):
        VADConfig(start_threshold=0.4, end_threshold=0.6)


# ------------------------------------------------------------ StreamingVAD (real model)
def test_streaming_vad_silence_is_low():
    vad = StreamingVAD()
    probs = [vad.prob(make_chunk(0)) for _ in range(20)]
    assert max(probs) < 0.3


def test_streaming_vad_rejects_wrong_chunk_size():
    with pytest.raises(ValueError, match="expected 512"):
        StreamingVAD().prob(np.zeros(100, dtype=np.int16))


@pytest.mark.skipif(
    not Path("data/test.wav").exists(), reason="needs a local recording"
)
def test_streaming_vad_finds_speech_in_real_recording():
    audio = (read_wav("data/test.wav") * 32768).astype(np.int16)
    vad = StreamingVAD()
    n = len(audio) // CHUNK_SAMPLES
    probs = [
        vad.prob(audio[i * CHUNK_SAMPLES : (i + 1) * CHUNK_SAMPLES]) for i in range(n)
    ]
    speech_seconds = sum(p > 0.5 for p in probs) * CHUNK_MS / 1000
    assert speech_seconds > 1.0
    assert SAMPLE_RATE == 16_000
