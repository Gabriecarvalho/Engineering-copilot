from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_number: int
    content: str
    char_start: int
    char_end: int


def chunk_pages(
    pages: Iterable[tuple[int, str]],
    max_chars: int = 1200,
    overlap_chars: int = 150,
) -> list[TextChunk]:
    if max_chars <= 0 or overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("chunk_overlap_must_be_nonnegative_and_smaller_than_chunk_size")

    chunks: list[TextChunk] = []
    for page_number, text in pages:
        start = 0
        while start < len(text):
            end = min(start + max_chars, len(text))
            if end < len(text):
                boundary = max(
                    text.rfind(" ", start + max_chars // 2, end),
                    text.rfind("\n", start + max_chars // 2, end),
                )
                if boundary > start:
                    end = boundary

            content = text[start:end].strip()
            if content:
                chunks.append(
                    TextChunk(
                        chunk_index=len(chunks),
                        page_number=page_number,
                        content=content,
                        char_start=start,
                        char_end=end,
                    )
                )

            if end == len(text):
                break
            start = max(start + 1, end - overlap_chars)
    return chunks
