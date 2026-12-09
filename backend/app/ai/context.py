from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class ToolContext:
    """Trusted values set by the server. The model can never supply these."""

    db: AsyncSession
    conversation_id: int
    user_id: int | None = None
    consent_to_save: bool = False


@dataclass
class ChatResult:
    reply: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tools_called: list[str] = field(default_factory=list)
