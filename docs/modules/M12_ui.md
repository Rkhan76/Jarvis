# M12. UI / Interface

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Assistant se interact karne ka tareeka.

## Implementation
- Phase 1: **CLI** (`rich` + `typer`).
- System tray icon (`pystray`): status, mute, quit.
- Optional: Telegram bot (`python-telegram-bot`) remote access ke liye.
- Optional: chhota web UI (**FastAPI** + simple HTML) for logs/approvals.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **typer + rich** | Clean CLI, jaldi | argparse: verbose; GUI pehle: time waste |
| **pystray** | Background app feel | Electron/Tauri: heavy, Python se alag stack |
| **FastAPI (optional)** | Industry standard, future API/UI | Flask: async/typing support kam |
| **Telegram (optional)** | Phone se bhi control | WhatsApp API: paid/complex |

## Deliverable
CLI chat, tray icon se mute/quit.
