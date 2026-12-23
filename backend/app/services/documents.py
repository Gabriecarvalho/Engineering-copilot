from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.document import (
    Document,
    DocumentPage,
    DocumentRevision,
    IndexingStatus,
    ProcessingStatus,
)
from app.repositories.documents import DocumentRepository
from app.repositories.projects import ProjectRepository
from app.services.errors import (
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.services.storage import DocumentStorage, StoredFile


class DocumentService:
    def __init__(
        self,
        storage: DocumentStorage,
        max_upload_size_bytes: int,
        documents: DocumentRepository | None = None,
        projects: ProjectRepository | None = None,
    ) -> None:
        self.storage = storage
        self.max_upload_size_bytes = max_upload_size_bytes
        self.documents = documents or DocumentRepository()
        self.projects = projects or ProjectRepository()

    def create_document(
        self,
        session: Session,
        project_id: UUID,
        source: BinaryIO,
        filename: str | None,
        name: str | None,
        description: str | None,
        document_type: str,
        revision_number: str,
    ) -> tuple[Document, DocumentRevision]:
        if self.projects.get(session, project_id) is None:
            raise ResourceNotFoundError("project_not_found")

        stored = self.storage.store_pdf(source, filename, self.max_upload_size_bytes)
        fallback_name = Path(stored.original_filename).stem or "Untitled document"
        document = Document(
            project_id=project_id,
            name=(name or fallback_name).strip(),
            description=description,
            document_type=document_type.strip(),
        )
        revision = self._new_revision(revision_number, stored)
        document.revisions.append(revision)
        session.add(document)
        self._commit_with_file_cleanup(session, stored.relative_path)
        document = self._load_document(session, document.id)
        return document, self._get_revision_by_number(document, revision_number)

    def add_revision(
        self,
        session: Session,
        document_id: UUID,
        source: BinaryIO,
        filename: str | None,
        revision_number: str,
    ) -> tuple[Document, DocumentRevision]:
        document = self.get(session, document_id)
        stored = self.storage.store_pdf(source, filename, self.max_upload_size_bytes)
        document.revisions.append(self._new_revision(revision_number, stored))
        self._commit_with_file_cleanup(session, stored.relative_path)
        document = self._load_document(session, document.id)
        return document, self._get_revision_by_number(document, revision_number)

    def get(self, session: Session, document_id: UUID) -> Document:
        document = self.documents.get(session, document_id)
        if document is None:
            raise ResourceNotFoundError("document_not_found")
        return document

    def list_in_project(
        self, session: Session, project_id: UUID, offset: int, limit: int
    ) -> list[Document]:
        if self.projects.get(session, project_id) is None:
            raise ResourceNotFoundError("project_not_found")
        return self.documents.list_in_project(session, project_id, offset, limit)

    def get_revision(
        self, session: Session, document_id: UUID, revision_id: UUID
    ) -> DocumentRevision:
        self.get(session, document_id)
        revision = self.documents.get_revision(session, document_id, revision_id)
        if revision is None:
            raise ResourceNotFoundError("document_revision_not_found")
        return revision

    def list_pages(
        self, session: Session, document_id: UUID, revision_id: UUID
    ) -> list[DocumentPage]:
        revision = self.get_revision(session, document_id, revision_id)
        if revision.processing_status != ProcessingStatus.COMPLETED:
            raise ResourceConflictError("document_revision_not_processed")
        return self.documents.list_pages(session, revision.id)

    def queue_indexing(
        self, session: Session, document_id: UUID, revision_id: UUID
    ) -> DocumentRevision:
        revision = self.get_revision(session, document_id, revision_id)
        if revision.processing_status != ProcessingStatus.COMPLETED:
            raise ResourceConflictError("document_revision_not_processed")
        if revision.indexing_status in {IndexingStatus.PENDING, IndexingStatus.PROCESSING}:
            raise ResourceConflictError("document_revision_indexing_in_progress")
        revision.indexing_status = IndexingStatus.PENDING
        revision.indexing_error = None
        session.commit()
        return revision

    def archive(self, session: Session, document_id: UUID) -> None:
        document = self.get(session, document_id)
        document.is_deleted = True
        session.commit()

    def file_path(self, session: Session, document_id: UUID, revision_id: UUID) -> tuple[Path, str]:
        revision = self.get_revision(session, document_id, revision_id)
        path = self.storage.path_for(revision.file_path)
        if not path.is_file():
            raise ResourceNotFoundError("document_file_not_found")
        return path, revision.original_filename

    def _load_document(self, session: Session, document_id: UUID) -> Document:
        document = self.documents.get(session, document_id)
        if document is None:
            raise ResourceNotFoundError("document_not_found")
        return document

    @staticmethod
    def _get_revision_by_number(
        document: Document, revision_number: str
    ) -> DocumentRevision:
        normalized_number = revision_number.strip()
        for revision in document.revisions:
            if revision.revision_number == normalized_number:
                return revision
        raise ResourceNotFoundError("document_revision_not_found")

    @staticmethod
    def _new_revision(revision_number: str, stored: StoredFile) -> DocumentRevision:
        return DocumentRevision(
            revision_number=revision_number.strip(),
            file_path=stored.relative_path,
            file_hash=stored.sha256,
            original_filename=stored.original_filename,
            mime_type="application/pdf",
            processing_status=ProcessingStatus.PENDING,
        )

    def _commit_with_file_cleanup(self, session: Session, relative_path: str) -> None:
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            self.storage.delete(relative_path)
            raise ResourceConflictError("document_revision_already_exists") from exc
        except SQLAlchemyError:
            session.rollback()
            self.storage.delete(relative_path)
            raise
