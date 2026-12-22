import re
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.llm.service import (
    ChatTurn,
    EvidenceSource,
    LanguageModelResponseError,
    LanguageModelService,
)
from app.models.conversation import Conversation, Message, MessageRole, MessageSource
from app.repositories.conversations import ConversationRepository
from app.repositories.projects import ProjectRepository
from app.schemas.chat import (
    AnswerRead,
    AskRequest,
    CitationRead,
    ConversationRead,
    ConversationSummaryRead,
    MessageHistoryRead,
)
from app.schemas.documents import SearchRequest
from app.services.errors import ResourceNotFoundError
from app.services.vector_search import SemanticSearchService

HISTORY_MESSAGE_LIMIT = 12
SEARCH_RESULT_LIMIT = 5
NO_EVIDENCE_ANSWER = (
    "Não encontrei evidências documentais suficientes nos documentos indexados "
    "deste projeto para responder."
)


class RAGChatService:
    def __init__(
        self,
        search: SemanticSearchService,
        language_model: LanguageModelService,
        conversations: ConversationRepository | None = None,
        projects: ProjectRepository | None = None,
    ) -> None:
        self.search = search
        self.language_model = language_model
        self.conversations = conversations or ConversationRepository()
        self.projects = projects or ProjectRepository()

    def ask(
        self,
        session: Session,
        project_id: UUID,
        request: AskRequest,
    ) -> AnswerRead:
        conversation = None
        history: list[ChatTurn] = []
        if request.conversation_id is not None:
            conversation = self.conversations.get(
                session, project_id, request.conversation_id
            )
            if conversation is None:
                raise ResourceNotFoundError("conversation_not_found")
            history = [
                ChatTurn(role=message.role.value, content=message.content)
                for message in self.conversations.recent_messages(
                    session, conversation.id, HISTORY_MESSAGE_LIMIT
                )
            ]

        retrieval = self.search.search(
            session,
            project_id,
            SearchRequest(
                query=request.question,
                document_id=request.document_id,
                revision_id=request.revision_id,
                limit=SEARCH_RESULT_LIMIT,
            ),
        )
        citations = [
            CitationRead(
                citation=f"[S{index}]",
                chunk_id=source.chunk_id,
                document_id=source.document_id,
                document_name=source.document_name,
                revision_id=source.revision_id,
                revision_number=source.revision_number,
                page_number=source.page_number,
                content=source.content,
                relevance_score=source.similarity_score,
            )
            for index, source in enumerate(retrieval.results, start=1)
        ]

        if citations:
            evidence = [
                EvidenceSource(
                    source_id=f"S{index}",
                    document_name=source.document_name,
                    revision_number=source.revision_number,
                    page_number=source.page_number,
                    content=source.content,
                )
                for index, source in enumerate(retrieval.results, start=1)
            ]
            answer = self.language_model.generate(request.question, history, evidence)
            self._validate_citations(answer, len(citations))
        else:
            answer = NO_EVIDENCE_ANSWER

        if conversation is None:
            conversation = Conversation(
                project_id=project_id,
                title=self._conversation_title(request.question),
            )
        conversation.updated_at = datetime.now(timezone.utc)

        user_message = Message(
            conversation=conversation,
            role=MessageRole.USER,
            content=request.question,
        )
        assistant_message = Message(
            conversation=conversation,
            role=MessageRole.ASSISTANT,
            content=answer,
            sources=[
                MessageSource(
                    citation_index=index,
                    chunk_id=source.chunk_id,
                    relevance_score=source.relevance_score,
                )
                for index, source in enumerate(citations, start=1)
            ],
        )
        session.add_all([conversation, user_message, assistant_message])
        session.commit()
        session.refresh(assistant_message)

        return AnswerRead(
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            answer=answer,
            sources=citations,
        )

    def list_conversations(
        self, session: Session, project_id: UUID, offset: int, limit: int
    ) -> list[ConversationSummaryRead]:
        if self.projects.get(session, project_id) is None:
            raise ResourceNotFoundError("project_not_found")
        conversations = self.conversations.list(session, project_id, offset, limit)
        return [ConversationSummaryRead.model_validate(item) for item in conversations]

    def get_conversation(
        self, session: Session, project_id: UUID, conversation_id: UUID
    ) -> ConversationRead:
        conversation = self.conversations.get(session, project_id, conversation_id)
        if conversation is None:
            raise ResourceNotFoundError("conversation_not_found")

        messages = [
            MessageHistoryRead(
                id=message.id,
                role=message.role,
                content=message.content,
                created_at=message.created_at,
                sources=[
                    self._stored_citation(source)
                    for source in message.sources
                ],
            )
            for message in conversation.messages
        ]
        return ConversationRead(
            id=conversation.id,
            project_id=conversation.project_id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=messages,
        )

    @staticmethod
    def _stored_citation(source: MessageSource) -> CitationRead:
        chunk = source.chunk
        revision = chunk.revision
        return CitationRead(
            citation=f"[S{source.citation_index}]",
            chunk_id=chunk.id,
            document_id=revision.document.id,
            document_name=revision.document.name,
            revision_id=revision.id,
            revision_number=revision.revision_number,
            page_number=chunk.page_number,
            content=chunk.content,
            relevance_score=source.relevance_score,
        )

    @staticmethod
    def _conversation_title(question: str) -> str:
        title = question.strip()
        return title if len(title) <= 255 else f"{title[:252]}..."

    @staticmethod
    def _validate_citations(answer: str, source_count: int) -> None:
        for reference in re.findall(r"\[S([^\]]+)\]", answer):
            if not reference.isdecimal() or not 1 <= int(reference) <= source_count:
                raise LanguageModelResponseError(
                    "llm_response_contains_unknown_citation"
                )
