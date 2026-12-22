from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

from app.ai.embeddings.service import SentenceTransformerEmbeddingService
from app.api.v1.dependencies import get_embedding_service
from app.main import app


def create_pdf(*page_texts: str) -> bytes:
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), text)
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


def create_project(client: TestClient) -> str:
    response = client.post(
        "/api/v1/projects",
        json={"name": "Projeto Piloto", "code": "nr-piloto", "area": "Energia"},
    )
    assert response.status_code == 201
    assert response.json()["code"] == "NR-PILOTO"
    return response.json()["id"]


def test_projects_normalize_codes_reject_duplicates_and_allow_updates(
    api_client: TestClient,
) -> None:
    project_id = create_project(api_client)
    duplicate = api_client.post(
        "/api/v1/projects",
        json={"name": "Outro projeto", "code": "NR-PILOTO"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "project_code_already_exists"

    updated = api_client.patch(
        f"/api/v1/projects/{project_id}",
        json={"name": "Projeto Piloto Atualizado", "area": "Mineração"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Projeto Piloto Atualizado"
    assert updated.json()["area"] == "Mineração"


def test_upload_process_version_and_download_pdf(api_client: TestClient) -> None:
    project_id = create_project(api_client)
    first_pdf = create_pdf("Requisitos de projeto", "Pressao nominal: 10 bar")

    response = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Especificacao", "revision_number": "01"},
        files={"file": (r"..\especificacao.pdf", first_pdf, "application/pdf")},
    )

    assert response.status_code == 202
    document = response.json()
    first_revision = document["revisions"][0]
    assert first_revision["processing_status"] == "PENDING"
    assert first_revision["original_filename"] == "especificacao.pdf"

    status_response = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{first_revision['id']}"
    )
    assert status_response.status_code == 200
    assert status_response.json()["processing_status"] == "COMPLETED"
    assert status_response.json()["indexing_status"] == "COMPLETED"
    assert status_response.json()["page_count"] == 2

    page_response = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{first_revision['id']}/pages"
    )
    assert page_response.status_code == 200
    assert [page["page_number"] for page in page_response.json()["pages"]] == [1, 2]
    assert "Pressao nominal: 10 bar" in page_response.json()["pages"][1]["content"]

    download = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{first_revision['id']}/download"
    )
    assert download.status_code == 200
    assert download.content == first_pdf

    second_pdf = create_pdf("Pressao nominal: 12 bar")
    revision_response = api_client.post(
        f"/api/v1/documents/{document['id']}/revisions",
        data={"revision_number": "02"},
        files={"file": ("especificacao-r02.pdf", second_pdf, "application/pdf")},
    )

    assert revision_response.status_code == 202
    revisions = api_client.get(f"/api/v1/documents/{document['id']}").json()["revisions"]
    assert {revision["revision_number"] for revision in revisions} == {"01", "02"}
    assert all(revision["processing_status"] == "COMPLETED" for revision in revisions)
    assert all(revision["indexing_status"] == "COMPLETED" for revision in revisions)


def test_upload_rejects_non_pdf_and_oversized_files(api_client: TestClient) -> None:
    project_id = create_project(api_client)
    non_pdf = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"revision_number": "01"},
        files={"file": ("notes.txt", b"not a PDF", "text/plain")},
    )
    assert non_pdf.status_code == 415
    assert non_pdf.json()["detail"] == "unsupported_file_extension"

    oversized = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"revision_number": "01"},
        files={
            "file": (
                "oversized.pdf",
                b"%PDF-1.7\n" + b"x" * (1024 * 1024),
                "application/pdf",
            )
        },
    )
    assert oversized.status_code == 413
    assert oversized.json()["detail"] == "upload_exceeds_size_limit"


def test_corrupt_pdf_fails_processing_and_duplicate_revision_is_rejected(
    api_client: TestClient,
) -> None:
    project_id = create_project(api_client)
    upload = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Documento", "revision_number": "01"},
        files={"file": ("document.pdf", b"%PDF-1.7\ncorrupt", "application/pdf")},
    )
    assert upload.status_code == 202
    document = upload.json()
    revision = document["revisions"][0]
    status_response = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{revision['id']}"
    )
    assert status_response.status_code == 200
    assert status_response.json()["processing_status"] == "FAILED"
    assert status_response.json()["processing_error"] == "invalid_or_corrupted_pdf"
    assert status_response.json()["indexing_status"] == "FAILED"
    assert status_response.json()["indexing_error"] == "document_processing_failed"

    duplicate = api_client.post(
        f"/api/v1/documents/{document['id']}/revisions",
        data={"revision_number": "01"},
        files={"file": ("document-copy.pdf", create_pdf("Updated"), "application/pdf")},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "document_revision_already_exists"


def test_revision_indexing_can_be_retried(api_client: TestClient) -> None:
    project_id = create_project(api_client)
    upload = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Documento", "revision_number": "01"},
        files={"file": ("document.pdf", create_pdf("Conteudo tecnico"), "application/pdf")},
    )
    document = upload.json()
    revision_id = document["revisions"][0]["id"]

    retry = api_client.post(
        f"/api/v1/documents/{document['id']}/revisions/{revision_id}/index"
    )

    assert retry.status_code == 202
    assert retry.json()["indexing_status"] == "PENDING"
    status_response = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{revision_id}"
    )
    assert status_response.json()["indexing_status"] == "COMPLETED"


def test_missing_embedding_model_does_not_discard_extracted_pages(
    api_client: TestClient, tmp_path: Path
) -> None:
    project_id = create_project(api_client)
    app.dependency_overrides[get_embedding_service] = lambda: SentenceTransformerEmbeddingService(
        tmp_path / "missing-model"
    )
    upload = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Documento", "revision_number": "01"},
        files={"file": ("document.pdf", create_pdf("Texto extraido"), "application/pdf")},
    )
    assert upload.status_code == 202
    document = upload.json()
    revision = document["revisions"][0]

    status_response = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{revision['id']}"
    )
    pages_response = api_client.get(
        f"/api/v1/documents/{document['id']}/revisions/{revision['id']}/pages"
    )

    assert status_response.json()["processing_status"] == "COMPLETED"
    assert status_response.json()["indexing_status"] == "FAILED"
    assert status_response.json()["indexing_error"] == "embedding_model_not_found"
    assert pages_response.status_code == 200
    assert "Texto extraido" in pages_response.json()["pages"][0]["content"]


def test_archived_documents_are_hidden_from_project_listing(api_client: TestClient) -> None:
    project_id = create_project(api_client)
    upload = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Documento", "revision_number": "01"},
        files={"file": ("document.pdf", create_pdf("Conteudo"), "application/pdf")},
    )
    document_id = upload.json()["id"]

    archived = api_client.delete(f"/api/v1/documents/{document_id}")
    listing = api_client.get(f"/api/v1/projects/{project_id}/documents")

    assert archived.status_code == 204
    assert listing.status_code == 200
    assert listing.json() == []
