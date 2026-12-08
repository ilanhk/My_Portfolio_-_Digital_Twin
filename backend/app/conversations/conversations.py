from app.database import get_db
from app.conversations.models import Conversation
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends, HTTPException
from app.auth.dependencies import get_current_user, get_owner


router = APIRouter(
  prefix="/conversations",
  tags=["conversations"],
)

# Create conversation
@router.post("/", dependencies=[Depends(get_current_user)])
async def create_conversation(conversation: Conversation, db: AsyncSession = Depends(get_db)):
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return conversation


# Get all conversations
@router.get("/", dependencies=[Depends(get_owner)])
async def get_all_conversations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT * FROM conversations")
    )
    return [row._mapping for row in result.fetchall()]


# Get all conversations of the user
@router.get("/user", dependencies=[Depends(get_current_user)])
async def get_all_conversations_of_user(current_user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT * FROM conversations WHERE user_id = :user_id"),
        {"user_id": current_user.id}
    )
    return [row._mapping for row in result.fetchall()]

# Get a conversation By ID
@router.get("/{conversation_id}")
async def get_conversation_by_id(conversation_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT * FROM conversations WHERE id = :conversation_id"),
        {"conversation_id": conversation_id}
    )
    conversation = result.first()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation._mapping

# Update a conversation
@router.put("/{conversation_id}", dependencies=[Depends(get_current_user)])
async def update_conversation(conversation_id: int, conversation: Conversation, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT * FROM conversations WHERE id = :conversation_id"),
        {"conversation_id": conversation_id}
    )
    existing_conversation = result.first()
    if existing_conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.execute(
        text("UPDATE conversations SET title = :title, description = :description WHERE id = :conversation_id"),
        {"title": conversation.title, "description": conversation.description, "conversation_id": conversation_id}
    )
    await db.commit()
    return {"message": "Conversation updated successfully"}


