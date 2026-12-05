import wave

import numpy as np

from jarvis.voice.record import SAMPLE_RATE, loudness, save_wav


def test_save_wav_roundtrip(tmp_path):
    # 1 second of a 440 Hz tone, no microphone needed
    t = np.arange(SAMPLE_RATE) / SAMPLE_RATE
    audio = (np.sin(2 * np.pi * 440 * t) * 10_000).astype(np.int16)

    path = save_wav(tmp_path / "sub" / "tone.wav", audio)

    with wave.open(str(path), "rb") as f:
        assert f.getnchannels() == 1
        assert f.getsampwidth() == 2
        assert f.getframerate() == SAMPLE_RATE
        assert f.getnframes() == len(audio)
        data = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16)
    assert np.array_equal(data, audio)


def test_loudness():
    assert loudness(np.zeros(100, dtype=np.int16)) == 0.0
    assert loudness(np.array([], dtype=np.int16)) == 0.0
    assert loudness(np.array([0, 16384, -16384], dtype=np.int16)) == 0.5
