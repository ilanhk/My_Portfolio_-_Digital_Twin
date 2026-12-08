from app.database import get_db
from app.visitors.models import Visitor
from app.visitors.schemas import VisitorCreate, VisitorUpdate
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends, HTTPException

router = APIRouter(
  prefix="/visitors",
  tags=["visitors"],
)

# Create visitor
@router.post("/")
async def create_visitor(request: VisitorCreate, db: AsyncSession = Depends(get_db)):
    new_visitor = Visitor(name=request.full_name, email=request.email)
    db.add(new_visitor)
    await db.commit()
    await db.refresh(new_visitor)
    return new_visitor

# Get all visitors
@router.get("/")
async def get_all_visitors(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM visitors"))
    visitors = result.fetchall()
    return visitors

# Get visitor by ID
@router.get("/{visitor_id}")
async def get_visitor(visitor_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM visitors WHERE id = :id"), {"id": visitor_id})
    visitor = result.fetchone()
    if not visitor:
        raise HTTPException(status_code=404, detail="Visitor not found")
    return visitor

# Update visitor
@router.put("/{visitor_id}")
async def update_visitor(visitor_id: int, request: VisitorUpdate, db: AsyncSession = Depends(get_db)):
    visitor = await db.get(Visitor, visitor_id)
    if visitor is None:
        raise HTTPException(status_code=404, detail="Visitor not found")
    for field, value in request.model_dump(exclude_unset=True).items():
        setattr(visitor, field, value)
    await db.commit()
    return {"message": f"Visitor {visitor_id} updated"}

# Delete visitor
@router.delete("/{visitor_id}")
async def delete_visitor(visitor_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM visitors WHERE id = :id"), {"id": visitor_id})
    visitor = result.fetchone()
    if not visitor:
        raise HTTPException(status_code=404, detail="Visitor not found")
    await db.execute(text("DELETE FROM visitors WHERE id = :id"), {"id": visitor_id})
    await db.commit()
    return {"message": f"Visitor {visitor_id} deleted"}
