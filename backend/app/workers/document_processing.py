import logging
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.document_processing.extractors.pdf import extract_pdf_pages
from app.models.document import DocumentPage, DocumentRevision, ProcessingStatus
from app.services.errors import DocumentProcessingError
from app.services.storage import DocumentStorage

logger = logging.getLogger(__name__)


def process_document_revision(
    revision_id: UUID,
    session_factory: sessionmaker[Session],
    storage: DocumentStorage,
) -> None:
    with session_factory() as session:
        revision = session.get(DocumentRevision, revision_id)
        if revision is None:
            raise LookupError(f"document_revision_not_found: {revision_id}")
        revision.processing_status = ProcessingStatus.PROCESSING
        revision.processing_error = None
        session.commit()
        relative_path = revision.file_path

    try:
        pages = extract_pdf_pages(storage.path_for(relative_path))
    except DocumentProcessingError as exc:
        failure_code = str(exc)
    except OSError:
        failure_code = "document_file_unavailable"
    else:
        failure_code = None

    if failure_code is not None:
        with session_factory() as session:
            revision = session.get(DocumentRevision, revision_id)
            if revision is None:
                raise LookupError(f"document_revision_not_found: {revision_id}")
            revision.processing_status = ProcessingStatus.FAILED
            revision.processing_error = failure_code
            session.commit()
        logger.warning(
            "Document revision processing failed",
            extra={"revision_id": str(revision_id), "error_code": failure_code},
        )
        return

    with session_factory() as session:
        revision = session.get(DocumentRevision, revision_id)
        if revision is None:
            raise LookupError(f"document_revision_not_found: {revision_id}")
        revision.pages = [
            DocumentPage(page_number=page_number, content=content)
            for page_number, content in pages
        ]
        revision.processing_status = ProcessingStatus.COMPLETED
        revision.processing_error = None
        session.commit()
