from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.ai.config import MAX_MESSAGE_CHARS

Role = Literal["user", "assistant"]


class MessageUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


class MessageCreate(MessageUpdate):
    conversation_id: int = Field(gt=0)
