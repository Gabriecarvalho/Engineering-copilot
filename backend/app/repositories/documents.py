from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.document import Document, DocumentPage, DocumentRevision


class DocumentRepository:
    def get_active_in_project(
        self, session: Session, project_id: UUID, document_id: UUID
    ) -> Document | None:
        statement = select(Document).where(
            Document.id == document_id,
            Document.project_id == project_id,
            Document.is_deleted.is_(False),
        )
        return session.scalar(statement)

    def get(self, session: Session, document_id: UUID) -> Document | None:
        statement = (
            select(Document)
            .where(Document.id == document_id, Document.is_deleted.is_(False))
            .options(selectinload(Document.revisions).selectinload(DocumentRevision.pages))
        )
        return session.scalar(statement)

    def get_in_project(
        self, session: Session, project_id: UUID, document_id: UUID
    ) -> Document | None:
        statement = (
            select(Document)
            .where(
                Document.id == document_id,
                Document.project_id == project_id,
                Document.is_deleted.is_(False),
            )
            .options(selectinload(Document.revisions).selectinload(DocumentRevision.pages))
        )
        return session.scalar(statement)

    def list_in_project(
        self, session: Session, project_id: UUID, offset: int, limit: int
    ) -> list[Document]:
        statement = (
            select(Document)
            .where(Document.project_id == project_id, Document.is_deleted.is_(False))
            .options(selectinload(Document.revisions).selectinload(DocumentRevision.pages))
            .order_by(Document.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(session.scalars(statement).unique())

    def get_revision(
        self, session: Session, document_id: UUID, revision_id: UUID
    ) -> DocumentRevision | None:
        statement = (
            select(DocumentRevision)
            .join(Document)
            .where(
                DocumentRevision.id == revision_id,
                DocumentRevision.document_id == document_id,
                Document.is_deleted.is_(False),
            )
            .options(selectinload(DocumentRevision.pages))
        )
        return session.scalar(statement)

    def get_revisions_for_document(
        self,
        session: Session,
        document_id: UUID,
        revision_ids: set[UUID],
    ) -> list[DocumentRevision]:
        statement = (
            select(DocumentRevision)
            .where(
                DocumentRevision.document_id == document_id,
                DocumentRevision.id.in_(revision_ids),
            )
            .options(selectinload(DocumentRevision.pages))
        )
        return list(session.scalars(statement))

    def list_pages(self, session: Session, revision_id: UUID) -> list[DocumentPage]:
        statement = (
            select(DocumentPage)
            .where(DocumentPage.revision_id == revision_id)
            .order_by(DocumentPage.page_number)
        )
        return list(session.scalars(statement))
