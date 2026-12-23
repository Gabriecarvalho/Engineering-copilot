import builtins
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from app.ai.embeddings.service import (
    EmbeddingGenerationError,
    EmbeddingModelUnavailableError,
    SentenceTransformerEmbeddingService,
)
from app.api.v1.dependencies import get_embedding_service
from app.main import app
from app.document_processing.chunking.text import chunk_pages
from app.models.project import Project
from app.repositories.vector_search import RetrievedChunk, VectorSearchRepository
from app.schemas.documents import SearchRequest
from app.services.errors import ResourceNotFoundError
from app.services.vector_search import SemanticSearchService


class RecordingModel:
    def __init__(self, vector_size: int = 384) -> None:
        self.calls: list[list[str]] = []
        self.vector_size = vector_size
        self.normalize_embeddings = False

    def encode(
        self,
        sentences: list[str],
        *,
        batch_size: int,
        convert_to_numpy: bool,
        normalize_embeddings: bool,
        show_progress_bar: bool,
    ) -> list[list[float]]:
        self.calls.append(sentences)
        self.normalize_embeddings = normalize_embeddings
        return [[1.0] * self.vector_size for _ in sentences]


def test_embedding_service_uses_e5_prefixes_and_validates_dimensions(tmp_path: Path) -> None:
    model = RecordingModel()
    embeddings = SentenceTransformerEmbeddingService(tmp_path, model)

    passage_vectors = embeddings.embed_passages(["  trecho técnico  "])
    query_vector = embeddings.embed_query("  pressão nominal?  ")

    assert model.calls == [["passage: trecho técnico"], ["query: pressão nominal?"]]
    assert model.normalize_embeddings
    assert len(passage_vectors[0]) == len(query_vector) == 384

    invalid_model = RecordingModel(vector_size=3)
    with pytest.raises(EmbeddingGenerationError, match="embedding_dimension_mismatch"):
        SentenceTransformerEmbeddingService(tmp_path, invalid_model).embed_query("consulta")


def test_embedding_service_reports_missing_sentence_transformers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model_path = tmp_path / "model"
    model_path.mkdir()
    original_import = builtins.__import__

    def import_without_sentence_transformers(name, *args, **kwargs):
        if name == "sentence_transformers":
            raise ImportError("dependency not installed")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_sentence_transformers)
    with pytest.raises(
        EmbeddingModelUnavailableError, match="embedding_model_load_failed"
    ):
        SentenceTransformerEmbeddingService(model_path).embed_query("consulta")


def test_chunking_preserves_page_and_applies_overlap() -> None:
    chunks = chunk_pages([(4, "alpha beta gamma delta epsilon")], max_chars=12, overlap_chars=3)

    assert len(chunks) > 1
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert all(chunk.page_number == 4 for chunk in chunks)
    assert all(len(chunk.content) <= 12 for chunk in chunks)
    assert chunks[0].content[-3:] in chunks[1].content


class FakeEmbeddingService:
    def __init__(self) -> None:
        self.query: str | None = None

    def embed_passages(self, texts: Sequence[str]) -> list[list[float]]:
        return []

    def embed_query(self, text: str) -> list[float]:
        self.query = text
        return [0.25] * 384


class FakeProjectRepository:
    def __init__(self, exists: bool = True) -> None:
        self.exists = exists

    def get(self, session: Session, project_id: UUID) -> Project | None:
        if self.exists:
            return Project(id=project_id, name="Projeto", code="PROJETO")
        return None


class FakeVectorSearchRepository:
    def __init__(self) -> None:
        self.arguments: dict[str, object] = {}

    def search(
        self,
        session: Session,
        project_id: UUID,
        query_embedding: list[float],
        limit: int,
        document_id: UUID | None = None,
        revision_id: UUID | None = None,
    ) -> list[RetrievedChunk]:
        self.arguments = {
            "session": session,
            "project_id": project_id,
            "query_embedding": query_embedding,
            "limit": limit,
            "document_id": document_id,
            "revision_id": revision_id,
        }
        return [
            RetrievedChunk(
                chunk_id=uuid4(),
                document_id=document_id or uuid4(),
                document_name="Especificação",
                revision_id=uuid4(),
                revision_number="02",
                page_number=8,
                chunk_index=1,
                content="Pressão nominal de 10 bar.",
                similarity_score=0.91,
            )
        ]


def test_search_scopes_query_to_project_and_optional_document() -> None:
    project_id = uuid4()
    document_id = uuid4()
    embeddings = FakeEmbeddingService()
    repository = FakeVectorSearchRepository()
    service = SemanticSearchService(
        embeddings,
        repository,
        FakeProjectRepository(),
    )

    with Session() as session:
        response = service.search(
            session=session,
            project_id=project_id,
            request=SearchRequest(
                query="  pressão de operação  ", document_id=document_id, limit=3
            ),
        )

    assert embeddings.query == "pressão de operação"
    assert repository.arguments["project_id"] == project_id
    assert repository.arguments["query_embedding"] == [0.25] * 384
    assert repository.arguments["limit"] == 3
    assert repository.arguments["document_id"] == document_id
    assert response.results[0].document_id == document_id
    assert response.results[0].chunk_id is not None
    assert response.results[0].page_number == 8


def test_search_rejects_unknown_project_before_embedding() -> None:
    embeddings = FakeEmbeddingService()
    service = SemanticSearchService(
        embeddings,
        FakeVectorSearchRepository(),
        FakeProjectRepository(exists=False),
    )

    with Session() as session, pytest.raises(
        ResourceNotFoundError, match="project_not_found"
    ):
        service.search(session, uuid4(), SearchRequest(query="consulta"))

    assert embeddings.query is None


class RecordingSession:
    def __init__(self) -> None:
        self.statement = None

    def execute(self, statement: object) -> "RecordingResult":
        self.statement = statement
        return RecordingResult()


class RecordingResult:
    def all(self) -> list[tuple]:
        return []


def test_vector_search_statement_filters_active_completed_project_documents() -> None:
    project_id = uuid4()
    document_id = uuid4()
    revision_id = uuid4()
    session = RecordingSession()

    VectorSearchRepository().search(
        session,
        project_id,
        [0.0] * 384,
        limit=5,
        document_id=document_id,
        revision_id=revision_id,
    )

    statement = session.statement.compile(dialect=postgresql.dialect())
    sql = str(statement)
    assert "documents.project_id =" in sql
    assert "documents.is_deleted IS false" in sql
    assert "document_revisions.processing_status" in sql
    assert "document_revisions.indexing_status" in sql
    assert "document_chunks.embedding <=>" in sql
    assert project_id in statement.params.values()
    assert document_id in statement.params.values()
    assert revision_id in statement.params.values()


def test_search_reports_unavailable_local_model(api_client, tmp_path: Path) -> None:
    project_response = api_client.post(
        "/api/v1/projects",
        json={"name": "Projeto", "code": "busca"},
    )
    project_id = project_response.json()["id"]
    app.dependency_overrides[get_embedding_service] = lambda: SentenceTransformerEmbeddingService(
        tmp_path / "missing-model"
    )

    response = api_client.post(
        f"/api/v1/projects/{project_id}/search",
        json={"query": "pressão nominal"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "embedding_model_not_found"
