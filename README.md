# Jarvis

A local-first, voice-controlled personal AI assistant for Windows, written in Python.

Say *"play Inception in VLC"* and it finds the movie on your PC and plays it. The goal is an assistant that runs on a normal laptop, costs nothing to run, and keeps your data on your machine.

> **Status: early development.** The voice input pipeline (record, detect speech, transcribe) and the config system work. The agent, tools and safety layer are not built yet. See [Roadmap](#roadmap).

## Goals

- **Free and local-first:** local LLM (Ollama) and local speech-to-text (Whisper). No paid service is required.
- **Config-driven:** switch between a local model and Claude (or send only hard tasks to Claude) by editing `config/config.yaml`, with no code changes.
- **Safe by design:** risky actions (sending email, deleting files) will need explicit approval, and every action will be logged.
- **Voice and text:** both inputs produce the same message format, so the rest of the system does not care which one was used.
- **Installable:** anyone should be able to install it on their own laptop.

## What works today

| Area | State |
|---|---|
| Config loader (`config/config.yaml`, validated with pydantic) | Done |
| Microphone recording (16 kHz mono WAV) | Done |
| Speech-to-text (faster-whisper, `base.en`, CPU) | Done |
| Common input format (`InputMessage`) for voice and keyboard | Done |
| Voice activity detection (Silero): listens continuously, auto-detects start and end of speech | Done |
| Wake word | Planned |
| LLM provider layer (Ollama / Claude), agent loop, tools | Planned |
| Permission tiers, approval flow, audit log | Planned |
| Memory, reminders, Gmail / Calendar | Planned |

## Architecture (planned)

```mermaid
flowchart TD
    MIC["Mic"] --> STT["Speech-to-Text<br/>faster-whisper"]
    CLI["Keyboard"] --> GW
    STT --> GW["InputMessage"]
    GW --> RT{"Router"}
    RT -- "simple" --> FP["Fast path"]
    RT -- "complex" --> AG["Agent loop"]
    AG <--> LLM["LLM provider<br/>Ollama | Claude"]
    FP --> GR{"Permission check"}
    AG --> GR
    GR -- "safe" --> SK["Tools"]
    GR -- "risky" --> AP["User approval"]
    AP --> SK
    SK --> RESP["Response"]
```

The detailed design, with the reasoning behind each technology choice, is in [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) and [`docs/modules/`](docs/modules/).

## Tech stack

| Area | Choice |
|---|---|
| Language | Python 3.12, managed with [uv](https://docs.astral.sh/uv/) |
| Local LLM | [Ollama](https://ollama.com) with `qwen3:4b-instruct-2507-q4_K_M` |
| Speech-to-text | [faster-whisper](https://github.com/SYSTRAN/faster-whisper), `base.en` |
| Audio capture | sounddevice, numpy |
| Config and data models | pydantic, PyYAML |
| Quality | pytest, ruff |

## Getting started

Requirements: Windows, [uv](https://docs.astral.sh/uv/), a working microphone, and [Ollama](https://ollama.com) (needed once the agent exists).

```bash
git clone https://github.com/Rkhan76/Jarvis.git
cd Jarvis
uv sync

# local model (about 2.5 GB, one-time download)
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Try what exists today:

```bash
# record 5 seconds from the mic to data/test.wav
uv run python -m jarvis.voice.record

# transcribe it (the first run downloads the ~150 MB Whisper model)
uv run python -m jarvis.voice.transcribe

# listen continuously: speak, pause, and the text is printed as a message (Ctrl+C to quit)
uv run python -m jarvis.voice.listen

# type a command and see it wrapped in the common message format
uv run python -m jarvis.core.text_input
```

Run the tests and linter:

```bash
uv run pytest
uv run ruff check .
```

Secrets (API keys) go in `.env`, never in `config.yaml`. Copy `.env.example` to `.env` to start.

## Measured on a CPU-only laptop

Dell Latitude 5320, Core i5-1145G7, 16 GB RAM, no discrete GPU.

| Measurement | Result |
|---|---|
| Whisper `base.en`, 5 s of audio | about 0.9 s to transcribe |
| `qwen3:4b-instruct-2507` speed | about 12-13 tokens/s |
| Plain `qwen3:4b` (thinking model), one greeting | 1,357 tokens, 173 s |
| `qwen3:4b-instruct-2507`, same greeting | 46 tokens, 9 s (including model load) |

**Lesson learned:** Qwen3's reasoning mode leaked its chain of thought into the reply even with `think=false`, which made a simple greeting take almost three minutes on CPU. Switching to the non-thinking instruct variant cut it to 9 seconds. The benchmark script is [`scripts/bench_think.py`](scripts/bench_think.py).

## Roadmap

1. Wake word ("Jarvis") on top of the existing voice pipeline
2. LLM provider layer (Ollama and Claude behind one interface) and a hand-written agent loop
3. Tools: find files, open apps, open URLs, search, YouTube
4. Permission tiers, approval flow and audit log
5. Memory, reminders and a morning brief
6. Gmail and Calendar, with approval before anything is sent
7. Evals, tracing and cost tracking
8. Installer and demo

## Project layout

```
config/            config.yaml (settings, no secrets)
src/jarvis/
  config.py        config loader and validation
  core/            InputMessage, text input
  voice/           recording, speech-to-text
  llm/ memory/ skills/ safety/ scheduler/ observability/   (planned)
tests/             unit tests
scripts/           benchmarks
docs/              project plan and per-module design notes
```

## Safety note

Jarvis is designed to control your PC. Treat it as software that can take actions on your behalf: it will ask for approval before risky actions, but use it at your own risk.
