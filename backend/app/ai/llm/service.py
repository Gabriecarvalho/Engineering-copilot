from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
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


class RevisionChangeType(StrEnum):
    ADDED = "ADDED"
    REMOVED = "REMOVED"
    MODIFIED = "MODIFIED"


class RevisionChangeCategory(StrEnum):
    REQUIREMENT = "REQUIREMENT"
    SPECIFICATION = "SPECIFICATION"
    NUMERIC_VALUE = "NUMERIC_VALUE"
    DEADLINE = "DEADLINE"
    RESPONSIBILITY = "RESPONSIBILITY"
    OTHER = "OTHER"


@dataclass(frozen=True)
class RevisionChangeEvidence:
    change_id: str
    change_type: RevisionChangeType
    old_text: str
    new_text: str
    old_pages: tuple[int, ...]
    new_pages: tuple[int, ...]


@dataclass(frozen=True)
class RevisionChangeAnalysis:
    change_id: str
    category: RevisionChangeCategory
    summary: str


@dataclass(frozen=True)
class RevisionAnalysis:
    summary: str
    changes: tuple[RevisionChangeAnalysis, ...]


class LanguageModelService(Protocol):
    def generate(
        self,
        question: str,
        history: Sequence[ChatTurn],
        sources: Sequence[EvidenceSource],
    ) -> str: ...

    def analyze_revision_changes(
        self, changes: Sequence[RevisionChangeEvidence]
    ) -> RevisionAnalysis: ...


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

        return self._chat(
            build_chat_messages(question, history, sources),
            temperature=0.1,
            num_predict=512,
        )

    def analyze_revision_changes(
        self, changes: Sequence[RevisionChangeEvidence]
    ) -> RevisionAnalysis:
        from app.ai.llm.prompts import build_revision_analysis_messages

        response_text = self._chat(
            build_revision_analysis_messages(changes),
            temperature=0,
            num_predict=2048,
            json_format=True,
        )
        return self._parse_revision_analysis(response_text, changes)

    def _chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float,
        num_predict: int,
        json_format: bool = False,
    ) -> str:
        payload: dict[str, object] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": num_predict},
        }
        if json_format:
            payload["format"] = "json"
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

    @staticmethod
    def _parse_revision_analysis(
        response_text: str,
        expected_changes: Sequence[RevisionChangeEvidence],
    ) -> RevisionAnalysis:
        import json

        try:
            data = json.loads(response_text)
            summary = data["summary"]
            analyses = data["changes"]
            if not isinstance(summary, str) or not summary.strip():
                raise ValueError("summary must be non-empty text")
            if not isinstance(analyses, list):
                raise ValueError("changes must be a list")
            parsed = tuple(
                RevisionChangeAnalysis(
                    change_id=item["change_id"],
                    category=RevisionChangeCategory(item["category"]),
                    summary=item["summary"].strip(),
                )
                for item in analyses
                if isinstance(item, dict)
                and isinstance(item.get("change_id"), str)
                and isinstance(item.get("summary"), str)
            )
            expected_ids = {change.change_id for change in expected_changes}
            actual_ids = [analysis.change_id for analysis in parsed]
            if (
                len(parsed) != len(analyses)
                or set(actual_ids) != expected_ids
                or len(actual_ids) != len(set(actual_ids))
                or any(not analysis.summary for analysis in parsed)
            ):
                raise ValueError("change IDs or summaries are invalid")
            return RevisionAnalysis(summary.strip(), parsed)
        except (KeyError, TypeError, ValueError) as exc:
            raise LanguageModelResponseError(
                "llm_revision_analysis_invalid"
            ) from exc
