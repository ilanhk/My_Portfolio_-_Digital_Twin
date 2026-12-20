from fastapi import APIRouter, Depends, HTTPException, Query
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
    search: str | None = Query(default=None, max_length=200),
    id: int | None = Query(default=None, ge=1),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    params: dict[str, int | str] = {"limit": limit, "offset": offset}
    if search:
        filters.append("LOWER(question) LIKE LOWER(:search) ESCAPE '!'")
        params["search"] = "%" + search.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
    if id is not None:
        filters.append("id = :id")
        params["id"] = id
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    result = await db.execute(
        text(f"""
            SELECT id, conversation_id, question, created_at
            FROM unknown_questions
            {where}
            ORDER BY created_at DESC, id DESC
            LIMIT :limit OFFSET :offset
        """),
        params,
    )
    return [row._mapping for row in result.fetchall()]


@router.delete("/{question_id}", status_code=204)
async def delete_unknown_question(question_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("DELETE FROM unknown_questions WHERE id = :question_id RETURNING id"),
        {"question_id": question_id},
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Unknown question not found")
    await db.commit()
