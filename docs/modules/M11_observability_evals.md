# M11. Observability, Evals & Cost

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Pata chale agent kya kar raha hai, kitna accha hai, kitna time/token lag raha hai.

## Implementation
- Structured logs + per-request trace id.
- Metrics: latency (STT/LLM/tool/TTS), tokens, fast-path hit rate.
- **Langfuse** (self-hosted/free) ya simple SQLite traces + dashboard.
- **Evals:** 30-50 test conversations (`evals/cases.yaml`): input -> expected tool + args. Runner accuracy report banata hai; CI mein regression check.
- **Model comparison:** Qwen3 4B vs 8B vs Claude (accuracy/latency table, resume ke liye).

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **Custom eval harness + pytest** | Samajh aata hai, lightweight | DeepEval/Ragas: RAG metrics ke liye accha, tool-selection ke liye overkill (RAG module mein dekhenge) |
| **Langfuse** | Open-source tracing standard | LangSmith: cloud/paid limits; sirf logs: tracing view nahi |

## Deliverable
`jarvis eval` command accuracy report de; har model ka comparison table.
