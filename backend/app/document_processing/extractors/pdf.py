from pathlib import Path

import pymupdf

from app.services.errors import DocumentProcessingError


def extract_pdf_pages(file_path: Path) -> list[tuple[int, str]]:
    try:
        document = pymupdf.open(file_path)
    except (pymupdf.FileDataError, pymupdf.EmptyFileError) as exc:
        raise DocumentProcessingError("invalid_or_corrupted_pdf") from exc

    try:
        if document.is_encrypted:
            raise DocumentProcessingError("password_protected_pdf_not_supported")
        pages = [(page_number, page.get_text("text")) for page_number, page in enumerate(document, start=1)]
    finally:
        document.close()

    if not any(content.strip() for _, content in pages):
        raise DocumentProcessingError("pdf_contains_no_extractable_text")
    return pages
