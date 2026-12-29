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
            "Record a question about a specific unknown career, project, or private fact "
            "about the portfolio owner, even if other parts are answerable. For private "
            "facts, record only the question, not private values or visitor details. "
            "Do not record a fact as unknown solely because it cannot be disclosed. "
            "Do not record details the visitor must provide, such as a missing role or job "
            "description. Ask the visitor for those details instead."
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