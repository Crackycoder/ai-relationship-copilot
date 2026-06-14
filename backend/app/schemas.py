import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class MessageInput(BaseModel):
    sender: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=10000)
    is_user: bool = False
    sent_at: datetime | None = None


class ChatImportRequest(BaseModel):
    conversation_id: uuid.UUID | None = None
    title: str = Field(default="New conversation", max_length=200)
    participant_name: str | None = Field(default=None, max_length=100)
    messages: list[MessageInput] = Field(min_length=1, max_length=500)


class ConversationResponse(BaseModel):
    id: uuid.UUID
    title: str
    participant_name: str | None
    updated_at: datetime
    message_count: int = 0
    last_message: str | None = None


class ConversationDetail(ConversationResponse):
    messages: list[dict[str, Any]]


class ConversationRequest(BaseModel):
    conversation_id: uuid.UUID


class SuggestionRequest(ConversationRequest):
    context_note: str | None = Field(default=None, max_length=1000)


class Suggestion(BaseModel):
    tone: Literal["casual", "caring", "funny"]
    text: str


class SuggestionResponse(BaseModel):
    suggestions: list[Suggestion]
    memories_used: list[str] = []


class SummaryRequest(ConversationRequest):
    period: Literal["daily", "weekly"] = "daily"


class SummaryContent(BaseModel):
    overview: str
    main_topics: list[str]
    important_events: list[str]
    open_questions: list[str]
    tasks_and_promises: list[str]


class SentimentResponse(BaseModel):
    label: Literal["positive", "neutral", "negative"]
    score: float = Field(ge=-1, le=1)
    explanation: str


class MemoryExtractRequest(ConversationRequest):
    force: bool = False


class MemoryResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID | None
    category: str
    content: str
    importance: int
    event_date: datetime | None
    metadata: dict[str, Any]
    created_at: datetime


class StyleTrainRequest(BaseModel):
    sample_messages: list[str] = Field(min_length=3, max_length=100)


class StyleResponse(BaseModel):
    profile: dict[str, Any]
    sample_count: int

