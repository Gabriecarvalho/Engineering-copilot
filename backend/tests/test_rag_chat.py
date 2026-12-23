import pymupdf
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.ai.llm.service import ChatTurn, EvidenceSource
from app.api.v1.dependencies import get_language_model_service, get_search_service
from app.main import app
from app.models.document import DocumentChunk
from app.schemas.documents import SearchResponse, SearchResultRead


def create_pdf(text: str) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


class DatabaseSearchService:
    def search(self, session: Session, project_id, request) -> SearchResponse:
        chunk = session.scalar(select(DocumentChunk).limit(1))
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
                    similarity_score=0.93,
                )
            ],
        )


class EmptySearchService:
    def search(self, session: Session, project_id, request) -> SearchResponse:
        return SearchResponse(project_id=project_id, query=request.query, results=[])


class RecordingLanguageModel:
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[ChatTurn], list[EvidenceSource]]] = []

    def generate(
        self,
        question: str,
        history: list[ChatTurn],
        sources: list[EvidenceSource],
    ) -> str:
        self.calls.append((question, history, sources))
        return "A pressão nominal indicada é 10 bar [S1]."


class UnusedLanguageModel:
    def generate(self, question, history, sources) -> str:
        raise AssertionError("The language model must not be called without evidence.")


class UnknownCitationLanguageModel:
    def generate(self, question, history, sources) -> str:
        return "Resposta sem fonte válida [S9]."


def create_project_and_document(client: TestClient) -> str:
    project = client.post(
        "/api/v1/projects",
        json={"name": "Projeto RAG", "code": "rag"},
    )
    assert project.status_code == 201
    project_id = project.json()["id"]
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Especificação", "revision_number": "01"},
        files={
            "file": (
                "especificacao.pdf",
                create_pdf("Pressao nominal: 10 bar"),
                "application/pdf",
            )
        },
    )
    assert upload.status_code == 202
    return project_id


def test_question_saves_citations_and_scopes_conversation_to_project(
    api_client: TestClient,
) -> None:
    project_id = create_project_and_document(api_client)
    language_model = RecordingLanguageModel()
    app.dependency_overrides[get_search_service] = lambda: DatabaseSearchService()
    app.dependency_overrides[get_language_model_service] = lambda: language_model

    first = api_client.post(
        f"/api/v1/projects/{project_id}/questions",
        json={"question": "Qual é a pressão nominal?"},
    )
    assert first.status_code == 200
    answer = first.json()
    assert answer["answer"] == "A pressão nominal indicada é 10 bar [S1]."
    assert answer["sources"][0]["citation"] == "[S1]"
    assert answer["sources"][0]["document_name"] == "Especificação"
    assert answer["sources"][0]["revision_number"] == "01"
    assert answer["sources"][0]["page_number"] == 1

    second = api_client.post(
        f"/api/v1/projects/{project_id}/questions",
        json={
            "question": "E em qual página?",
            "conversation_id": answer["conversation_id"],
        },
    )
    assert second.status_code == 200
    assert [turn.role for turn in language_model.calls[1][1]] == ["user", "assistant"]

    history = api_client.get(
        f"/api/v1/projects/{project_id}/conversations/{answer['conversation_id']}"
    )
    assert history.status_code == 200
    assert len(history.json()["messages"]) == 4
    assert history.json()["messages"][1]["sources"][0]["citation"] == "[S1]"

    other_project = api_client.post(
        "/api/v1/projects",
        json={"name": "Outro projeto", "code": "outro"},
    ).json()["id"]
    hidden = api_client.get(
        f"/api/v1/projects/{other_project}/conversations/{answer['conversation_id']}"
    )
    assert hidden.status_code == 404


def test_question_without_retrieved_evidence_skips_model(
    api_client: TestClient,
) -> None:
    project = api_client.post(
        "/api/v1/projects",
        json={"name": "Projeto vazio", "code": "vazio"},
    )
    project_id = project.json()["id"]
    app.dependency_overrides[get_search_service] = lambda: EmptySearchService()
    app.dependency_overrides[get_language_model_service] = lambda: UnusedLanguageModel()

    response = api_client.post(
        f"/api/v1/projects/{project_id}/questions",
        json={"question": "Qual é a pressão nominal?"},
    )

    assert response.status_code == 200
    assert "evidências documentais suficientes" in response.json()["answer"]
    assert response.json()["sources"] == []


def test_unknown_model_citation_is_rejected_without_saving_conversation(
    api_client: TestClient,
) -> None:
    project_id = create_project_and_document(api_client)
    app.dependency_overrides[get_search_service] = lambda: DatabaseSearchService()
    app.dependency_overrides[get_language_model_service] = (
        lambda: UnknownCitationLanguageModel()
    )

    response = api_client.post(
        f"/api/v1/projects/{project_id}/questions",
        json={"question": "Qual é a pressão nominal?"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "llm_response_contains_unknown_citation"
    conversations = api_client.get(
        f"/api/v1/projects/{project_id}/conversations"
    )
    assert conversations.json() == []
