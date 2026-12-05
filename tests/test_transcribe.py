import numpy as np
import pytest

from jarvis.voice.record import SAMPLE_RATE, save_wav
from jarvis.voice.transcribe import read_wav


def test_read_wav_returns_normalized_float32(tmp_path):
    audio = np.array([0, 16384, -16384, 32767], dtype=np.int16)
    path = save_wav(tmp_path / "a.wav", audio)

    out = read_wav(path)

    assert out.dtype == np.float32
    assert out.shape == (4,)
    assert out[1] == pytest.approx(0.5)
    assert out[2] == pytest.approx(-0.5)
    assert out.max() <= 1.0


def test_read_wav_rejects_wrong_sample_rate(tmp_path):
    path = save_wav(
        tmp_path / "b.wav", np.zeros(100, dtype=np.int16), sample_rate=44_100
    )
    assert SAMPLE_RATE != 44_100
    with pytest.raises(ValueError, match="expected 16 kHz"):
        read_wav(path)
