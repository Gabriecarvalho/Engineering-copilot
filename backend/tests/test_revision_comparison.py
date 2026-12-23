import pymupdf
from fastapi.testclient import TestClient

from app.ai.llm.service import (
    RevisionAnalysis,
    RevisionChangeAnalysis,
    RevisionChangeCategory,
    RevisionChangeType,
)
from app.api.v1.dependencies import get_revision_comparison_service
from app.models.document import DocumentPage
from app.main import app
from app.services.revision_comparison import RevisionComparisonService


def create_pdf(*pages: str) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        page.insert_text((72, 72), text)
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


class RecordingLanguageModel:
    def __init__(self) -> None:
        self.changes = []

    def generate(self, question, history, sources) -> str:
        raise AssertionError("Chat generation is not used for revision analysis.")

    def analyze_revision_changes(self, changes) -> RevisionAnalysis:
        self.changes = list(changes)
        return RevisionAnalysis(
            summary="A pressão nominal e a responsabilidade de instalação mudaram.",
            changes=tuple(
                RevisionChangeAnalysis(
                    change_id=change.change_id,
                    category=(
                        RevisionChangeCategory.NUMERIC_VALUE
                        if "pressure" in change.old_text.lower()
                        or "pressure" in change.new_text.lower()
                        else RevisionChangeCategory.RESPONSIBILITY
                    ),
                    summary=f"Análise de {change.change_id}.",
                )
                for change in changes
            ),
        )


class UnusedLanguageModel:
    def generate(self, question, history, sources) -> str:
        raise AssertionError("Not used.")

    def analyze_revision_changes(self, changes) -> RevisionAnalysis:
        raise AssertionError("Identical revisions should not call the model.")


def create_document_with_two_revisions(
    client: TestClient,
) -> tuple[str, str, str, str]:
    project = client.post(
        "/api/v1/projects",
        json={"name": "Projeto de engenharia", "code": "comparacao"},
    )
    assert project.status_code == 201
    project_id = project.json()["id"]
    first = client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Especificação", "revision_number": "01"},
        files={
            "file": (
                "spec-01.pdf",
                create_pdf(
                    "Required pressure: 10 bar.\nDocument status: approved.",
                    "Delivery deadline: 30 days.\nScope: package A.",
                ),
                "application/pdf",
            )
        },
    )
    assert first.status_code == 202
    document_id = first.json()["id"]
    second = client.post(
        f"/api/v1/documents/{document_id}/revisions",
        data={"revision_number": "02"},
        files={
            "file": (
                "spec-02.pdf",
                create_pdf(
                    "Required pressure: 12 bar.\nDocument status: approved.",
                    "Supplier is responsible for installation.\nScope: package A.",
                ),
                "application/pdf",
            )
        },
    )
    assert second.status_code == 202
    revision_ids = {
        revision["revision_number"]: revision["id"]
        for revision in second.json()["revisions"]
    }
    return project_id, document_id, revision_ids["01"], revision_ids["02"]


def test_comparison_returns_textual_diffs_semantic_categories_and_page_refs(
    api_client: TestClient,
) -> None:
    project_id, document_id, old_revision_id, new_revision_id = (
        create_document_with_two_revisions(api_client)
    )
    language_model = RecordingLanguageModel()
    app.dependency_overrides[get_revision_comparison_service] = lambda: (
        RevisionComparisonService(language_model)
    )

    response = api_client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/comparisons",
        json={
            "old_revision_id": old_revision_id,
            "new_revision_id": new_revision_id,
        },
    )

    assert response.status_code == 200
    report = response.json()
    assert report["old_revision_number"] == "01"
    assert report["new_revision_number"] == "02"
    assert len(report["changes"]) == len(language_model.changes) == 2
    numeric_change = next(
        change for change in report["changes"] if change["category"] == "NUMERIC_VALUE"
    )
    assert numeric_change["change_type"] == "MODIFIED"
    assert "10 bar" in numeric_change["old_text"]
    assert "12 bar" in numeric_change["new_text"]
    assert numeric_change["old_pages"] == [1]
    assert numeric_change["new_pages"] == [1]
    responsibility_change = next(
        change for change in report["changes"] if change["category"] == "RESPONSIBILITY"
    )
    assert responsibility_change["old_pages"] == [2]
    assert responsibility_change["new_pages"] == [2]


def test_comparison_rejects_revisions_from_another_document(
    api_client: TestClient,
) -> None:
    project_id, document_id, old_revision_id, new_revision_id = (
        create_document_with_two_revisions(api_client)
    )
    other_document = api_client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"name": "Outro", "revision_number": "01"},
        files={
            "file": (
                "other.pdf",
                create_pdf("Other content."),
                "application/pdf",
            )
        },
    )
    other_revision_id = other_document.json()["revisions"][0]["id"]

    response = api_client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/comparisons",
        json={
            "old_revision_id": old_revision_id,
            "new_revision_id": other_revision_id,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "document_revision_not_found"


def test_comparison_rejects_documents_outside_project(
    api_client: TestClient,
) -> None:
    project_id, document_id, old_revision_id, new_revision_id = (
        create_document_with_two_revisions(api_client)
    )
    other_project = api_client.post(
        "/api/v1/projects",
        json={"name": "Outro projeto", "code": "outro-projeto"},
    ).json()["id"]

    response = api_client.post(
        f"/api/v1/projects/{other_project}/documents/{document_id}/comparisons",
        json={
            "old_revision_id": old_revision_id,
            "new_revision_id": new_revision_id,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "document_not_found"


def test_comparison_rejects_identical_revision_ids(api_client: TestClient) -> None:
    project_id, document_id, revision_id, _ = create_document_with_two_revisions(api_client)

    response = api_client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/comparisons",
        json={"old_revision_id": revision_id, "new_revision_id": revision_id},
    )

    assert response.status_code == 422


def test_identical_revisions_return_empty_report_without_llm(
    api_client: TestClient,
) -> None:
    project = api_client.post(
        "/api/v1/projects",
        json={"name": "Projeto sem diferenças", "code": "sem-diferencas"},
    ).json()
    upload = api_client.post(
        f"/api/v1/projects/{project['id']}/documents",
        data={"name": "Documento", "revision_number": "01"},
        files={
            "file": ("doc-01.pdf", create_pdf("Stable technical text."), "application/pdf")
        },
    )
    document_id = upload.json()["id"]
    revision = api_client.post(
        f"/api/v1/documents/{document_id}/revisions",
        data={"revision_number": "02"},
        files={
            "file": ("doc-02.pdf", create_pdf("Stable technical text."), "application/pdf")
        },
    )
    revision_ids = {
        item["revision_number"]: item["id"] for item in revision.json()["revisions"]
    }
    app.dependency_overrides[get_revision_comparison_service] = lambda: (
        RevisionComparisonService(UnusedLanguageModel())
    )

    response = api_client.post(
        f"/api/v1/projects/{project['id']}/documents/{document_id}/comparisons",
        json={
            "old_revision_id": revision_ids["01"],
            "new_revision_id": revision_ids["02"],
        },
    )

    assert response.status_code == 200
    assert response.json()["changes"] == []
    assert "não apresentam diferenças" in response.json()["summary"]


def test_text_diff_preserves_blank_lines_as_real_changes() -> None:
    changes = RevisionComparisonService._diff_pages(
        [DocumentPage(page_number=1, content="Alpha\n\nBeta")],
        [DocumentPage(page_number=1, content="Alpha\n \nBeta")],
    )

    assert len(changes) == 1
    assert changes[0].old_text == ""
    assert changes[0].new_text == " "


def test_text_diff_identifies_added_and_removed_blocks() -> None:
    changes = RevisionComparisonService._diff_pages(
        [
            DocumentPage(
                page_number=2,
                content="Alpha\nRemoved requirement.\nShared section.\nOmega",
            )
        ],
        [
            DocumentPage(
                page_number=3,
                content="Alpha\nShared section.\nAdded requirement.\nOmega",
            )
        ],
    )

    assert [change.change_type for change in changes] == [
        RevisionChangeType.REMOVED,
        RevisionChangeType.ADDED,
    ]
    assert changes[0].old_text == "Removed requirement."
    assert changes[0].old_pages == (2,)
    assert changes[1].new_text == "Added requirement."
    assert changes[1].new_pages == (3,)
