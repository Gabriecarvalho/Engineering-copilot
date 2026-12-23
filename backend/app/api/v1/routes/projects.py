from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_project_service
from app.db.session import get_db
from app.schemas.projects import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.projects import ProjectService

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    data: ProjectCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectRead:
    return service.create(session, data)


@router.get("", response_model=list[ProjectRead])
def list_projects(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ProjectService, Depends(get_project_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[ProjectRead]:
    return service.list(session, offset, limit)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectRead:
    return service.get(session, project_id)


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: UUID,
    data: ProjectUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectRead:
    return service.update(session, project_id, data)
