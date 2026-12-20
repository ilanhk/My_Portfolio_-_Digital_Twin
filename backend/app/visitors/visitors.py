from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_owner
from app.database import get_db
from app.visitors.models import Visitor
from app.visitors.schemas import VisitorUpdate

router = APIRouter(
    prefix="/visitors",
    tags=["visitors"],
    dependencies=[Depends(get_owner)],
)


@router.get("/")
async def list_visitors(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=200),
    id: int | None = Query(default=None, ge=1),
    db: AsyncSession = Depends(get_db),
):
    query = select(Visitor)
    if search:
        query = query.where(Visitor.full_name.icontains(search, autoescape=True))
    if id is not None:
        query = query.where(Visitor.id == id)
    result = await db.execute(
        query
        .order_by(Visitor.created_at.desc(), Visitor.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        {
            "id": visitor.id,
            "full_name": visitor.full_name,
            "email": visitor.email,
            "phone_number": visitor.phone_number,
            "company": visitor.company,
            "job_title": visitor.job_title,
            "hiring_for": visitor.hiring_for,
            "job_description": visitor.job_description,
            "notes": visitor.notes,
            "created_at": visitor.created_at,
            "updated_at": visitor.updated_at,
        }
        for visitor in result.scalars().all()
    ]


@router.get("/{visitor_id}")
async def get_visitor(visitor_id: int, db: AsyncSession = Depends(get_db)):
    visitor = await db.get(Visitor, visitor_id)
    if visitor is None:
        raise HTTPException(status_code=404, detail="Visitor not found")
    return {
        "id": visitor.id,
        "full_name": visitor.full_name,
        "email": visitor.email,
        "phone_number": visitor.phone_number,
        "company": visitor.company,
        "job_title": visitor.job_title,
        "hiring_for": visitor.hiring_for,
        "job_description": visitor.job_description,
        "notes": visitor.notes,
        "created_at": visitor.created_at,
        "updated_at": visitor.updated_at,
    }


@router.put("/{visitor_id}")
async def update_visitor(
    visitor_id: int,
    request: VisitorUpdate,
    db: AsyncSession = Depends(get_db),
):
    visitor = await db.get(Visitor, visitor_id)
    if visitor is None:
        raise HTTPException(status_code=404, detail="Visitor not found")
    for field, value in request.model_dump(exclude_unset=True).items():
        setattr(visitor, field, value)
    await db.commit()
    return {"message": f"Visitor {visitor_id} updated"}


@router.delete("/{visitor_id}", status_code=204)
async def delete_visitor(visitor_id: int, db: AsyncSession = Depends(get_db)):
    visitor = await db.get(Visitor, visitor_id)
    if visitor is None:
        raise HTTPException(status_code=404, detail="Visitor not found")
    await db.delete(visitor)
    await db.commit()
