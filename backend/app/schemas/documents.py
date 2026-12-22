from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import ProcessingStatus


class DocumentPageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page_number: int
    content: str


class DocumentRevisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    revision_number: str
    original_filename: str
    file_hash: str
    mime_type: str
    processing_status: ProcessingStatus
    processing_error: str | None
    page_count: int
    created_at: datetime


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    description: str | None
    document_type: str
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    revisions: list[DocumentRevisionRead] = Field(default_factory=list)


class DocumentPageListRead(BaseModel):
    document_id: UUID
    revision_id: UUID
    processing_status: ProcessingStatus
    pages: list[DocumentPageRead]
