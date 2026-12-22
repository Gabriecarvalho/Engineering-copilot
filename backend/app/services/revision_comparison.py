from difflib import SequenceMatcher
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.llm.service import (
    LanguageModelService,
    RevisionAnalysis,
    RevisionChangeEvidence,
    RevisionChangeType,
)
from app.models.document import DocumentPage, DocumentRevision, ProcessingStatus
from app.repositories.documents import DocumentRepository
from app.repositories.projects import ProjectRepository
from app.schemas.revisions import (
    RevisionChangeRead,
    RevisionComparisonRead,
    RevisionComparisonRequest,
)
from app.services.errors import ResourceConflictError, ResourceNotFoundError


class RevisionComparisonService:
    def __init__(
        self,
        language_model: LanguageModelService,
        documents: DocumentRepository | None = None,
        projects: ProjectRepository | None = None,
    ) -> None:
        self.language_model = language_model
        self.documents = documents or DocumentRepository()
        self.projects = projects or ProjectRepository()

    def compare(
        self,
        session: Session,
        project_id: UUID,
        document_id: UUID,
        request: RevisionComparisonRequest,
    ) -> RevisionComparisonRead:
        if self.projects.get(session, project_id) is None:
            raise ResourceNotFoundError("project_not_found")
        document = self.documents.get_active_in_project(
            session, project_id, document_id
        )
        if document is None:
            raise ResourceNotFoundError("document_not_found")

        revisions = {
            revision.id: revision
            for revision in self.documents.get_revisions_for_document(
                session,
                document.id,
                {request.old_revision_id, request.new_revision_id},
            )
        }
        if len(revisions) != 2:
            raise ResourceNotFoundError("document_revision_not_found")

        old_revision = revisions[request.old_revision_id]
        new_revision = revisions[request.new_revision_id]
        if (
            old_revision.processing_status != ProcessingStatus.COMPLETED
            or new_revision.processing_status != ProcessingStatus.COMPLETED
        ):
            raise ResourceConflictError("document_revision_not_processed")

        evidence = self._diff_pages(old_revision.pages, new_revision.pages)
        if evidence:
            analysis = self.language_model.analyze_revision_changes(evidence)
            changes = self._build_report_changes(evidence, analysis)
            summary = analysis.summary
        else:
            changes = []
            summary = "As revisões não apresentam diferenças textuais nos trechos extraídos."

        return RevisionComparisonRead(
            document_id=document.id,
            document_name=document.name,
            old_revision_id=old_revision.id,
            old_revision_number=old_revision.revision_number,
            new_revision_id=new_revision.id,
            new_revision_number=new_revision.revision_number,
            summary=summary,
            changes=changes,
        )

    @classmethod
    def _diff_pages(
        cls,
        old_pages: list[DocumentPage],
        new_pages: list[DocumentPage],
    ) -> list[RevisionChangeEvidence]:
        old_lines = cls._page_lines(old_pages)
        new_lines = cls._page_lines(new_pages)
        matcher = SequenceMatcher(
            a=[line[1] for line in old_lines],
            b=[line[1] for line in new_lines],
            autojunk=True,
        )
        changes: list[RevisionChangeEvidence] = []
        for operation, old_start, old_end, new_start, new_end in matcher.get_opcodes():
            if operation == "equal":
                continue
            change_type = {
                "insert": RevisionChangeType.ADDED,
                "delete": RevisionChangeType.REMOVED,
                "replace": RevisionChangeType.MODIFIED,
            }[operation]
            old_selection = old_lines[old_start:old_end]
            new_selection = new_lines[new_start:new_end]
            changes.append(
                RevisionChangeEvidence(
                    change_id=f"change-{len(changes) + 1}",
                    change_type=change_type,
                    old_text="\n".join(line for _, line in old_selection),
                    new_text="\n".join(line for _, line in new_selection),
                    old_pages=tuple(dict.fromkeys(page for page, _ in old_selection)),
                    new_pages=tuple(dict.fromkeys(page for page, _ in new_selection)),
                )
            )
        return changes

    @staticmethod
    def _page_lines(pages: list[DocumentPage]) -> list[tuple[int, str]]:
        return [
            (page.page_number, line)
            for page in pages
            for line in page.content.splitlines()
        ]

    @staticmethod
    def _build_report_changes(
        evidence: list[RevisionChangeEvidence],
        analysis: RevisionAnalysis,
    ) -> list[RevisionChangeRead]:
        analyses = {item.change_id: item for item in analysis.changes}
        return [
            RevisionChangeRead(
                change_id=item.change_id,
                change_type=item.change_type,
                category=analyses[item.change_id].category,
                old_text=item.old_text,
                new_text=item.new_text,
                summary=analyses[item.change_id].summary,
                old_pages=list(item.old_pages),
                new_pages=list(item.new_pages),
            )
            for item in evidence
        ]
