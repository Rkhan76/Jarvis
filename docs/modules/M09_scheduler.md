# M9. Scheduler & Proactive Features

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Reminders, subah ka brief, periodic checks. Jab tak laptop on hai tab tak chalega.

## Implementation
- **APScheduler** + SQLite jobstore (restart ke baad bhi jobs bachein).
- **Catch-up on startup:** laptop band tha to missed reminders pe notify.
- Notification: Windows toast (`winotify`/`plyer`) + TTS.
- Morning brief: calendar + unread mails + reminders -> LLM summary.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **APScheduler** | Python-native, persistent jobstore | Celery: broker (Redis) chahiye, overkill; cron/Task Scheduler: Python state se alag; `schedule` lib: persistence nahi |

## Deliverable
Reminder set karo, app restart karo, tab bhi time pe bole; subah ka brief.
