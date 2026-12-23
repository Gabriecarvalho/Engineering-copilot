from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.dependencies import get_embedding_service, get_storage_service
from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db, get_session_factory
from app.main import app
from app.models import Document, DocumentPage, DocumentRevision, Project
from app.services.storage import DocumentStorage


class DeterministicEmbeddingService:
    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [self._vector() for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector()

    @staticmethod
    def _vector() -> list[float]:
        return [1.0] + [0.0] * 383


@pytest.fixture
def api_client(tmp_path: Path) -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        with test_session_factory() as session:
            yield session

    storage_path = tmp_path / "storage"
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: test_session_factory
    app.dependency_overrides[get_storage_service] = lambda: DocumentStorage(storage_path)
    app.dependency_overrides[get_embedding_service] = lambda: DeterministicEmbeddingService()
    app.dependency_overrides[get_settings] = lambda: Settings(
        storage_path=storage_path,
        max_upload_size_mb=1,
        embedding_model_path=tmp_path / "missing-model",
    )

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()
