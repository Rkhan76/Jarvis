# M4. Router + Fast Path

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Simple commands LLM ke bina turant chalein; complex wale agent ko jayein. CPU pe LLM 10-20 sec leta hai, isliye ye zaroori hai.

## Simple vs complex kaise tay hota hai
**Simple** = intent pehle se pata, slots clear, ek tool call mein kaam ho jaaye (chhota sentence hona zaroori nahi). Complex = intent unclear, multi-step, memory ya reasoning chahiye. **Principle:** jab shak ho to LLM ko bhejo (galat fast-path match galat action karwata hai).

## Teen level routing
| Router ka faisla | Kaun chalega |
|---|---|
| Simple, clear command (rule/similarity match, high confidence) | **Fast path**, bina LLM ke |
| Medium (ek tool, thoda samajhna) | **`default` role** (local Ollama) |
| Complex (multi-step, summary, reasoning) | **`complex` role** (Claude) |

Complexity signals: "aur", "phir", "jo" jaise multi-step words; email summary/draft jaisa task type; local model ke repeated failures pe auto-escalation ([M2](M02_llm_provider.md)).

## Implementation
- Layer 1: regex/keyword rules with slots (`(?P<app>vlc|brave).*(chalao|play)`), Hindi + English variants. Confidence > threshold to fast path.
- Layer 2 (optional): embedding similarity (har intent ke 10-20 example sentences) ya chhota classifier model (Qwen3 0.6B/1.7B). Evals se tay hoga, andaaze se nahi.
- Layer 3: Agent (LLM), role complexity ke hisaab se.
- Fast-path handler ke 3 states: `ok / ambiguous / failed`. Ambiguous (jaise 3 matching movies) pe user se pucho ya agent ko escalate karo.
- Router ke decisions log hon (fast-path hit rate, accuracy metric).
- Fast path bhi guardrail se hokar jaata hai (permission skip nahi hoti).

```python
def route(text):
    r = rules.match(text)
    if r and r.confidence > 0.9:
        return FastPath(r.intent, r.slots)
    e = embed_classifier.predict(text)        # optional
    if e.score > 0.85 and slots_complete(e):
        return FastPath(e.intent, e.slots)
    return Agent(text, role=complexity(text))  # default | complex
```

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **Rules + embeddings** | Rules <50ms vs LLM 10s+. Latency/cost optimization ek real industry concern | Har command LLM se: bahut slow; fine-tuned classifier: overkill |
| **rapidfuzz** (fuzzy match) | Bolne mein galti/accent handle | Exact match: voice STT ki galtiyan pakad nahi paata |

## Deliverable
"Volume badhao" / "VLC mein X chalao" < 2 sec mein, LLM ke bina.
