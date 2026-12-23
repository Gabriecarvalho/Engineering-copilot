from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.conversation import Conversation, Message, MessageSource
from app.models.document import DocumentChunk, DocumentRevision


class ConversationRepository:
    def get(
        self, session: Session, project_id: UUID, conversation_id: UUID
    ) -> Conversation | None:
        statement = (
            select(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.project_id == project_id,
            )
            .options(
                selectinload(Conversation.messages)
                .selectinload(Message.sources)
                .selectinload(MessageSource.chunk)
                .selectinload(DocumentChunk.revision)
                .selectinload(DocumentRevision.document)
            )
        )
        return session.scalar(statement)

    def list(
        self,
        session: Session,
        project_id: UUID,
        offset: int,
        limit: int,
    ) -> list[Conversation]:
        statement = (
            select(Conversation)
            .where(Conversation.project_id == project_id)
            .order_by(Conversation.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(session.scalars(statement))

    def recent_messages(
        self, session: Session, conversation_id: UUID, limit: int
    ) -> list[Message]:
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
        )
        return list(reversed(session.scalars(statement).all()))
