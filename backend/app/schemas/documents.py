from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.document import IndexingStatus, ProcessingStatus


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
    indexing_status: IndexingStatus
    indexing_error: str | None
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


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    document_id: UUID | None = None
    revision_id: UUID | None = None
    limit: int = Field(default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("query_must_not_be_empty")
        return normalized


class SearchResultRead(BaseModel):
    chunk_id: UUID
    document_id: UUID
    document_name: str
    revision_id: UUID
    revision_number: str
    page_number: int
    chunk_index: int
    content: str
    similarity_score: float


class SearchResponse(BaseModel):
    project_id: UUID
    query: str
    results: list[SearchResultRead]
