from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.users.models import User
from app.conversations.models import Conversation
from app.visitors.models import Visitor
from app.visitors.schemas import VisitorCreate


class RecruiterProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(default=None, min_length=1, max_length=255)
    phone_number: str | None = Field(default=None, min_length=1, max_length=20)
    company: str | None = Field(default=None, min_length=1, max_length=255)
    job_title: str | None = Field(default=None, min_length=1, max_length=255)
    hiring_for: str | None = Field(default=None, min_length=1, max_length=500)
    job_description: str | None = Field(default=None, min_length=1, max_length=2000)
    notes: str | None = Field(default=None, min_length=1, max_length=255)


UPDATE_RECRUITER_PROFILE_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "update_recruiter_profile",
        "description": (
            "Save profile details only if the visitor explicitly shared them "
            "and agreed to save them. Never infer details. For a guest, ask for "
            "their full name and email before calling, and include all details "
            "they agreed to save in one call. Signed-in users can fill missing "
            "profile fields; existing account values are not changed."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "full_name": {"type": "string", "minLength": 1, "maxLength": 255},
                "email": {"type": "string", "minLength": 1, "maxLength": 255},
                "phone_number": {"type": "string", "minLength": 1, "maxLength": 20},
                "company": {"type": "string", "minLength": 1, "maxLength": 255},
                "job_title": {"type": "string", "minLength": 1, "maxLength": 255},
                "hiring_for": {"type": "string", "minLength": 1, "maxLength": 500},
                "job_description": {"type": "string", "minLength": 1, "maxLength": 2000},
                "notes": {"type": "string", "minLength": 1, "maxLength": 255},
            },
            "additionalProperties": False,
        },
    },
}


async def update_recruiter_profile(
    db: AsyncSession,
    request: RecruiterProfileInput,
    *,
    authenticated_user_id: int | None,
    consent_to_save: bool,
    conversation_id: int,
) -> dict[str, Any]:
    """Use only identity and consent established by the application, not the model."""
    if not consent_to_save:
        return {"saved": False, "error": "Consent to save profile details is required"}

    fields = request.model_dump(exclude_none=True)
    if authenticated_user_id is not None:
        user = await db.scalar(
            select(User).where(User.id == authenticated_user_id).with_for_update()
        )
        if user is None:
            return {"saved": False, "error": "Authenticated user not found"}

        updated_fields = []
        for field in ("phone_number", "company", "job_title", "hiring_for", "notes"):
            if field in fields and getattr(user, field) is None:
                setattr(user, field, fields[field])
                updated_fields.append(field)

        await db.commit()
        return {
            "saved": bool(updated_fields),
            "updated_fields": updated_fields,
            "unavailable_fields": [field for field in ("job_description",) if field in fields],
        }

    if "full_name" not in fields or "email" not in fields:
        return {"saved": False, "error": "A full name and email are required for guests"}

    try:
        visitor = VisitorCreate.model_validate(fields)
    except ValidationError:
        return {"saved": False, "error": "Invalid visitor details"}

    try:
        result = await db.execute(
            insert(Visitor)
            .values(**visitor.model_dump(exclude_none=True))
            .on_conflict_do_nothing(index_elements=[Visitor.email])
            .returning(Visitor.id)
        )
        visitor_id = result.scalar_one_or_none()
        if visitor_id is None:
            await db.rollback()
            return {"saved": False, "error": "Unable to create visitor profile"}

        linked = await db.execute(
            update(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id.is_(None),
                Conversation.visitor_id.is_(None),
            )
            .values(visitor_id=visitor_id)
            .returning(Conversation.id)
        )
        if linked.scalar_one_or_none() is None:
            await db.rollback()
            return {"saved": False, "error": "Unable to link visitor profile to conversation"}
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise
    return {"saved": True, "created": True}
