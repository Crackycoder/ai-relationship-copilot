from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import StyleProfile, User
from app.schemas import StyleResponse, StyleTrainRequest
from app.services.ai import ai_service, local_style_profile

router = APIRouter(prefix="/style", tags=["style"])


class _StyleAnalysis(BaseModel):
    average_message_words: float
    capitalization: str
    emoji_frequency: str
    punctuation: str
    common_phrases: list[str]
    description: str


@router.post("/train", response_model=StyleResponse)
async def train_style(payload: StyleTrainRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    clean = [message.strip() for message in payload.sample_messages if message.strip()]
    analysis = await ai_service.structured(system="Analyze this person's texting style only. Describe observable form: length, casing, emoji use, punctuation, recurring phrases, and a concise style instruction. Never infer demographics, personality, health, or other sensitive traits.", user="\n".join(f"- {sample}" for sample in clean), schema=_StyleAnalysis)
    profile_data = analysis.model_dump() if analysis else local_style_profile(clean)
    profile = await db.scalar(select(StyleProfile).where(StyleProfile.user_id == user.id))
    if profile:
        profile.sample_messages = clean
        profile.profile = profile_data
    else:
        profile = StyleProfile(user_id=user.id, sample_messages=clean, profile=profile_data)
        db.add(profile)
    await db.commit()
    return StyleResponse(profile=profile_data, sample_count=len(clean))


@router.get("", response_model=StyleResponse)
async def get_style(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    profile = await db.scalar(select(StyleProfile).where(StyleProfile.user_id == user.id))
    return StyleResponse(profile=profile.profile if profile else {}, sample_count=len(profile.sample_messages) if profile else 0)

