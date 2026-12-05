# M5. Skills / Tools

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Wo kaam jo assistant kar sakta hai. Har tool = ek function + schema + permission tier.

## Implementation
- Decorator `@tool(name, tier="safe|confirm|blocked", schema=PydanticModel)`.
- Registry: tools auto-discover.
- Tools chhote aur single-purpose, clear description (chhote LLM ke liye zaroori).
- Naya skill = ek file + decorator.

## Skills Catalog (categories)

Possibilities endless hain, isliye har command ke liye alag code nahi; skills ko categories aur **generic tools** mein baanto.

| Category | Example commands | Tools (chhote, generic) | Tier |
|---|---|---|---|
| **Apps & Files** | "File VS Code mein kholo", "VLC mein movie chalao" | `find_file`, `open_app`, `open_in_app(path, app)` | safe |
| **Browser** | "Brave pe ye search karo", "YouTube pe ye video lagao" | `open_url`, `web_search`, `youtube_play(query)` | safe |
| **Email** | "Kaun kaun se mail aaye? Summary do" | `get_unread`, `summarize_emails`, `draft_reply`, `send_email` | read/draft safe, send **confirm** |
| **System** | volume, brightness, lock, screenshot | `set_volume`, `take_screenshot`, `lock_screen` | safe / confirm (shutdown, delete) |
| **Info** | time, weather, news | `get_time`, `get_weather` | safe |
| **Productivity** | reminders, calendar, notes | `set_reminder`, `create_event`, `add_note` | safe / confirm (event invite) |
| **Memory** | "Mujhe ye yaad rakhna" | `remember_fact`, `recall` | safe |

## Design principles
- **Generic tool + config mapping**, na ki `open_vlc`, `open_vscode`, `open_brave` jaise 20 alag tools. Ek `open_app(app, target)` tool; `app` ka mapping `config.yaml` mein (`brave`, `code`, `vlc`...). Naya app jodna = config ki ek line. Chhote LLM ko kam tools mein sahi chunna aasaan hota hai.
- Har tool single-purpose, clear description, strict Pydantic schema.

## Hard cases aur approach
- **"YouTube pe ye video chalao":** pehle URL-based approach (`youtube.com/results?search_query=...` ya `yt-dlp` se pehla result ka URL nikaal ke browser mein kholna). Playwright se UI click karna fragile hai, last resort.
- **"Email kholke batao":** Gmail UI nahi, **Gmail API** use karo (fast, secure, reliable). Browser se padhna galat approach.
- **Browser choice (Brave):** default browser path/config mein, `open_url(url, browser="brave")`.

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **Everything (voidtools) CLI** | Windows pe instant file search | `os.walk`/`glob`: lakhon files pe slow; Windows Search API: complex |
| **subprocess + os.startfile** | VLC/apps launch simple | pyautogui UI clicking: fragile; last resort |
| **Pydantic tool schemas** | Auto JSON schema, validation | Manual dict schema: error-prone |
| **MCP (baad mein)** | Tools ko standard server bana sakte hain, hot skill | Abhi seedha functions: pehle basics, MCP Phase 10 mein wrap karenge |

## Deliverable
Phase 2 ke pehle 6 skills: `find_file`, `open_app`, `open_url`, `web_search`, `youtube_play`, `get_time`.
