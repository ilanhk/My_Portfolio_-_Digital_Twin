from pydantic import BaseModel, ConfigDict, Field

from app.ai.config import MAX_MESSAGE_CHARS


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    conversation_id: int | None = None  # signed-in users only
    # One explicit app-provided consent covers saving and sharing details.
    consent_to_save: bool = False


class ChatResponse(BaseModel):
    reply: str
    conversation_id: int
    is_new: bool
