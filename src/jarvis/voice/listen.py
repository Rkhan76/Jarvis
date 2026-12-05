"""Step 4: listen continuously, detect when you speak, transcribe each utterance.

Run:
    uv run python -m jarvis.voice.listen
    uv run python -m jarvis.voice.listen --device 1 --save   # also saves data/last_utterance.wav

Speak a command, then stay quiet. When you stop, the text is printed as an
InputMessage. Press Ctrl+C to quit.
"""

import argparse
import time

import numpy as np
import sounddevice as sd

from jarvis.config import VADConfig, load_settings
from jarvis.voice.record import SAMPLE_RATE, save_wav
from jarvis.voice.transcribe import Transcriber
from jarvis.voice.vad import CHUNK_SAMPLES, StreamingVAD, UtteranceDetector


def listen_once(
    vad: StreamingVAD, cfg: VADConfig, device: int | None = None
) -> np.ndarray:
    """Block until one full utterance has been spoken, and return it (int16 array)."""
    vad.reset()
    detector = UtteranceDetector(cfg)
    was_recording = False

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
        blocksize=CHUNK_SAMPLES,
        device=device,
    ) as stream:
        while True:
            data, _overflowed = stream.read(CHUNK_SAMPLES)
            chunk = data[:, 0].copy()
            utterance = detector.feed(chunk, vad.prob(chunk))

            if detector.recording and not was_recording:
                print("  [speech detected]", flush=True)
            was_recording = detector.recording

            if utterance is not None:
                return utterance


def main() -> None:
    parser = argparse.ArgumentParser(description="Listen, detect speech, transcribe")
    parser.add_argument("--device", type=int, default=None, help="input device index")
    parser.add_argument(
        "--save", action="store_true", help="save last utterance as wav"
    )
    args = parser.parse_args()

    settings = load_settings()
    print("Loading models...", flush=True)
    vad = StreamingVAD()
    transcriber = Transcriber(settings.voice.stt)
    transcriber.transcribe(
        np.zeros(SAMPLE_RATE, dtype=np.float32)
    )  # warm-up: loads the model

    print("Listening. Speak a command, then pause. Ctrl+C to quit.\n", flush=True)
    try:
        while True:
            audio = listen_once(vad, settings.voice.vad, args.device)
            if args.save:
                save_wav("data/last_utterance.wav", audio)

            t0 = time.perf_counter()
            result = transcriber.transcribe(audio.astype(np.float32) / 32768.0)
            message = result.to_message()
            if message is None:
                print("  (nothing recognised)\n")
                continue
            print(f"  heard : {message.text}")
            print(
                f"  timing: {len(audio) / SAMPLE_RATE:.1f}s audio, "
                f"{time.perf_counter() - t0:.1f}s to transcribe"
            )
            print(f"  {message.model_dump_json()}\n")
    except KeyboardInterrupt:
        print("\nBye.")


if __name__ == "__main__":
    main()
