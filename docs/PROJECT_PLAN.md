# JARVIS - Project Plan

> Local-first, voice-controlled personal AI assistant (Python). Free, privacy-first, config-driven (Ollama <-> Claude).

---

## 1. Goal

### 1.1 Vision
Iron Man ke JARVIS jaisa personal assistant jo mere laptop pe chale. Main bolun *"VLC mein Inception chala do"* to wo mere PC mein movie dhoondhe aur chala de.

### 1.2 Functional goals
- **Voice + text command:** wake word ("Jarvis") ke baad bolo, ya CLI/text se likho.
- **PC control:** app kholna, file/movie dhoondhna, VLC chalana, volume, etc.
- **Memory:** mere baare mein yaad rakhe (preferences, family, job, finance) aur conversation ka context.
- **Proactive:** subah ka brief, reminders (jab tak laptop on hai).
- **Gmail/Calendar:** important mails ki summary, reply draft; bhejna sirf approval ke baad.
- **Safety:** risky kaam (mail bhejna, delete, shutdown) bina confirmation ke kabhi nahi.
- **Optional modules:** Documents RAG, Job (Naukri), Finance, Family.

### 1.3 Non-functional goals
| Goal | Matlab |
|---|---|
| **Free** | Koi paid service nahi; local LLM, local STT/TTS, SQLite |
| **Local-first** | Data laptop se bahar nahi jaata |
| **Config-driven** | `config.yaml` se LLM provider badal sako (Ollama -> Claude) bina code badle |
| **Installable** | Koi bhi apne laptop pe install karke chala sake |
| **Safe** | Permission tiers + approval + audit log |
| **Measurable** | Evals, logs, cost/latency tracking |

### 1.4 Personal learning goal (sabse important)
AI Engineer job ke liye agentic AI ke har hisse ko **industry-standard tareeke** se seekhna: tool calling, ReAct, LangGraph, memory, RAG, MCP, guardrails, evals, observability, packaging.

### 1.5 Definition of Done
- Voice se 10+ alag commands reliably chalein.
- Evals mein tool-selection accuracy measure ho aur report ban sake.
- Ek hafte tak main roz use karun.
- README + architecture diagram + demo video + GitHub repo ready.

### 1.6 Non-goals (abhi nahi)
- Cloud hosting / multi-user server
- Mobile app
- Paid APIs ke bina kaam na karna
- Naukri auto-update ko headline feature banana (ToS risk)

### 1.7 Constraints (mera hardware)
Dell Latitude 5320 | i5-1145G7 (4C/8T) | 15.7 GB RAM | **Intel Iris Xe, no NVIDIA GPU** | Windows 11.
=> LLM CPU pe chalega. Chhote models (3B-8B), aur simple commands ke liye rule-based fast path zaroori.

---

## 2. Architecture

```mermaid
flowchart TD
    subgraph INPUT["Input Layer"]
        MIC["Mic"] --> WW["Wake Word"]
        WW --> STT["Speech-to-Text"]
        CLI["CLI / Text UI"]
        TG["Telegram (optional)"]
        SCH["Scheduler"]
    end
    STT --> GW
    CLI --> GW
    TG --> GW
    SCH --> GW
    GW["Input Gateway"] --> RT{"Router"}
    RT -- "simple" --> FP["Fast Path"]
    RT -- "complex" --> AG
    subgraph BRAIN["Agent Brain (LangGraph)"]
        AG["Agent Loop"]
        LLM["LLM Provider Layer<br/>Ollama | Claude"]
        AG <--> LLM
    end
    subgraph MEM["Memory"]
        PROF[("Profile - SQLite")]
        CONV[("Conversation")]
        VEC[("Vector - ChromaDB")]
    end
    AG <--> MEM
    FP --> GR
    AG --> GR
    GR{"Guardrail"}
    GR -- safe --> SK
    GR -- risky --> AP["Approval Gate"]
    AP -- approved --> SK
    AP -- rejected --> RESP
    GR -- blocked --> RESP
    SK["Tool Executor"] --> RESP["Response"]
    RESP --> TTS["TTS"]
    RESP --> TXT["Text"]
    SK -.-> LOG["Audit Log / Cost / Tracing"]
```

### Ek command ka lifecycle
1. Wake word -> recording -> STT se text.
2. Router: rule match ho to Fast Path, warna Agent (LLM).
3. Agent tool chunta hai (`find_file`) -> tool result -> aage ka step.
4. Guardrail: tool safe / confirm / blocked?
5. Execute -> response (TTS/text).
6. Log, cost, memory update.

---

## 3. Components (Modules)

Har module ki alag file hai: kya hai, kaise implement hoga, tech kyun chuna aur alternative kyun nahi.

| # | Module | File |
|---|---|---|
| M1 | Project Foundation (config, packaging, logging) | [M01_foundation.md](modules/M01_foundation.md) |
| M2 | LLM Provider Layer (Ollama <-> Claude) | [M02_llm_provider.md](modules/M02_llm_provider.md) |
| M3 | Agent Core (ReAct -> LangGraph) | [M03_agent_core.md](modules/M03_agent_core.md) |
| M4 | Router + Fast Path | [M04_router.md](modules/M04_router.md) |
| M5 | Skills / Tools (+ Skills Catalog) | [M05_skills.md](modules/M05_skills.md) |
| M6 | Safety & Guardrails | [M06_safety.md](modules/M06_safety.md) |
| M7 | Memory | [M07_memory.md](modules/M07_memory.md) |
| M8 | Voice Pipeline | [M08_voice.md](modules/M08_voice.md) |
| M9 | Scheduler & Proactive Features | [M09_scheduler.md](modules/M09_scheduler.md) |
| M10 | Gmail & Calendar | [M10_gmail_calendar.md](modules/M10_gmail_calendar.md) |
| M11 | Observability, Evals & Cost | [M11_observability_evals.md](modules/M11_observability_evals.md) |
| M12 | UI / Interface | [M12_ui.md](modules/M12_ui.md) |
| M13 | Packaging & Distribution | [M13_packaging.md](modules/M13_packaging.md) |
| M14 | Optional Modules | [M14_optional_modules.md](modules/M14_optional_modules.md) |

---

## 3.1 Existing projects (reference ke liye dekhna)

| Project | Kya karta hai | Hum alag kaise |
|---|---|---|
| **Open Interpreter** | LLM ko code run karne deta hai, powerful par risky | Hum allow-list tools + approval use karte hain |
| **Claude Computer Use / OpenAI Operator** | Screen dekh ke click karte hain | Pehle API/URL-based tools, screen control last resort |
| **Home Assistant (Assist), Rhasspy, Mycroft** | Wake word -> intent -> skill voice pipeline | Hamara focus LLM agent + evals + guardrails |
| **MCP servers** (filesystem, browser, Gmail) | Ready-made standard tool servers | Baad mein use ya apne tools wrap karenge |

**Hamara differentiator:** local, free, safe, config-driven (Ollama <-> Claude), evals + guardrails ke saath.

---

## 3.2 Hardware Benchmarks (Phase 1 mein measure karna)

Laptop CPU-only hai, isliye numbers asli measure karne hain, andaaza nahi:
- Qwen3 4B vs 8B: tokens/sec, tool-call latency, tool-call accuracy.
- faster-whisper `base` vs `small`: transcription time + accuracy (English vs Hindi).
- Total voice round-trip (wake word -> response) target: **< 8 sec** (fast path < 2 sec).
- RAM usage jab LLM + Whisper + TTS saath chalein (target < 9 GB).

Ye table README/resume mein jaayegi.

---

## 4. Tech Stack Summary

| Area | Choice |
|---|---|
| Language | Python 3.12 |
| Package mgr | uv |
| Config | Pydantic Settings + YAML + .env |
| LLM (local) | Ollama + Qwen3 4B |
| LLM (cloud, optional) | Anthropic SDK (Claude) |
| Agent | Plain ReAct -> LangGraph |
| DB | SQLite (+SQLAlchemy) |
| Vector | ChromaDB + local embeddings |
| Voice | openWakeWord, Silero VAD, faster-whisper, Piper |
| Scheduler | APScheduler |
| File search | Everything (voidtools) |
| Google | Official API client + OAuth |
| CLI/UI | typer, rich, pystray (+ optional FastAPI, Telegram) |
| Quality | pytest, ruff, pre-commit, GitHub Actions |
| Observability | structlog, Langfuse (optional), custom evals |

---

## 5. Build Order (Phases)

Har phase ke end mein kuch **chalta hua** dikhna chahiye.

| Phase | Module | Deliverable | Interview concept |
|---|---|---|---|
| **1** | M1 + M2 + M3 (plain loop) | CLI chat, Ollama se tool call (`get_time`) | Tool calling, provider abstraction |
| **2** | M5 (PC skills) + M4 | "VLC mein X chalao" text se chale | Tool design, latency optimization |
| **3** | M6 | Permission tiers + audit log | Guardrails, human-in-the-loop |
| **4** | M3 (LangGraph) | Agent LangGraph pe, approval via interrupt | State machines, checkpointing |
| **5** | M8 | Voice se same commands | Streaming, latency budgets |
| **6** | M7 + M9 | Memory, reminders, morning brief | Memory architectures, proactive agents |
| **7** | M10 | Gmail/Calendar approval ke saath | OAuth, secure integration |
| **8** | M11 | Evals + tracing + cost report | Evals, observability |
| **9** | M13 + docs | Installer, README, demo video | Packaging, communication |
| **10** | M14 | Optional modules, MCP wrap | RAG, MCP |

---

## 6. Risks

| Risk | Mitigation |
|---|---|
| CPU pe LLM slow | Fast path, chhota model, streaming, Claude fallback via config |
| Chhota model galat tool chune | Simple tools, strict schemas, evals, retry on invalid JSON |
| Hinglish STT weak | Pehle English, phir model size/`initial_prompt` tune |
| RAM tight (LLM+Whisper+TTS) | Models lazy-load, `base` Whisper, 4B LLM |
| Python 3.14 compat | 3.12 venv |
| Scope creep | Phase-by-phase, optional modules last |
| Dangerous action | Tiers + approval + audit log + allow-list |

---

## 7. Resume Angle (draft)

> Built **JARVIS**, a local-first voice-controlled AI assistant (Python, LangGraph, Ollama/Claude via config). Implemented tool-calling agent with permission tiers + human-in-the-loop approvals, hybrid rule/LLM routing (X% latency reduction), persistent memory (SQLite + ChromaDB), Gmail/Calendar integration, and an eval harness achieving Y% tool-selection accuracy across 3 models. Fully offline, zero-cost.

(X, Y baad mein real numbers se bharenge.)

---

## 8. Open Decisions

- [ ] Config-driven LLM switching (Ollama <-> Claude) **confirmed requirement**: provider/model sirf `config.yaml` se badle, code nahi.
- [ ] Telegram rakhna hai ya sirf voice + CLI?
- [ ] SQLAlchemy ya raw sqlite3?
- [ ] Hindi/Hinglish voice support kitna zaroori?
- [ ] Langfuse ya simple SQLite tracing?
- [ ] Project ka final naam (JARVIS trademark-ish, repo ke liye alag naam sochna?)
