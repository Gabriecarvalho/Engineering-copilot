from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.conversation import MessageRole


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: UUID | None = None
    document_id: UUID | None = None
    revision_id: UUID | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("question_must_not_be_empty")
        return normalized


class CitationRead(BaseModel):
    citation: str
    chunk_id: UUID
    document_id: UUID
    document_name: str
    revision_id: UUID
    revision_number: str
    page_number: int
    content: str
    relevance_score: float


class AnswerRead(BaseModel):
    conversation_id: UUID
    message_id: UUID
    answer: str
    sources: list[CitationRead]


class MessageHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: MessageRole
    content: str
    created_at: datetime
    sources: list[CitationRead] = Field(default_factory=list)


class ConversationSummaryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationRead(ConversationSummaryRead):
    messages: list[MessageHistoryRead] = Field(default_factory=list)
