from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project import Project


class ProjectRepository:
    def get(self, session: Session, project_id: UUID) -> Project | None:
        return session.get(Project, project_id)

    def list(self, session: Session, offset: int, limit: int) -> list[Project]:
        statement = select(Project).order_by(Project.created_at.desc()).offset(offset).limit(limit)
        return list(session.scalars(statement))

    def add(self, session: Session, project: Project) -> Project:
        session.add(project)
        session.flush()
        return project
