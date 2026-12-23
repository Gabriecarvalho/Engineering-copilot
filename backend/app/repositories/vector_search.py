from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import (
    Document,
    DocumentChunk,
    DocumentRevision,
    IndexingStatus,
    ProcessingStatus,
)


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: UUID
    document_id: UUID
    document_name: str
    revision_id: UUID
    revision_number: str
    page_number: int
    chunk_index: int
    content: str
    similarity_score: float


class VectorSearchRepository:
    def search(
        self,
        session: Session,
        project_id: UUID,
        query_embedding: list[float],
        limit: int,
        document_id: UUID | None = None,
        revision_id: UUID | None = None,
    ) -> list[RetrievedChunk]:
        distance = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")
        statement = (
            select(DocumentChunk, Document, DocumentRevision, distance)
            .join(DocumentRevision, DocumentChunk.revision_id == DocumentRevision.id)
            .join(Document, DocumentRevision.document_id == Document.id)
            .where(
                Document.project_id == project_id,
                Document.is_deleted.is_(False),
                DocumentRevision.processing_status == ProcessingStatus.COMPLETED,
                DocumentRevision.indexing_status == IndexingStatus.COMPLETED,
            )
            .order_by(distance)
            .limit(limit)
        )
        if document_id is not None:
            statement = statement.where(Document.id == document_id)
        if revision_id is not None:
            statement = statement.where(DocumentRevision.id == revision_id)

        rows = session.execute(statement).all()
        return [
            RetrievedChunk(
                chunk_id=chunk.id,
                document_id=document.id,
                document_name=document.name,
                revision_id=revision.id,
                revision_number=revision.revision_number,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                similarity_score=1.0 - float(distance_value),
            )
            for chunk, document, revision, distance_value in rows
        ]
