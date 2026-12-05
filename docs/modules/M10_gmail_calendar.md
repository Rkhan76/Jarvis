# M10. Gmail & Calendar Integration

[< Back to plan](../PROJECT_PLAN.md)

## Kya
Mail padhna, summary, draft, send (approval ke saath), calendar events.

## Implementation
- Google Cloud project + Gmail/Calendar API; user apna `credentials.json` dalega (guide README mein).
- OAuth (installed-app flow), token local encrypted/`keyring` mein.
- Scopes minimum rakho (readonly + compose; send alag).
- `send_email` hamesha `confirm` tier.
- Email body = untrusted data (prompt injection defense, see [M6](M06_safety.md)).

## Tech choices
| Choice | Kyun | Alternative aur kyun nahi |
|---|---|---|
| **Official Google API client** | Stable, OAuth proper | IMAP/SMTP + app password: kam secure, calendar nahi |
| **User ka apna credentials.json** | Google verification (weeks) se bachte hain | Shared OAuth app: verification/security review chahiye |
| **keyring** | OS credential store | Plain file token: leak risk |

## Deliverable
"Kaun se mail aaye, summary do", "is mail ka reply draft karo", send sirf approval ke baad.
