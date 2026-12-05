"""Command line interface:  uv run jarvis <command>

uv run jarvis chat            # talk to the model (keyboard)
uv run jarvis chat --role complex
uv run jarvis info            # show which providers and roles are configured
"""

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from jarvis.agent import SYSTEM_PROMPT as AGENT_PROMPT
from jarvis.agent import run_agent
from jarvis.config import load_settings
from jarvis.core.text_input import parse_line
from jarvis.llm import ROLES, ChatMessage, LLMError, ToolCall, Usage, create_provider
from jarvis.tools import build_registry

app = typer.Typer(
    help="Jarvis: local-first personal AI assistant", no_args_is_help=True
)
console = Console()

SYSTEM_PROMPT = (
    "You are Jarvis, a concise personal assistant running on the user's laptop. "
    "Answer briefly and clearly."
)


def _usage_line(u: Usage) -> str:
    return (
        f"{u.completion_tokens} tokens | {u.tokens_per_second:.1f} tok/s | "
        f"{u.total_seconds:.1f}s total"
    )


@app.command()
def info() -> None:
    """Show the configured providers and which role uses which."""
    llm = load_settings().llm

    providers = Table(title="Providers")
    for col in ("name", "type", "model"):
        providers.add_column(col)
    for name, p in llm.providers.items():
        providers.add_row(name, p.type, p.model)
    console.print(providers)

    roles = Table(title="Roles")
    roles.add_column("role")
    roles.add_column("provider")
    for role in ROLES:
        roles.add_row(role, getattr(llm.roles, role))
    console.print(roles)
    console.print(f"allow_remote: {llm.allow_remote}")


@app.command()
def chat(
    role: str = typer.Option(
        "default", help="which role to talk to: default | complex | fallback"
    ),
    stream: bool = typer.Option(
        True, "--stream/--no-stream", help="print the answer as it is generated"
    ),
) -> None:
    """Chat with the configured model from the keyboard."""
    if role not in ROLES:
        raise typer.BadParameter(f"role must be one of {', '.join(ROLES)}")

    try:
        provider = create_provider(load_settings().llm, role)  # type: ignore[arg-type]
    except NotImplementedError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(1) from e

    console.print(
        f"[dim]{provider.name} / {provider.model}   (/clear resets, /quit exits)[/dim]\n"
    )
    history = [ChatMessage(role="system", content=SYSTEM_PROMPT)]

    while True:
        try:
            line = console.input("[bold green]you>[/bold green] ")
        except (EOFError, KeyboardInterrupt):
            console.print()
            break

        command = line.strip().lower()
        if command in ("/quit", "/exit", "quit", "exit"):
            break
        if command == "/clear":
            history = history[:1]
            console.print("[dim]conversation cleared[/dim]")
            continue

        message = parse_line(line)  # InputMessage, or None for a blank line
        if message is None:
            continue
        history.append(ChatMessage(role="user", content=message.text))

        try:
            console.print("[bold cyan]jarvis>[/bold cyan] ", end="")
            if stream:
                parts: list[str] = []
                usage = None
                for chunk in provider.stream(history):
                    parts.append(chunk.text)
                    console.print(chunk.text, end="", markup=False, highlight=False)
                    usage = chunk.usage or usage
                console.print()
                answer = "".join(parts)
            else:
                response = provider.chat(history)
                answer, usage = response.text, response.usage
                console.print(answer, markup=False, highlight=False)
        except LLMError as e:
            console.print(f"\n[red]{e}[/red]")
            history.pop()  # drop the user message that got no answer
            continue

        history.append(ChatMessage(role="assistant", content=answer))
        if usage:
            console.print(f"[dim]{_usage_line(usage)}[/dim]\n")


def _setup_agent(role: str):
    """Load config, build the provider and the tool registry for an agent session."""
    if role not in ROLES:
        raise typer.BadParameter(f"role must be one of {', '.join(ROLES)}")
    settings = load_settings()
    try:
        provider = create_provider(settings.llm, role)  # type: ignore[arg-type]
    except NotImplementedError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(1) from e
    return settings, provider, build_registry(settings)


def _show_tool(call: ToolCall, output: str) -> None:
    line = f"  tool> {call.name}({call.arguments}) -> {output}"
    console.print(f"[yellow]{escape(line)}[/yellow]")


def _agent_turn(settings, provider, registry, history, text: str) -> str | None:
    """Run one user turn through the agent loop, print the answer and return it.

    Returns None if the model failed (the error has already been printed)."""
    turn_start = len(history)
    history.append(ChatMessage(role="user", content=text))
    try:
        result = run_agent(
            provider,
            registry,
            history,
            max_steps=settings.agent.max_steps,
            on_tool=_show_tool,
        )
    except LLMError as e:
        console.print(f"[red]{e}[/red]")
        del history[turn_start:]  # drop the half-finished turn
        return None

    console.print("[bold cyan]jarvis>[/bold cyan] ", end="")
    console.print(result.answer, markup=False, highlight=False)
    console.print(
        f"[dim]{result.steps} model call(s) | {_usage_line(result.usage)}[/dim]\n"
    )
    return result.answer


@app.command()
def agent(
    role: str = typer.Option("default", help="default | complex | fallback"),
) -> None:
    """Talk to Jarvis with tools enabled: it can open apps, check the time, etc."""
    settings, provider, registry = _setup_agent(role)
    console.print(
        f"[dim]{provider.name} / {provider.model} | tools: {', '.join(registry.names())}"
        f"   (/clear resets, /quit exits)[/dim]\n"
    )
    history = [ChatMessage(role="system", content=AGENT_PROMPT)]

    while True:
        try:
            line = console.input("[bold green]you>[/bold green] ")
        except (EOFError, KeyboardInterrupt):
            console.print()
            break

        command = line.strip().lower()
        if command in ("/quit", "/exit", "quit", "exit"):
            break
        if command == "/clear":
            history = history[:1]
            console.print("[dim]conversation cleared[/dim]")
            continue

        message = parse_line(line)
        if message is not None:
            _agent_turn(settings, provider, registry, history, message.text)


@app.command()
def voice(
    role: str = typer.Option("default", help="default | complex | fallback"),
    device: int | None = typer.Option(
        None, help="mic device index (see record --list-devices)"
    ),
    mute: bool = typer.Option(False, "--mute", help="do not speak the answers"),
) -> None:
    """Speak to Jarvis: mic -> speech detection -> Whisper -> agent -> answer."""
    import numpy as np  # heavy imports only when voice is actually used

    from jarvis.voice.listen import listen_once
    from jarvis.voice.record import SAMPLE_RATE
    from jarvis.voice.transcribe import Transcriber
    from jarvis.voice.tts import create_speaker
    from jarvis.voice.vad import StreamingVAD
    from jarvis.voice.wakeword import strip_wake_word

    settings, provider, registry = _setup_agent(role)
    vcfg = settings.voice
    speaker = None if mute else create_speaker(vcfg.tts)
    console.print("[dim]Loading speech models...[/dim]")
    vad = StreamingVAD()
    transcriber = Transcriber(settings.voice.stt)
    transcriber.transcribe(np.zeros(SAMPLE_RATE, dtype=np.float32))  # warm-up

    history = [ChatMessage(role="system", content=AGENT_PROMPT)]
    console.print(
        f"[dim]{provider.name} / {provider.model} | tools: {', '.join(registry.names())}[/dim]\n"
        f"Listening. Say '{vcfg.wake_word}, <command>' then pause. 'quit' or Ctrl+C to stop.\n"
    )
    try:
        while True:
            audio = listen_once(vad, settings.voice.vad, device)
            heard = transcriber.transcribe(audio.astype(np.float32) / 32768.0)
            message = heard.to_message()
            if message is None:
                console.print("[dim]  (nothing recognised)[/dim]")
                continue
            command = message.text
            if vcfg.require_wake_word:
                command = strip_wake_word(
                    message.text, vcfg.wake_word, vcfg.wake_aliases
                )
                if command is None:
                    console.print(
                        f"[dim]  ignored (no '{vcfg.wake_word}'): {escape(message.text)}[/dim]"
                    )
                    continue
                if command == "":
                    console.print(
                        f"[dim]  heard '{vcfg.wake_word}' but no command. "
                        f"Say it in one go: '{vcfg.wake_word}, open VLC'[/dim]"
                    )
                    if speaker:
                        speaker.speak("Yes? Say the command together with my name.")
                    continue
            console.print("[bold green]you (voice)>[/bold green] ", end="")
            console.print(command, markup=False, highlight=False)
            if command.lower().strip(" .!") in ("quit", "exit", "stop listening"):
                break
            answer = _agent_turn(settings, provider, registry, history, command)
            if speaker and answer:
                speaker.speak(answer)  # blocks; the mic is only opened again afterwards
    except KeyboardInterrupt:
        console.print()
    console.print("Bye.")


if __name__ == "__main__":
    app()
