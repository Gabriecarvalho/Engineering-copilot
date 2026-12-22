from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_search_service
from app.db.session import get_db
from app.schemas.documents import SearchRequest, SearchResponse
from app.services.vector_search import SemanticSearchService

router = APIRouter(prefix="/api/v1/projects", tags=["semantic search"])


@router.post("/{project_id}/search", response_model=SearchResponse)
def search_project_documents(
    project_id: UUID,
    request: SearchRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[SemanticSearchService, Depends(get_search_service)],
) -> SearchResponse:
    return service.search(session, project_id, request)
