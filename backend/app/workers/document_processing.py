import logging
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session, sessionmaker

from app.ai.embeddings.service import (
    EmbeddingGenerationError,
    EmbeddingModelUnavailableError,
    EmbeddingService,
)
from app.document_processing.chunking.text import chunk_pages
from app.document_processing.extractors.pdf import extract_pdf_pages
from app.models.document import (
    DocumentChunk,
    DocumentPage,
    DocumentRevision,
    IndexingStatus,
    ProcessingStatus,
)
from app.services.errors import DocumentProcessingError
from app.services.storage import DocumentStorage

logger = logging.getLogger(__name__)


def process_document_revision(
    revision_id: UUID,
    session_factory: sessionmaker[Session],
    storage: DocumentStorage,
    embeddings: EmbeddingService,
    chunk_size_chars: int = 1200,
    chunk_overlap_chars: int = 150,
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
            revision.indexing_status = IndexingStatus.FAILED
            revision.indexing_error = "document_processing_failed"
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

    index_document_revision(
        revision_id,
        session_factory,
        embeddings,
        chunk_size_chars,
        chunk_overlap_chars,
    )


def index_document_revision(
    revision_id: UUID,
    session_factory: sessionmaker[Session],
    embeddings: EmbeddingService,
    chunk_size_chars: int = 1200,
    chunk_overlap_chars: int = 150,
) -> None:
    with session_factory() as session:
        revision = session.get(DocumentRevision, revision_id)
        if revision is None:
            raise LookupError(f"document_revision_not_found: {revision_id}")
        if revision.processing_status != ProcessingStatus.COMPLETED:
            revision.indexing_status = IndexingStatus.FAILED
            revision.indexing_error = "document_revision_not_processed"
            session.commit()
            return
        page_texts = [(page.page_number, page.content) for page in revision.pages]
        revision.indexing_status = IndexingStatus.PROCESSING
        revision.indexing_error = None
        session.commit()

    chunks = chunk_pages(page_texts, chunk_size_chars, chunk_overlap_chars)
    if not chunks:
        _mark_indexing_failed(session_factory, revision_id, "no_indexable_text")
        return

    try:
        vectors = embeddings.embed_passages([chunk.content for chunk in chunks])
        if len(vectors) != len(chunks):
            raise EmbeddingGenerationError("embedding_count_mismatch")
    except (EmbeddingModelUnavailableError, EmbeddingGenerationError) as exc:
        _mark_indexing_failed(session_factory, revision_id, str(exc))
        logger.warning(
            "Document revision indexing failed",
            extra={"revision_id": str(revision_id), "error_code": str(exc)},
        )
        return

    with session_factory() as session:
        revision = session.get(DocumentRevision, revision_id)
        if revision is None:
            raise LookupError(f"document_revision_not_found: {revision_id}")
        session.execute(
            delete(DocumentChunk).where(DocumentChunk.revision_id == revision_id)
        )
        session.flush()
        revision.chunks = [
            DocumentChunk(
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                content=chunk.content,
                chunk_metadata={"char_start": chunk.char_start, "char_end": chunk.char_end},
                embedding=vector,
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        revision.indexing_status = IndexingStatus.COMPLETED
        revision.indexing_error = None
        session.commit()


def _mark_indexing_failed(
    session_factory: sessionmaker[Session],
    revision_id: UUID,
    error_code: str,
) -> None:
    with session_factory() as session:
        revision = session.get(DocumentRevision, revision_id)
        if revision is None:
            raise LookupError(f"document_revision_not_found: {revision_id}")
        revision.indexing_status = IndexingStatus.FAILED
        revision.indexing_error = error_code
        session.commit()
