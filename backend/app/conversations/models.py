from datetime import datetime

from sqlalchemy import BigInteger, CHAR, DateTime, ForeignKey, Identity, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("conversations_id_idx", "id"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    user_id: Mapped[int | None] = mapped_column(
            BigInteger, ForeignKey("users.id"), nullable=True
        )
    visitor_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("visitors.id", ondelete="SET NULL"), nullable=True
    )
    guest_token_hash: Mapped[str | None] = mapped_column(
        CHAR(64), unique=True, nullable=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True) #fill latter
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp()
    )