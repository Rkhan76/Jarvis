"""Text-based wake word: only act on speech that starts with "Jarvis".

Whisper transcribes everything it hears. This checks the *text*: the utterance
must begin with the wake word (optionally after "hey" / "ok"), and the wake word
is stripped so the agent only sees the command.

    "Hey Jarvis, play Madagascar 2"  ->  "play Madagascar 2"
    "Jarvis"                         ->  ""        (woken, but no command yet)
    "it's a lot of full toner"       ->  None      (ignored)

Whisper often mishears the name ("Jervis", "Japanese", "Service"), so a fuzzy
match plus a configurable alias list is used. This costs one Whisper run per
utterance; a dedicated audio wake word model (openWakeWord) can replace it later.
"""

import re
from difflib import SequenceMatcher

# Words people say before the name: "hey jarvis", "ok jarvis"
GREETINGS = frozenset({"hey", "hi", "hello", "ok", "okay", "yo"})


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def _is_wake_word(
    word: str, wake_word: str, aliases: frozenset[str], fuzzy_cutoff: float
) -> bool:
    if word == wake_word or word in aliases:
        return True
    return SequenceMatcher(None, word, wake_word).ratio() >= fuzzy_cutoff


def strip_wake_word(
    text: str,
    wake_word: str = "jarvis",
    aliases: list[str] | tuple[str, ...] = (),
    fuzzy_cutoff: float = 0.8,
) -> str | None:
    """Return the command after the wake word, "" if only the wake word was said,
    or None if the utterance does not start with the wake word."""
    wake = wake_word.lower()
    alias_set = frozenset(a.lower() for a in aliases)

    # Walk over the original text so the command keeps its casing and punctuation.
    matches = list(re.finditer(r"[A-Za-z0-9']+", text))
    position = 0
    if position < len(matches) and matches[position].group().lower() in GREETINGS:
        position += 1
    if position >= len(matches):
        return None
    if not _is_wake_word(
        matches[position].group().lower(), wake, alias_set, fuzzy_cutoff
    ):
        return None

    rest = text[matches[position].end() :]
    return rest.lstrip(" ,.:;-!?").strip()
