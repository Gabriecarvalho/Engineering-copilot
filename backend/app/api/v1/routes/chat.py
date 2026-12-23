from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_rag_chat_service
from app.db.session import get_db
from app.schemas.chat import (
    AnswerRead,
    AskRequest,
    ConversationRead,
    ConversationSummaryRead,
)
from app.services.rag_chat import RAGChatService

router = APIRouter(prefix="/api/v1/projects", tags=["RAG assistant"])


@router.post("/{project_id}/questions", response_model=AnswerRead)
def ask_project_question(
    project_id: UUID,
    request: AskRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RAGChatService, Depends(get_rag_chat_service)],
) -> AnswerRead:
    return service.ask(session, project_id, request)


@router.get(
    "/{project_id}/conversations",
    response_model=list[ConversationSummaryRead],
)
def list_project_conversations(
    project_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RAGChatService, Depends(get_rag_chat_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[ConversationSummaryRead]:
    return service.list_conversations(session, project_id, offset, limit)


@router.get(
    "/{project_id}/conversations/{conversation_id}",
    response_model=ConversationRead,
)
def get_project_conversation(
    project_id: UUID,
    conversation_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RAGChatService, Depends(get_rag_chat_service)],
) -> ConversationRead:
    return service.get_conversation(session, project_id, conversation_id)
