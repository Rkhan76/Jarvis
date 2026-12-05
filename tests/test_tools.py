"""Tool registry and built-in tool tests. No real app is ever launched."""

import pytest

from jarvis.config import AppEntry, Settings
from jarvis.llm.base import ToolCall
from jarvis.tools import Tool, ToolError, ToolRegistry, build_registry, builtin


def make_settings(tmp_path) -> Settings:
    exe = tmp_path / "fake.exe"
    exe.write_text("")
    return Settings.model_validate(
        {
            "llm": {
                "providers": {
                    "local": {"type": "ollama", "model": "m", "host": "http://x"}
                },
                "roles": {"default": "local", "complex": "local", "fallback": "local"},
            },
            "apps": {
                "vlc": AppEntry(path=str(exe)).model_dump(),
                "ghost": {"path": str(tmp_path / "missing.exe")},
            },
        }
    )


@pytest.fixture
def launched(monkeypatch):
    calls: list[tuple] = []
    monkeypatch.setattr(
        builtin, "_launch", lambda exe, *args: calls.append((exe, args))
    )
    return calls


def call(registry, name, **args) -> str:
    return registry.run(ToolCall(name=name, arguments=args))


# ---------------------------------------------------------------- registry
def test_registry_exposes_specs_and_rejects_duplicates():
    reg = ToolRegistry()
    reg.register(Tool(name="t", description="d", func=lambda: "ok"))
    assert [s.name for s in reg.specs()] == ["t"]
    with pytest.raises(ValueError):
        reg.register(Tool(name="t", description="d", func=lambda: "ok"))


def test_unknown_tool_returns_error_text():
    assert "unknown tool" in call(ToolRegistry(), "nope")


def test_missing_and_unexpected_arguments_are_reported():
    reg = ToolRegistry()
    reg.register(
        Tool(
            name="t",
            description="d",
            func=lambda a: a,
            parameters={"type": "object", "properties": {"a": {}}, "required": ["a"]},
        )
    )
    assert "missing argument" in call(reg, "t")
    assert "unexpected argument" in call(reg, "t", a="x", b="y")


def test_tool_error_and_crash_become_text_not_exceptions():
    def boom():
        raise ToolError("no vlc")

    def crash():
        raise RuntimeError("bug")

    reg = ToolRegistry()
    reg.register(Tool(name="boom", description="d", func=boom))
    reg.register(Tool(name="crash", description="d", func=crash))
    assert call(reg, "boom") == "Error: no vlc"
    assert "RuntimeError" in call(reg, "crash")


# ---------------------------------------------------------------- built-ins
def test_get_time_returns_text(tmp_path):
    assert call(build_registry(make_settings(tmp_path)), "get_time")


def test_open_app_launches_with_target(tmp_path, launched):
    reg = build_registry(make_settings(tmp_path))
    out = call(reg, "open_app", app="VLC", target="movie.mkv")
    assert "Opened VLC" in out
    assert launched[0][1] == ("movie.mkv",)


def test_open_app_unknown_and_missing_binary(tmp_path, launched):
    reg = build_registry(make_settings(tmp_path))
    assert "Known apps: vlc, ghost" in call(reg, "open_app", app="spotify")
    assert "not found" in call(reg, "open_app", app="ghost")
    assert launched == []


def test_open_url_only_allows_http(tmp_path, launched):
    reg = build_registry(make_settings(tmp_path))
    assert "http" in call(reg, "open_url", url="file:///etc/passwd", app="vlc")
    assert launched == []
    assert "Opened https://youtube.com" in call(
        reg, "open_url", url="https://youtube.com", app="vlc"
    )


# ---------------------------------------------------------------- find_media
def media_settings(tmp_path) -> Settings:
    movies = tmp_path / "movies"
    (movies / "sub").mkdir(parents=True)
    for name in (
        "Madagascar (2005) HD.mkv",
        "sub/Madagascar 2 - Escape 2 Africa (2008).mp4",
        "Inception.2010.1080p.mkv",
        "notes.txt",
    ):
        (movies / name).write_text("")
    settings = make_settings(tmp_path)
    return Settings.model_validate(
        {**settings.model_dump(), "media": {"folders": [str(movies)]}}
    )


def test_find_media_matches_all_words_ignoring_case_and_punctuation(tmp_path):
    reg = build_registry(media_settings(tmp_path))
    out = call(reg, "find_media", query="INCEPTION")
    assert "Inception.2010.1080p.mkv" in out
    assert "Madagascar" not in out


def test_find_media_prefers_shorter_name_and_skips_non_video(tmp_path):
    reg = build_registry(media_settings(tmp_path))
    lines = call(reg, "find_media", query="madagascar").splitlines()[1:]
    assert lines[0].endswith("Madagascar (2005) HD.mkv")
    assert len(lines) == 2  # both Madagascar films, no notes.txt


def test_find_media_all_words_must_match(tmp_path):
    reg = build_registry(media_settings(tmp_path))
    out = call(reg, "find_media", query="madagascar 2")
    assert "Escape 2 Africa" in out and "(2005)" not in out


def test_find_media_no_match_is_an_error_text(tmp_path):
    reg = build_registry(media_settings(tmp_path))
    assert call(reg, "find_media", query="titanic").startswith("Error: no video")


def test_play_media_finds_and_launches_in_one_step(tmp_path, launched):
    reg = build_registry(media_settings(tmp_path))
    out = call(reg, "play_media", query="inception")
    assert "Playing Inception.2010.1080p.mkv in vlc" in out
    _exe, args = launched[0]
    assert args[0].endswith(
        "Inception.2010.1080p.mkv"
    )  # the path is passed to the player


def test_play_media_reports_when_nothing_found_and_launches_nothing(tmp_path, launched):
    reg = build_registry(media_settings(tmp_path))
    assert call(reg, "play_media", query="titanic").startswith("Error: no video")
    assert launched == []


def test_play_media_mentions_other_matches(tmp_path, launched):
    reg = build_registry(media_settings(tmp_path))
    assert "1 other match" in call(reg, "play_media", query="madagascar")
