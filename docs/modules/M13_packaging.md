# M13. Packaging & Distribution

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Koi bhi laptop pe install karke chala sake.

## Implementation
- `pipx install` / `uv tool install`, ya Windows installer (**PyInstaller** + Inno Setup) baad mein.
- **First-run wizard:** Ollama check, model pull, mic test, optional keys.
- Docker sirf dev/CI ke liye (mic/desktop control container mein mushkil).
- GitHub Actions: lint + tests + evals.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **pipx/uv tool** | Python devs ke liye easy | Docker-only: mic aur PC control host se kat jaata hai |
| **PyInstaller** (later) | Non-dev users ke liye exe | cx_Freeze: kam popular; Nuitka: complex |

## Deliverable
Fresh laptop pe 1 command + wizard se assistant chal jaye.
