from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.embeddings.service import EmbeddingService
from app.repositories.projects import ProjectRepository
from app.repositories.vector_search import VectorSearchRepository
from app.schemas.documents import SearchRequest, SearchResponse, SearchResultRead
from app.services.errors import ResourceNotFoundError


class SemanticSearchService:
    def __init__(
        self,
        embeddings: EmbeddingService,
        repository: VectorSearchRepository | None = None,
        projects: ProjectRepository | None = None,
    ) -> None:
        self.embeddings = embeddings
        self.repository = repository or VectorSearchRepository()
        self.projects = projects or ProjectRepository()

    def search(
        self,
        session: Session,
        project_id: UUID,
        request: SearchRequest,
    ) -> SearchResponse:
        if self.projects.get(session, project_id) is None:
            raise ResourceNotFoundError("project_not_found")

        query_embedding = self.embeddings.embed_query(request.query)
        matches = self.repository.search(
            session=session,
            project_id=project_id,
            query_embedding=query_embedding,
            limit=request.limit,
            document_id=request.document_id,
            revision_id=request.revision_id,
        )
        return SearchResponse(
            project_id=project_id,
            query=request.query,
            results=[
                SearchResultRead(
                    chunk_id=match.chunk_id,
                    document_id=match.document_id,
                    document_name=match.document_name,
                    revision_id=match.revision_id,
                    revision_number=match.revision_number,
                    page_number=match.page_number,
                    chunk_index=match.chunk_index,
                    content=match.content,
                    similarity_score=match.similarity_score,
                )
                for match in matches
            ],
        )
