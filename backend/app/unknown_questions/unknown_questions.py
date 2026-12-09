from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_owner
from app.database import get_db

router = APIRouter(
    prefix="/unknown-questions",
    tags=["unknown questions"],
    dependencies=[Depends(get_owner)],
)


@router.get("/")
async def list_unknown_questions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            SELECT id, conversation_id, question, created_at
            FROM unknown_questions
            ORDER BY created_at DESC, id DESC
            LIMIT :limit OFFSET :offset
        """),
        {"limit": limit, "offset": offset},
    )
    return [row._mapping for row in result.fetchall()]
