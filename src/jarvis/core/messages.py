"""The common input format.

Every input source (voice, keyboard, scheduler, ...) wraps what it received in an
InputMessage. The agent only ever sees InputMessage, so it does not care where
the text came from.
"""

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Where a message came from. New sources (e.g. "telegram") are added here.
Source = Literal["voice", "text", "scheduler"]


class InputMessage(BaseModel):
    # frozen = immutable: a message never changes after creation
    model_config = ConfigDict(frozen=True)

    text: str
    source: Source
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("text")
    @classmethod
    def _clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be empty")
        return value
