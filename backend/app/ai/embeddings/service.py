import math
from pathlib import Path
from threading import Lock
from typing import Any, Protocol, Sequence


class EmbeddingModelUnavailableError(Exception):
    pass


class EmbeddingGenerationError(Exception):
    pass


class EmbeddingService(Protocol):
    def embed_passages(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class SentenceTransformerModel(Protocol):
    def encode(
        self,
        sentences: list[str],
        *,
        batch_size: int,
        convert_to_numpy: bool,
        normalize_embeddings: bool,
        show_progress_bar: bool,
    ) -> Any: ...


class SentenceTransformerEmbeddingService:
    def __init__(
        self,
        model_path: Path,
        model: SentenceTransformerModel | None = None,
    ) -> None:
        self.model_path = model_path
        self._model = model
        self._model_lock = Lock()

    def embed_passages(self, texts: Sequence[str]) -> list[list[float]]:
        return self._encode([f"passage: {text.strip()}" for text in texts])

    def embed_query(self, text: str) -> list[float]:
        if not text.strip():
            raise EmbeddingGenerationError("query_must_not_be_empty")
        return self._encode([f"query: {text.strip()}"])[0]

    def _encode(self, inputs: list[str]) -> list[list[float]]:
        if not inputs:
            return []
        if any(not item.split(": ", maxsplit=1)[-1].strip() for item in inputs):
            raise EmbeddingGenerationError("embedding_input_must_not_be_empty")

        model = self._get_model()
        try:
            encoded = model.encode(
                inputs,
                batch_size=32,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            raise EmbeddingGenerationError("embedding_generation_failed") from exc

        values = encoded.tolist() if hasattr(encoded, "tolist") else encoded
        if len(values) != len(inputs):
            raise EmbeddingGenerationError("embedding_count_mismatch")

        vectors: list[list[float]] = []
        for value in values:
            vector = [float(component) for component in value]
            if len(vector) != 384:
                raise EmbeddingGenerationError("embedding_dimension_mismatch")
            if not all(math.isfinite(component) for component in vector):
                raise EmbeddingGenerationError("embedding_contains_non_finite_values")
            vectors.append(vector)
        return vectors

    def _get_model(self) -> SentenceTransformerModel:
        if self._model is not None:
            return self._model
        if not self.model_path.is_dir():
            raise EmbeddingModelUnavailableError("embedding_model_not_found")

        with self._model_lock:
            if self._model is None:
                try:
                    from sentence_transformers import SentenceTransformer

                    self._model = SentenceTransformer(
                        str(self.model_path),
                        local_files_only=True,
                    )
                except (ImportError, OSError, RuntimeError, ValueError) as exc:
                    raise EmbeddingModelUnavailableError(
                        "embedding_model_load_failed"
                    ) from exc
        return self._model
