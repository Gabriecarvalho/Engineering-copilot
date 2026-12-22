from collections.abc import Sequence
from uuid import UUID

import pymupdf
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.llm.service import (
    ChatTurn,
    EvidenceSource,
    RevisionAnalysis,
    RevisionChangeAnalysis,
    RevisionChangeCategory,
    RevisionChangeEvidence,
)
from app.api.v1.dependencies import (
    get_language_model_service,
    get_revision_comparison_service,
    get_search_service,
)
from app.main import app
from app.models.document import DocumentChunk
from app.schemas.documents import SearchRequest, SearchResponse, SearchResultRead
from app.services.revision_comparison import RevisionComparisonService


def create_pdf(*pages: str) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        page.insert_text((72, 72), text)
    content = document.tobytes()
    document.close()
    return content


class WorkflowSearchService:
    def search(
        self, session: Session, project_id: UUID, request: SearchRequest
    ) -> SearchResponse:
        statement = select(DocumentChunk).where(
            DocumentChunk.content.contains("Pressao de projeto: 12 bar")
        )
        if request.revision_id is not None:
            statement = statement.where(
                DocumentChunk.revision_id == request.revision_id
            )
        chunk = session.scalar(statement)
        assert chunk is not None
        revision = chunk.revision
        document = revision.document
        return SearchResponse(
            project_id=project_id,
            query=request.query,
            results=[
                SearchResultRead(
                    chunk_id=chunk.id,
                    document_id=document.id,
                    document_name=document.name,
                    revision_id=revision.id,
                    revision_number=revision.revision_number,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    similarity_score=0.99,
                )
            ],
        )


class WorkflowLanguageModel:
    def generate(
        self,
        question: str,
        history: Sequence[ChatTurn],
        sources: Sequence[EvidenceSource],
    ) -> str:
        return "A pressao de projeto na revisao atual e 12 bar [S1]."

    def analyze_revision_changes(
        self, changes: Sequence[RevisionChangeEvidence]
    ) -> RevisionAnalysis:
        return RevisionAnalysis(
            summary="A pressao de projeto aumentou.",
            changes=tuple(
                RevisionChangeAnalysis(
                    change_id=change.change_id,
                    category=(
                        RevisionChangeCategory.NUMERIC_VALUE
                        if "bar" in change.old_text.lower()
                        or "bar" in change.new_text.lower()
                        else RevisionChangeCategory.RESPONSIBILITY
                    ),
                    summary=f"Alteracao de {change.change_id}.",
                )
                for change in changes
            ),
        )


def test_mvp_document_to_answer_and_revision_comparison(
    api_client: TestClient,
) -> None:
    project_response = api_client.post(
        "/api/v1/projects",
        json={
            "name": "Projeto demonstrativo de bombeamento",
            "code": "NR-DEMO-PUMP",
            "area": "Energia",
        },
    )
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]

    first_upload = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Especificacao do sistema de bombeamento", "revision_number": "01"},
        files={
            "file": (
                "bombeamento-rev-01.pdf",
                create_pdf(
                    "Pressao de projeto: 10 bar\nMotor: 7.5 kW",
                    "Responsavel pela instalacao: contratada.",
                ),
                "application/pdf",
            )
        },
    )
    assert first_upload.status_code == 202
    document_id = first_upload.json()["id"]

    second_upload = api_client.post(
        f"/api/v1/documents/{document_id}/revisions",
        data={"revision_number": "02"},
        files={
            "file": (
                "bombeamento-rev-02.pdf",
                create_pdf(
                    "Pressao de projeto: 12 bar\nMotor: 7.5 kW",
                    "Responsavel pela instalacao: fornecedora.",
                ),
                "application/pdf",
            )
        },
    )
    assert second_upload.status_code == 202
    revisions = {
        revision["revision_number"]: revision["id"]
        for revision in second_upload.json()["revisions"]
    }
    revision_02_id = revisions["02"]
    for revision_id in revisions.values():
        status_response = api_client.get(
            f"/api/v1/documents/{document_id}/revisions/{revision_id}"
        )
        assert status_response.status_code == 200
        assert status_response.json()["processing_status"] == "COMPLETED"
        assert status_response.json()["indexing_status"] == "COMPLETED"

    overrides = app.dependency_overrides
    overrides[get_search_service] = lambda: WorkflowSearchService()
    language_model = WorkflowLanguageModel()
    overrides[get_language_model_service] = lambda: language_model
    overrides[get_revision_comparison_service] = lambda: RevisionComparisonService(
        language_model
    )

    search_response = api_client.post(
        f"/api/v1/projects/{project_id}/search",
        json={
            "query": "Pressao de projeto na revisao atual",
            "document_id": document_id,
            "revision_id": revision_02_id,
        },
    )
    assert search_response.status_code == 200
    assert search_response.json()["results"][0]["revision_number"] == "02"
    assert "12 bar" in search_response.json()["results"][0]["content"]

    answer_response = api_client.post(
        f"/api/v1/projects/{project_id}/questions",
        json={
            "question": "Qual e a pressao de projeto na revisao atual?",
            "document_id": document_id,
            "revision_id": revision_02_id,
        },
    )
    assert answer_response.status_code == 200
    answer = answer_response.json()
    assert "[S1]" in answer["answer"]
    assert answer["sources"][0]["revision_number"] == "02"
    assert answer["sources"][0]["page_number"] == 1
    assert answer["sources"][0]["citation"] == "[S1]"
    assert answer["sources"][0]["document_name"] == "Especificacao do sistema de bombeamento"

    comparison_response = api_client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/comparisons",
        json={
            "old_revision_id": revisions["01"],
            "new_revision_id": revision_02_id,
        },
    )
    assert comparison_response.status_code == 200
    report = comparison_response.json()
    assert report["old_revision_number"] == "01"
    assert report["new_revision_number"] == "02"
    assert any(
        "10 bar" in change["old_text"] and "12 bar" in change["new_text"]
        for change in report["changes"]
    )
    assert any(
        "contratada" in change["old_text"] and "fornecedora" in change["new_text"]
        for change in report["changes"]
    )
