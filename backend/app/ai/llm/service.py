from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

import httpx


class LanguageModelUnavailableError(Exception):
    pass


class LanguageModelResponseError(Exception):
    pass


@dataclass(frozen=True)
class ChatTurn:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class EvidenceSource:
    source_id: str
    document_name: str
    revision_number: str
    page_number: int
    content: str


class LanguageModelService(Protocol):
    def generate(
        self,
        question: str,
        history: Sequence[ChatTurn],
        sources: Sequence[EvidenceSource],
    ) -> str: ...


class OllamaLanguageModelService:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 120,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.client = client

    def generate(
        self,
        question: str,
        history: Sequence[ChatTurn],
        sources: Sequence[EvidenceSource],
    ) -> str:
        from app.ai.llm.prompts import build_chat_messages

        payload = {
            "model": self.model,
            "messages": build_chat_messages(question, history, sources),
            "stream": False,
            "options": {"temperature": 0.1, "num_predict": 512},
        }
        try:
            if self.client is None:
                response = httpx.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=self.timeout_seconds,
                )
            else:
                response = self.client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=self.timeout_seconds,
                )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LanguageModelUnavailableError("llm_request_timed_out") from exc
        except httpx.HTTPStatusError as exc:
            raise LanguageModelUnavailableError("llm_service_rejected_request") from exc
        except httpx.RequestError as exc:
            raise LanguageModelUnavailableError("llm_service_unavailable") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise LanguageModelResponseError("llm_response_invalid_json") from exc

        if not isinstance(data, dict) or not isinstance(data.get("message"), dict):
            raise LanguageModelResponseError("llm_response_missing_content")
        answer = data["message"].get("content")
        if not isinstance(answer, str) or not answer.strip():
            raise LanguageModelResponseError("llm_response_missing_content")
        return answer.strip()
