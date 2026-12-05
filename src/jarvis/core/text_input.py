"""Keyboard input source: reads a line and wraps it in an InputMessage.

Run (prints each message as the agent would receive it):
    uv run python -m jarvis.core.text_input
Type `quit` or press Ctrl+C to exit.
"""

from pydantic import ValidationError

from jarvis.core.messages import InputMessage

EXIT_WORDS = {"quit", "exit"}


def parse_line(line: str) -> InputMessage | None:
    """Turn one typed line into an InputMessage. Blank lines return None."""
    try:
        return InputMessage(text=line, source="text")
    except ValidationError:
        return None  # empty / whitespace-only line


def main() -> None:
    print("Type a command (quit to exit).")
    while True:
        try:
            line = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if line.strip().lower() in EXIT_WORDS:
            break
        message = parse_line(line)
        if message is None:
            continue
        print(f"  -> {message.model_dump_json()}")


if __name__ == "__main__":
    main()
