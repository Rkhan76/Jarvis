# M8. Voice Pipeline

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Wake word -> STT -> (agent) -> TTS.

## Implementation
- Mic capture: `sounddevice`.
- **VAD** (Silero/webrtcvad) se pata chale kab bolna khatam.
- Wake word: **openWakeWord**.
- STT: **faster-whisper** (`small`/`base`, int8, CPU).
- TTS: **Piper** (offline).
- Background thread/async; "Ji, dhoondh raha hoon" jaisa quick ack.
- Mute/push-to-talk fallback.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **faster-whisper** | OpenAI Whisper se ~4x tez CPU pe, free | openai-whisper: slow; Vosk: fast par accuracy kam; cloud STT: paid/privacy |
| **openWakeWord** | Open-source, custom word | Porcupine: free tier limited, API key; SpeechRecognition always-on: heavy |
| **Piper** | Fast offline, natural | pyttsx3: robotic; Coqui XTTS: heavy CPU pe; ElevenLabs: paid |
| **Silero VAD** | Accurate, light | Fixed-time recording: awkward UX |

## Risks
- Hinglish STT accuracy: pehle English commands, phir Hindi test.
- Latency budget: wake word se response < 8 sec (fast path < 2 sec).
- RAM: Whisper + LLM + TTS saath, models lazy-load.

## Deliverable
"Jarvis, VLC mein X chalao" bolke kaam ho jaye.
