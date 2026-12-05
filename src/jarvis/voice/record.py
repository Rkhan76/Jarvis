"""Step 1 of the voice pipeline: record audio from the microphone to a .wav file.

Run:
    uv run python -m jarvis.voice.record                 # 5 seconds -> data/test.wav
    uv run python -m jarvis.voice.record --seconds 8
    uv run python -m jarvis.voice.record --list-devices  # show available mics
    uv run python -m jarvis.voice.record --device 1      # pick a specific mic

Audio format: 16 kHz, mono, 16-bit. This is what Whisper expects, so we
record in it directly and never need to convert later.
"""

import argparse
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16_000  # Hz. Whisper's native rate.
CHANNELS = 1  # mono
DTYPE = "int16"  # 16-bit samples


def record(seconds: float, device: int | None = None) -> np.ndarray:
    """Record `seconds` of audio and return it as an int16 numpy array of shape (n,)."""
    frames = int(seconds * SAMPLE_RATE)
    # sd.rec() starts recording in the background and returns immediately;
    # sd.wait() blocks until the recording is finished.
    audio = sd.rec(
        frames,
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype=DTYPE,
        device=device,
    )
    sd.wait()
    return audio[:, 0]  # (n, 1) -> (n,)


def save_wav(
    path: Path | str, audio: np.ndarray, sample_rate: int = SAMPLE_RATE
) -> Path:
    """Write an int16 mono array to a .wav file (stdlib `wave`, no extra dependency)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)  # 2 bytes = 16 bit
        f.setframerate(sample_rate)
        f.writeframes(audio.astype(np.int16).tobytes())
    return path


def loudness(audio: np.ndarray) -> float:
    """Peak level from 0.0 (silence) to 1.0 (clipping). Quick check that the mic works."""
    if audio.size == 0:
        return 0.0
    return float(np.abs(audio.astype(np.int32)).max() / 32768)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record from the microphone to a .wav file"
    )
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--out", type=Path, default=Path("data/test.wav"))
    parser.add_argument("--device", type=int, default=None, help="input device index")
    parser.add_argument("--list-devices", action="store_true")
    args = parser.parse_args()

    if args.list_devices:
        print(sd.query_devices())
        return

    print(f"Recording {args.seconds:.0f}s... speak now!")
    audio = record(args.seconds, args.device)
    saved = save_wav(args.out, audio)

    peak = loudness(audio)
    print(f"Saved {saved}  ({len(audio) / SAMPLE_RATE:.1f}s, peak level {peak:.2f})")
    if peak < 0.02:
        print("Warning: almost silence. Check mic permission / selected device.")


if __name__ == "__main__":
    main()
