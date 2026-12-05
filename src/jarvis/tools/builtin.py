"""Built-in tools. Apps come from config, so adding one needs no code change."""

import os
import re
import shutil
import subprocess
from datetime import datetime

from jarvis.config import Settings
from jarvis.tools.base import Tool, ToolError, ToolRegistry

_DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
    subprocess, "CREATE_NEW_PROCESS_GROUP", 0
)


def _get_time() -> str:
    return datetime.now().strftime("%A, %d %B %Y, %I:%M %p")


def _resolve_app(settings: Settings, app: str) -> str:
    entry = settings.apps.get(app.strip().lower())
    if entry is None:
        known = ", ".join(settings.apps) or "none configured"
        raise ToolError(f"unknown app '{app}'. Known apps: {known}")
    path = os.path.expandvars(entry.path)  # supports %LOCALAPPDATA% etc.
    resolved = path if os.path.isfile(path) else shutil.which(path)
    if resolved is None:
        raise ToolError(f"'{app}' is configured but not found at: {path}")
    return resolved


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def search_media(settings: Settings, query: str, limit: int = 5) -> list[str]:
    """Video files whose name has every query word as a whole word, shortest name first."""
    wanted = _words(query)
    if not wanted:
        return []
    extensions = {e.lower() for e in settings.media.extensions}
    found: list[tuple[int, str]] = []
    for folder in settings.media.folders:
        for root, _dirs, files in os.walk(os.path.expandvars(folder)):
            for name in files:
                if os.path.splitext(name)[1].lower() not in extensions:
                    continue
                name_words = set(_words(name))  # whole words: "2" must not match "2005"
                if all(word in name_words for word in wanted):
                    found.append((len(name), os.path.join(root, name)))
    found.sort()
    return [path for _len, path in found[:limit]]


def _launch(executable: str, *args: str) -> None:
    # Argument list, never a shell string: the target cannot inject commands.
    subprocess.Popen(
        [executable, *args],
        creationflags=_DETACHED,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def build_registry(settings: Settings) -> ToolRegistry:
    def open_app(app: str, target: str = "") -> str:
        exe = _resolve_app(settings, app)
        _launch(exe, *([target] if target else []))
        return f"Opened {app}" + (f" with {target}" if target else "")

    def open_url(url: str, app: str = "brave") -> str:
        if not url.startswith(("http://", "https://")):
            raise ToolError("url must start with http:// or https://")
        exe = _resolve_app(settings, app)
        _launch(exe, url)
        return f"Opened {url} in {app}"

    def find_media(query: str) -> str:
        matches = search_media(settings, query)
        if not matches:
            folders = ", ".join(settings.media.folders) or "none configured"
            raise ToolError(f"no video matching '{query}' in: {folders}")
        return "Matches (best first):\n" + "\n".join(matches)

    def play_media(query: str, app: str = "vlc") -> str:
        matches = search_media(settings, query)
        if not matches:
            folders = ", ".join(settings.media.folders) or "none configured"
            raise ToolError(f"no video matching '{query}' in: {folders}")
        exe = _resolve_app(settings, app)
        _launch(exe, matches[0])
        out = f"Playing {os.path.basename(matches[0])} in {app}"
        if len(matches) > 1:
            out += f" ({len(matches) - 1} other match(es) exist)"
        return out

    registry = ToolRegistry()
    registry.register(
        Tool(
            name="play_media",
            description=(
                "Find a movie or episode by name in the user's video folders and play it "
                "in a media player (default vlc). Use this whenever the user asks to play "
                "or watch something."
            ),
            func=play_media,
            parameters={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "words from the title, e.g. 'madagascar 2'",
                    },
                    "app": {"type": "string", "description": "player app, default vlc"},
                },
                "required": ["query"],
            },
        )
    )
    registry.register(
        Tool(
            name="find_media",
            description=(
                "Only LIST matching video files (does not play anything). Use it to answer "
                "'do I have X?'. To play something, use play_media instead."
            ),
            func=find_media,
            parameters={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "words from the title, e.g. 'madagascar 2'",
                    }
                },
                "required": ["query"],
            },
        )
    )
    registry.register(
        Tool(
            name="get_time",
            description="Get the current date and time.",
            func=_get_time,
        )
    )
    registry.register(
        Tool(
            name="open_app",
            description=(
                "Open an application on the PC, optionally with a file or URL to open in it. "
                f"Known apps: {', '.join(settings.apps)}."
            ),
            func=open_app,
            parameters={
                "type": "object",
                "properties": {
                    "app": {"type": "string", "description": "app name, e.g. vlc"},
                    "target": {
                        "type": "string",
                        "description": "optional file path or URL to open in the app",
                    },
                },
                "required": ["app"],
            },
        )
    )
    registry.register(
        Tool(
            name="open_url",
            description="Open a web page (http/https) in the browser.",
            func=open_url,
            parameters={
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "full http(s) URL"},
                    "app": {
                        "type": "string",
                        "description": "browser app name, default brave",
                    },
                },
                "required": ["url"],
            },
        )
    )
    return registry
