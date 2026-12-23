from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, sessionmaker

from app.ai.embeddings.service import EmbeddingService
from app.api.v1.dependencies import (
    get_document_service,
    get_embedding_service,
    get_storage_service,
)
from app.core.config import Settings, get_settings
from app.db.session import get_db, get_session_factory
from app.schemas.documents import DocumentPageListRead, DocumentRead, DocumentRevisionRead
from app.services.documents import DocumentService
from app.services.storage import DocumentStorage
from app.workers.document_processing import index_document_revision, process_document_revision

router = APIRouter(prefix="/api/v1", tags=["documents"])


@router.get("/projects/{project_id}/documents", response_model=list[DocumentRead])
def list_project_documents(
    project_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[DocumentRead]:
    return service.list_in_project(session, project_id, offset, limit)


@router.post(
    "/projects/{project_id}/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_202_ACCEPTED,
)
def upload_document(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    storage: Annotated[DocumentStorage, Depends(get_storage_service)],
    embeddings: Annotated[EmbeddingService, Depends(get_embedding_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: Annotated[UploadFile, File()],
    name: Annotated[str | None, Form(max_length=255)] = None,
    description: Annotated[str | None, Form(max_length=4000)] = None,
    document_type: Annotated[str, Form(max_length=100)] = "technical",
    revision_number: Annotated[str, Form(min_length=1, max_length=50)] = "1",
) -> DocumentRead:
    document, revision = service.create_document(
        session=session,
        project_id=project_id,
        source=file.file,
        filename=file.filename,
        name=name,
        description=description,
        document_type=document_type,
        revision_number=revision_number,
    )
    background_tasks.add_task(
        process_document_revision,
        revision.id,
        session_factory,
        storage,
        embeddings,
        settings.chunk_size_chars,
        settings.chunk_overlap_chars,
    )
    return document


@router.get("/documents/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRead:
    return service.get(session, document_id)


@router.post(
    "/documents/{document_id}/revisions",
    response_model=DocumentRead,
    status_code=status.HTTP_202_ACCEPTED,
)
def upload_revision(
    document_id: UUID,
    background_tasks: BackgroundTasks,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    storage: Annotated[DocumentStorage, Depends(get_storage_service)],
    embeddings: Annotated[EmbeddingService, Depends(get_embedding_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: Annotated[UploadFile, File()],
    revision_number: Annotated[str, Form(min_length=1, max_length=50)],
) -> DocumentRead:
    document, revision = service.add_revision(
        session=session,
        document_id=document_id,
        source=file.file,
        filename=file.filename,
        revision_number=revision_number,
    )
    background_tasks.add_task(
        process_document_revision,
        revision.id,
        session_factory,
        storage,
        embeddings,
        settings.chunk_size_chars,
        settings.chunk_overlap_chars,
    )
    return document


@router.get(
    "/documents/{document_id}/revisions/{revision_id}",
    response_model=DocumentRevisionRead,
)
def get_document_revision(
    document_id: UUID,
    revision_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRevisionRead:
    return service.get_revision(session, document_id, revision_id)


@router.get(
    "/documents/{document_id}/revisions/{revision_id}/pages",
    response_model=DocumentPageListRead,
)
def get_revision_pages(
    document_id: UUID,
    revision_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentPageListRead:
    revision = service.get_revision(session, document_id, revision_id)
    pages = service.list_pages(session, document_id, revision_id)
    return DocumentPageListRead(
        document_id=document_id,
        revision_id=revision_id,
        processing_status=revision.processing_status,
        pages=pages,
    )


@router.post(
    "/documents/{document_id}/revisions/{revision_id}/index",
    response_model=DocumentRevisionRead,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_revision_indexing(
    document_id: UUID,
    revision_id: UUID,
    background_tasks: BackgroundTasks,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    embeddings: Annotated[EmbeddingService, Depends(get_embedding_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DocumentRevisionRead:
    revision = service.queue_indexing(session, document_id, revision_id)
    background_tasks.add_task(
        index_document_revision,
        revision.id,
        session_factory,
        embeddings,
        settings.chunk_size_chars,
        settings.chunk_overlap_chars,
    )
    return revision


@router.get("/documents/{document_id}/revisions/{revision_id}/download")
def download_revision(
    document_id: UUID,
    revision_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> FileResponse:
    path, filename = service.file_path(session, document_id, revision_id)
    return FileResponse(path, media_type="application/pdf", filename=filename)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_document(
    document_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> None:
    service.archive(session, document_id)
