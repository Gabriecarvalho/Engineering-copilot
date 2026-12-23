from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_revision_comparison_service
from app.db.session import get_db
from app.schemas.revisions import RevisionComparisonRead, RevisionComparisonRequest
from app.services.revision_comparison import RevisionComparisonService

router = APIRouter(prefix="/api/v1/projects", tags=["revision comparison"])


@router.post(
    "/{project_id}/documents/{document_id}/comparisons",
    response_model=RevisionComparisonRead,
)
def compare_document_revisions(
    project_id: UUID,
    document_id: UUID,
    request: RevisionComparisonRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RevisionComparisonService, Depends(get_revision_comparison_service)],
) -> RevisionComparisonRead:
    return service.compare(session, project_id, document_id, request)
