from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Conversation, Memory, Message, SentimentRecord, Summary, User

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
async def dashboard(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    conversations = list((await db.scalars(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()).limit(5))).all())
    memories = list((await db.scalars(select(Memory).where(Memory.user_id == user.id).order_by(Memory.importance.desc(), Memory.created_at.desc()).limit(6))).all())
    summaries = list((await db.scalars(select(Summary).where(Summary.user_id == user.id).order_by(Summary.created_at.desc()).limit(4))).all())
    sentiment_rows = (await db.execute(select(SentimentRecord.label, func.count(SentimentRecord.id)).join(Conversation).where(Conversation.user_id == user.id, SentimentRecord.analyzed_at >= datetime.now(timezone.utc) - timedelta(days=30)).group_by(SentimentRecord.label))).all()
    follow_ups: list[dict] = []
    for summary in summaries:
        for task in summary.content.get("tasks_and_promises", [])[:2]:
            follow_ups.append({"text": task, "conversation_id": summary.conversation_id, "source": "promise"})
        for question in summary.content.get("open_questions", [])[:2]:
            follow_ups.append({"text": question, "conversation_id": summary.conversation_id, "source": "question"})
    return {
        "stats": {"conversations": await db.scalar(select(func.count(Conversation.id)).where(Conversation.user_id == user.id)) or 0, "memories": await db.scalar(select(func.count(Memory.id)).where(Memory.user_id == user.id)) or 0, "messages": await db.scalar(select(func.count(Message.id)).join(Conversation).where(Conversation.user_id == user.id)) or 0},
        "recent_conversations": [{"id": c.id, "title": c.title, "participant_name": c.participant_name, "updated_at": c.updated_at} for c in conversations],
        "important_memories": [{"id": m.id, "category": m.category, "content": m.content, "importance": m.importance, "event_date": m.event_date} for m in memories],
        "recent_summaries": [{"id": s.id, "conversation_id": s.conversation_id, "period": s.period, "content": s.content, "created_at": s.created_at} for s in summaries],
        "sentiment_trend": {label: count for label, count in sentiment_rows},
        "suggested_follow_ups": follow_ups[:6],
    }

