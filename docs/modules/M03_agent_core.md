# M3. Agent Core (loop + LangGraph)

[< Back to plan](../PROJECT_PLAN.md)

## Kya
LLM ka decision loop: sochna -> tool call -> result dekhna -> jawab.

## Implementation
- Phase 1: **plain ReAct loop** haath se likho (samajhne ke liye).
- Phir **LangGraph** mein migrate: nodes = `plan`, `call_tool`, `guardrail`, `approval`, `respond`.
- State = Pydantic model (messages, pending_action, user_context).
- **Checkpointing** (SQLite) + `interrupt()` se human-in-the-loop approval.
- Max steps limit (infinite loop se bachne ke liye).
- Invalid JSON/tool args pe retry with error feedback.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **LangGraph** | Industry mein agent workflows ka standard, approval/interrupt built-in, Project 4 ka experience | LangChain AgentExecutor: deprecated direction; CrewAI/AutoGen: multi-agent role-play pe focus, mujhe control chahiye; sirf plain loop: approval/persistence khud banana padega |
| **Pehle haath se loop** | Andar kya hota hai samajh aata hai | Seedha framework: black box ban jaata hai |
| **Pydantic state** | Typed, validated | Dict: errors chhup jaate hain |

## Deliverable
Phase 1: CLI chat jo tool call kare. Phase 4: same agent LangGraph pe, approval interrupt ke saath.
