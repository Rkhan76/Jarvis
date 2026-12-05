# M7. Memory

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Short-term (conversation), long-term (profile facts), semantic (documents/past).

## Implementation
- **SQLite** (`sqlite3`/**SQLAlchemy**): `profile`, `conversations`, `messages`, `reminders`, `audit_log`.
- Conversation summarization: N messages ke baad purana summary mein compress.
- Profile facts: LLM se extract -> `remember_fact` tool (naam, family, salary date...).
- Vector memory: **ChromaDB** (local) + local embeddings (`nomic-embed-text` via Ollama ya `sentence-transformers`).

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **SQLite** | Zero-config, ek file, installable | Supabase/Postgres: account + internet chahiye, "free local" ke against |
| **ChromaDB** | Local, Python-native, Project 3 ka experience | pgvector: Postgres chahiye; FAISS: persistence/metadata khud; Qdrant: server alag |
| **SQLAlchemy** | Migrations/ORM, industry standard | Raw SQL: chhote project ke liye chalega (open decision) |
| **Local embeddings** | Free, offline | OpenAI embeddings: paid + cloud |

## Deliverable
Assistant naam, preferences yaad rakhe, restart ke baad bhi; lambi conversation summarize ho.
