from functools import lru_cache
from pathlib import Path

from fastapi import Depends

from app.ai.embeddings.service import EmbeddingService, SentenceTransformerEmbeddingService
from app.ai.llm.service import LanguageModelService, OllamaLanguageModelService
from app.core.config import Settings, get_settings
from app.repositories.vector_search import VectorSearchRepository
from app.services.documents import DocumentService
from app.services.projects import ProjectService
from app.services.storage import DocumentStorage
from app.services.vector_search import SemanticSearchService
from app.services.rag_chat import RAGChatService
from app.services.revision_comparison import RevisionComparisonService


def get_project_service() -> ProjectService:
    return ProjectService()


def get_storage_service(settings: Settings = Depends(get_settings)) -> DocumentStorage:
    return DocumentStorage(settings.storage_path)


def get_document_service(
    settings: Settings = Depends(get_settings),
    storage: DocumentStorage = Depends(get_storage_service),
) -> DocumentService:
    return DocumentService(storage, settings.max_upload_size_bytes)


@lru_cache(maxsize=4)
def _embedding_service_for_path(model_path: str) -> SentenceTransformerEmbeddingService:
    return SentenceTransformerEmbeddingService(Path(model_path))


def get_embedding_service(
    settings: Settings = Depends(get_settings),
) -> EmbeddingService:
    return _embedding_service_for_path(str(settings.embedding_model_path))


def get_search_service(
    embeddings: EmbeddingService = Depends(get_embedding_service),
) -> SemanticSearchService:
    return SemanticSearchService(embeddings, VectorSearchRepository())


def get_language_model_service(
    settings: Settings = Depends(get_settings),
) -> LanguageModelService:
    return OllamaLanguageModelService(
        settings.ollama_base_url,
        settings.ollama_model,
        settings.ollama_timeout_seconds,
    )


def get_rag_chat_service(
    search: SemanticSearchService = Depends(get_search_service),
    language_model: LanguageModelService = Depends(get_language_model_service),
) -> RAGChatService:
    return RAGChatService(search, language_model)


def get_revision_comparison_service(
    language_model: LanguageModelService = Depends(get_language_model_service),
) -> RevisionComparisonService:
    return RevisionComparisonService(language_model)
