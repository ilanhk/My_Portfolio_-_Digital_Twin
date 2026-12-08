from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, get_owner
from app.database import get_db
from app.messages.schema import MessageCreate, MessageUpdate
from app.users.models import User

router = APIRouter(prefix="/messages", tags=["messages"])


@router.post("/")
async def create_message(
    message: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            INSERT INTO messages (content, conversation_id, role)
            SELECT :content, id, 'user' FROM conversations
            WHERE id = :conversation_id AND user_id = :user_id
            RETURNING id
        """),
        {"content": message.content, "conversation_id": message.conversation_id, "user_id": current_user.id},
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.commit()
    return {"message": "Message created successfully"}


@router.get("/")
async def get_all_messages(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            SELECT m.* FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.user_id = :user_id
            ORDER BY m.id
        """),
        {"user_id": current_user.id},
    )
    return [row._mapping for row in result.fetchall()]


@router.get("/owner/{conversation_id}", dependencies=[Depends(get_owner)])
async def get_conversation_messages_for_owner(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("SELECT * FROM messages WHERE conversation_id = :conversation_id ORDER BY id"),
        {"conversation_id": conversation_id},
    )
    return [row._mapping for row in result.fetchall()]


@router.get("/{message_id}")
async def get_message_by_id(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            SELECT m.* FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.id = :message_id AND c.user_id = :user_id
        """),
        {"message_id": message_id, "user_id": current_user.id},
    )
    message = result.first()
    if message is None:
        raise HTTPException(status_code=404, detail="Message not found")
    return message._mapping


@router.put("/{message_id}")
async def update_message(
    message_id: int,
    message: MessageUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            UPDATE messages SET content = :content, updated_at = CURRENT_TIMESTAMP
            WHERE id = :message_id AND EXISTS (
                SELECT 1 FROM conversations c
                WHERE c.id = messages.conversation_id AND c.user_id = :user_id
            )
            RETURNING id
        """),
        {"content": message.content, "message_id": message_id, "user_id": current_user.id},
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Message not found")
    await db.commit()
    return {"message": "Message updated successfully"}


@router.delete("/{message_id}")
async def delete_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            DELETE FROM messages WHERE id = :message_id AND EXISTS (
                SELECT 1 FROM conversations c
                WHERE c.id = messages.conversation_id AND c.user_id = :user_id
            )
            RETURNING id
        """),
        {"message_id": message_id, "user_id": current_user.id},
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Message not found")
    await db.commit()
    return {"message": "Message deleted successfully"}
