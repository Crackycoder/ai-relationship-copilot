import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Conversation, Message, SentimentRecord, StyleProfile, Summary, User
from app.schemas import (ChatImportRequest, ConversationDetail, ConversationRequest, SentimentResponse,
                         Suggestion, SuggestionRequest, SuggestionResponse, SummaryContent, SummaryRequest)
from app.services.ai import ai_service
from app.services.conversations import conversation_messages, format_transcript, owned_conversation
from app.services.vector import vector_service

router = APIRouter(prefix="/chat", tags=["chat"])


class _Suggestions(SuggestionResponse):
    pass


@router.post("/import", status_code=status.HTTP_201_CREATED)
async def import_chat(payload: ChatImportRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.conversation_id:
        conversation = await owned_conversation(db, payload.conversation_id, user.id)
    else:
        conversation = Conversation(user_id=user.id, title=payload.title.strip(), participant_name=payload.participant_name)
        db.add(conversation)
        await db.flush()
    for item in payload.messages:
        db.add(Message(conversation_id=conversation.id, sender=item.sender.strip(), content=item.content.strip(), is_user=item.is_user, sent_at=item.sent_at or datetime.now(timezone.utc)))
    conversation.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {"conversation_id": conversation.id, "imported": len(payload.messages)}


@router.get("/conversations")
async def list_conversations(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    message_count = select(func.count(Message.id)).where(Message.conversation_id == Conversation.id).correlate(Conversation).scalar_subquery()
    last_message = select(Message.content).where(Message.conversation_id == Conversation.id).order_by(Message.sent_at.desc()).limit(1).correlate(Conversation).scalar_subquery()
    rows = await db.execute(
        select(Conversation, message_count.label("message_count"), last_message.label("last_message"))
        .where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc())
    )
    return [{"id": c.id, "title": c.title, "participant_name": c.participant_name, "updated_at": c.updated_at, "message_count": count, "last_message": last} for c, count, last in rows.all()]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = await owned_conversation(db, conversation_id, user.id)
    messages = await conversation_messages(db, conversation.id, 500)
    return ConversationDetail(id=conversation.id, title=conversation.title, participant_name=conversation.participant_name, updated_at=conversation.updated_at, message_count=len(messages), last_message=messages[-1].content if messages else None, messages=[{"id": str(m.id), "sender": m.sender, "content": m.content, "is_user": m.is_user, "sent_at": m.sent_at.isoformat()} for m in messages])


@router.post("/reply-suggestions", response_model=SuggestionResponse)
async def reply_suggestions(payload: SuggestionRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = await owned_conversation(db, payload.conversation_id, user.id)
    messages = await conversation_messages(db, conversation.id, 40)
    transcript = format_transcript(messages)
    memories = await vector_service.search(user.id, transcript[-2000:], 5)
    style = await db.scalar(select(StyleProfile).where(StyleProfile.user_id == user.id))
    prompt = f"Conversation:\n{transcript}\n\nRelevant memories: {memories}\nStyle profile: {style.profile if style else {}}\nContext note: {payload.context_note or 'none'}"
    result = await ai_service.structured(system="You are a private relationship reply copilot. Produce exactly three short, natural replies in casual, caring, and funny tones. Mimic the style profile without caricature. Never claim to send a message. Avoid manipulation, pressure, therapy diagnoses, and robotic phrasing.", user=prompt, schema=_Suggestions)
    if result:
        return SuggestionResponse(suggestions=result.suggestions, memories_used=memories)
    latest = messages[-1].content if messages else "that"
    subject = latest[:38].rstrip(" .!?")
    return SuggestionResponse(suggestions=[Suggestion(tone="casual", text="Yeah, that makes sense. Tell me more?"), Suggestion(tone="caring", text="I hear you. I’m here, and I really want to understand."), Suggestion(tone="funny", text=f"Okay, {subject.lower()} was not on today’s bingo card 😅")], memories_used=memories)


@router.post("/summarize", response_model=SummaryContent)
async def summarize(payload: SummaryRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = await owned_conversation(db, payload.conversation_id, user.id)
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=1 if payload.period == "daily" else 7)
    result = await db.scalars(select(Message).where(Message.conversation_id == conversation.id, Message.sent_at >= start).order_by(Message.sent_at))
    messages = list(result.all())
    transcript = format_transcript(messages)
    summary = await ai_service.structured(system="Summarize the relationship conversation accurately. Do not invent intent or facts. Pull out unresolved questions and explicit tasks or promises.", user=transcript or "No messages in this period.", schema=SummaryContent)
    content = summary or SummaryContent(overview="No model-generated summary is available yet." if transcript else "No messages in this period.", main_topics=["Conversation check-in"] if transcript else [], important_events=[], open_questions=[m.content for m in messages if "?" in m.content][-3:], tasks_and_promises=[])
    db.add(Summary(user_id=user.id, conversation_id=conversation.id, period=payload.period, period_start=start, period_end=now, content=content.model_dump()))
    await db.commit()
    return content


@router.post("/sentiment", response_model=SentimentResponse)
async def sentiment(payload: ConversationRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = await owned_conversation(db, payload.conversation_id, user.id)
    messages = await conversation_messages(db, conversation.id, 50)
    transcript = format_transcript(messages)
    result = await ai_service.structured(system="Classify the overall recent conversation sentiment as positive, neutral, or negative. Score from -1 to 1 and explain briefly using observable language cues without diagnosing anyone.", user=transcript, schema=SentimentResponse)
    if not result:
        lower = transcript.lower()
        positive = sum(lower.count(word) for word in ("love", "great", "happy", "thanks", "haha", "excited"))
        negative = sum(lower.count(word) for word in ("sorry", "upset", "angry", "hate", "hurt", "sad"))
        score = max(-1, min(1, (positive - negative) / max(positive + negative, 1)))
        label = "positive" if score > .2 else "negative" if score < -.2 else "neutral"
        result = SentimentResponse(label=label, score=score, explanation=f"Recent messages contain {positive} positive and {negative} negative language cues.")
    db.add(SentimentRecord(conversation_id=conversation.id, label=result.label, score=result.score, explanation=result.explanation))
    await db.commit()
    return result
