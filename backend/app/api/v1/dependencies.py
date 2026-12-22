from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.documents import DocumentService
from app.services.projects import ProjectService
from app.services.storage import DocumentStorage


def get_project_service() -> ProjectService:
    return ProjectService()


def get_storage_service(settings: Settings = Depends(get_settings)) -> DocumentStorage:
    return DocumentStorage(settings.storage_path)


def get_document_service(
    settings: Settings = Depends(get_settings),
    storage: DocumentStorage = Depends(get_storage_service),
) -> DocumentService:
    return DocumentService(storage, settings.max_upload_size_bytes)
