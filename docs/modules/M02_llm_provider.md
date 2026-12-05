# M2. LLM Provider Layer

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Ek common interface jiske peeche Ollama ya Claude (ya aur) chal sake. **Confirmed requirement:** provider/model sirf `config.yaml` se badle, code nahi.

## Implementation
- Interface: `LLMProvider.chat(messages, tools, **opts) -> LLMResponse` (text + tool_calls + usage).
- Implementations: `OllamaProvider`, `AnthropicProvider` (baad mein OpenAI/Gemini jaise adapters).
- **Providers aur roles alag** (config mein):
  - `llm.providers`: available models (`local` = Ollama, `claude` = Anthropic, ...).
  - `llm.roles`: `default` (simple/medium), `complex` (multi-step, reasoning, email summary), `fallback` (local fail hone par).
  - Sirf Claude use karna ho to `roles.default: claude`. Sirf local ho to `allow_remote: false`.
- **Model routing:** router ([M4](M04_router.md)) task ke hisaab se role chunta hai; `ProviderPool.get(role)` sahi provider deta hai.
- **Escalation:** local model `escalate_after_failures` baar galat tool call/invalid JSON de to request `complex` role pe chali jaati hai.
- Tool schemas ek internal format mein, har provider ke liye convert.
- Token usage + latency + **provider/role ke hisaab se cost** har call pe record (remote calls alag ginti).

## Privacy
Complex role remote hai, to us task ka data (jaise email content) Claude ko jaata hai. `allow_remote: false` se sab local rahega. Zarurat pade to baad mein `allow_remote_for: [task types]` jaisa opt-in list jod sakte hain.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **Apni chhoti provider interface** (Adapter pattern) | Design pattern seekhne ko milta hai, interview mein explain kar sakte ho, dependency kam | **LiteLLM**: kaam ka hai par abstraction ke peeche sab chhup jaata hai, seekhna kam. Baad mein swap kar sakte ho |
| **Ollama** | Windows pe install easy, tool calling support, OpenAI-compatible API, free | llama.cpp direct: setup mushkil; LM Studio: GUI accha par automation/headless kam; vLLM: GPU chahiye |
| **Qwen3 4B** (default) | Chhote models mein tool calling accha, CPU pe chalta hai | Llama 3.2 3B: tool calling kamzor; 8B+: CPU pe bahut slow (optional) |
| **Anthropic SDK** (cloud option) | Claude/tool-use ka experience, best accuracy | OpenAI: dono support baad mein ho sakte hain |

## Hardware note
CPU-only laptop (i5-1145G7, 15.7 GB RAM): 4B ~8-15 tok/s, 8B ~3-6 tok/s. Phase 1 mein asli benchmark karna hai (see [benchmarks](../PROJECT_PLAN.md#32-hardware-benchmarks-phase-1-mein-measure-karna)).

## Deliverable
Config mein ek line badalke Ollama <-> Claude switch ho, usage/latency log ho.
