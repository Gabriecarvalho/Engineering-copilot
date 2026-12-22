from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.project import Project
from app.repositories.projects import ProjectRepository
from app.schemas.projects import ProjectCreate, ProjectUpdate
from app.services.errors import ResourceConflictError, ResourceNotFoundError


class ProjectService:
    def __init__(self, repository: ProjectRepository | None = None) -> None:
        self.repository = repository or ProjectRepository()

    def create(self, session: Session, data: ProjectCreate) -> Project:
        project = Project(**data.model_dump())
        try:
            self.repository.add(session, project)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ResourceConflictError("project_code_already_exists") from exc
        session.refresh(project)
        return project

    def get(self, session: Session, project_id: UUID) -> Project:
        project = self.repository.get(session, project_id)
        if project is None:
            raise ResourceNotFoundError("project_not_found")
        return project

    def list(self, session: Session, offset: int, limit: int) -> list[Project]:
        return self.repository.list(session, offset, limit)

    def update(self, session: Session, project_id: UUID, data: ProjectUpdate) -> Project:
        project = self.get(session, project_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            raise
        session.refresh(project)
        return project
