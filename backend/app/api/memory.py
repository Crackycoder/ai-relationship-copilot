import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Memory, User
from app.schemas import MemoryExtractRequest, MemoryResponse
from app.services.ai import ai_service
from app.services.conversations import conversation_messages, format_transcript, owned_conversation
from app.services.vector import vector_service

router = APIRouter(prefix="/memory", tags=["memory"])


class ExtractedMemory(BaseModel):
    category: Literal["birthday", "food", "event", "milestone", "preference", "person", "promise", "other"]
    content: str = Field(max_length=500)
    importance: int = Field(ge=1, le=5)
    event_date: datetime | None = None


class ExtractedMemories(BaseModel):
    memories: list[ExtractedMemory] = Field(max_length=12)


def serialize(memory: Memory) -> MemoryResponse:
    return MemoryResponse(id=memory.id, conversation_id=memory.conversation_id, category=memory.category, content=memory.content, importance=memory.importance, event_date=memory.event_date, metadata=memory.metadata_, created_at=memory.created_at)


@router.post("/extract", response_model=list[MemoryResponse])
async def extract_memories(payload: MemoryExtractRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = await owned_conversation(db, payload.conversation_id, user.id)
    messages = await conversation_messages(db, conversation.id, 100)
    result = await ai_service.structured(system="Extract only durable, useful relationship memories explicitly supported by the chat: birthdays, favorite foods, upcoming events, milestones, people, preferences, or promises. Skip transient small talk and sensitive inferences. Resolve dates only when clear. Return no duplicates.", user=format_transcript(messages), schema=ExtractedMemories)
    items = result.memories if result else []
    created: list[Memory] = []
    for item in items:
        duplicate = await db.scalar(select(Memory).where(Memory.user_id == user.id, Memory.content == item.content))
        if duplicate and not payload.force:
            continue
        memory = Memory(user_id=user.id, conversation_id=conversation.id, category=item.category, content=item.content, importance=item.importance, event_date=item.event_date, metadata_={"source": "ai_extraction"})
        db.add(memory)
        await db.flush()
        created.append(memory)
    await db.commit()
    for memory in created:
        await db.refresh(memory)
        await vector_service.upsert(memory.id, user.id, memory.content, memory.category)
    return [serialize(memory) for memory in created]


@router.get("/list", response_model=list[MemoryResponse])
async def list_memories(category: str | None = Query(default=None), limit: int = Query(default=50, ge=1, le=200), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(Memory).where(Memory.user_id == user.id)
    if category:
        query = query.where(Memory.category == category)
    result = await db.scalars(query.order_by(Memory.importance.desc(), Memory.created_at.desc()).limit(limit))
    return [serialize(memory) for memory in result.all()]


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(memory_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    memory = await db.scalar(select(Memory).where(Memory.id == memory_id, Memory.user_id == user.id))
    if memory:
        await db.delete(memory)
        await db.commit()
        await vector_service.delete(memory_id)
