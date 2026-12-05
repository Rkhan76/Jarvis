# M1. Project Foundation (config, packaging, logging)

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Project skeleton, config system, structured logging, dependency management.

## Implementation
- Python **3.12** venv (3.14 nahi, AI libs ka support abhi kam).
- `pyproject.toml` + **uv** for dependencies.
- `config/config.yaml` + `.env` (secrets). **Pydantic Settings** se load + validate.
- `structlog` ya standard `logging` (JSON logs).
- `pytest`, `ruff` (lint/format), `pre-commit`, GitHub Actions CI.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **uv** | Bahut fast, lockfile, modern standard | pip+requirements: lockfile nahi; poetry: slower, zyada complex |
| **Pydantic Settings** | Typed config + validation, industry standard | configparser/dict: validation nahi, bugs runtime pe |
| **YAML + .env** | Config readable, secrets alag | Sab .env mein: nested config (model, voice, permissions) ganda hota hai |
| **ruff** | Lint+format ek tool mein, fast | flake8+black: do tools, slower |

## Deliverable
`uv run jarvis --help` chale, config load ho, logs JSON mein aayein, CI green ho.
