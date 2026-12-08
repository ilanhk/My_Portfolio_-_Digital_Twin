from datetime import datetime

from sqlalchemy import BigInteger,  DateTime, Identity, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Visitor(Base):
    __tablename__ = "visitors"

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    
    full_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    
    
    phone_number: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    
    company: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    
    job_title: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    
    hiring_for: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    
    job_description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    
    notes: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    
    updated_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), nullable=False, server_default=func.current_timestamp()
        )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.current_timestamp()
    )