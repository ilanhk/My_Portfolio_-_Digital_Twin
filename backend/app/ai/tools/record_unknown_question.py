from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class UnknownQuestionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=2000)


async def record_unknown_question(
    db: AsyncSession,
    conversation_id: int,
    request: UnknownQuestionInput,
) -> dict:
    await db.execute(
        text("""
            INSERT INTO unknown_questions (conversation_id, question)
            VALUES (:conversation_id, :question)
        """),
        {
            "conversation_id": conversation_id,
            "question": request.question,
        },
    )
    await db.commit()
    return {"recorded": True}


RECORD_UNKNOWN_QUESTION_TOOL = {
    "type": "function",
    "function": {
        "name": "record_unknown_question",
        "description": (
            "Record a visitor's specific unanswered fact when the available sources do not "
            "contain enough information to answer it. Do not invent an answer."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The unanswered question.",
                    "minLength": 1,
                    "maxLength": 2000,
                },
            },
            "required": ["question"],
            "additionalProperties": False,
        },
    },
}