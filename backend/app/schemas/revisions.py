from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.ai.llm.service import RevisionChangeCategory, RevisionChangeType


class RevisionComparisonRequest(BaseModel):
    old_revision_id: UUID
    new_revision_id: UUID

    @model_validator(mode="after")
    def validate_distinct_revisions(self) -> "RevisionComparisonRequest":
        if self.old_revision_id == self.new_revision_id:
            raise ValueError("revision_ids_must_be_different")
        return self


class RevisionChangeRead(BaseModel):
    change_id: str
    change_type: RevisionChangeType
    category: RevisionChangeCategory
    old_text: str
    new_text: str
    summary: str
    old_pages: list[int] = Field(default_factory=list)
    new_pages: list[int] = Field(default_factory=list)


class RevisionComparisonRead(BaseModel):
    document_id: UUID
    document_name: str
    old_revision_id: UUID
    old_revision_number: str
    new_revision_id: UUID
    new_revision_number: str
    summary: str
    changes: list[RevisionChangeRead]
