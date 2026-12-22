import hashlib
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from app.services.errors import InvalidUploadError, UploadTooLargeError


@dataclass(frozen=True)
class StoredFile:
    relative_path: str
    sha256: str
    original_filename: str


class DocumentStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def store_pdf(
        self,
        source: BinaryIO,
        filename: str | None,
        max_size_bytes: int,
    ) -> StoredFile:
        safe_filename = self._safe_filename(filename)
        if Path(safe_filename).suffix.lower() != ".pdf":
            raise InvalidUploadError("unsupported_file_extension")

        source.seek(0)
        if b"%PDF-" not in source.read(1024):
            raise InvalidUploadError("invalid_pdf_signature")
        source.seek(0)

        relative_path = Path("documents") / f"{uuid.uuid4()}.pdf"
        target = self._resolve(relative_path.as_posix())
        temporary = target.with_suffix(".part")
        target.parent.mkdir(parents=True, exist_ok=True)

        digest = hashlib.sha256()
        size = 0
        try:
            with temporary.open("xb") as destination:
                while chunk := source.read(64 * 1024):
                    size += len(chunk)
                    if size > max_size_bytes:
                        raise UploadTooLargeError("upload_exceeds_size_limit")
                    digest.update(chunk)
                    destination.write(chunk)
            os.replace(temporary, target)
        except UploadTooLargeError:
            temporary.unlink(missing_ok=True)
            raise
        except OSError:
            temporary.unlink(missing_ok=True)
            raise

        return StoredFile(
            relative_path=relative_path.as_posix(),
            sha256=digest.hexdigest(),
            original_filename=safe_filename,
        )

    def path_for(self, relative_path: str) -> Path:
        return self._resolve(relative_path)

    def delete(self, relative_path: str) -> None:
        self._resolve(relative_path).unlink(missing_ok=True)

    @staticmethod
    def _safe_filename(filename: str | None) -> str:
        normalized = (filename or "document.pdf").replace("\\", "/")
        basename = normalized.rsplit("/", maxsplit=1)[-1]
        printable = "".join(character for character in basename if character.isprintable())
        return printable[:255] or "document.pdf"

    def _resolve(self, relative_path: str) -> Path:
        target = (self.root / relative_path).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError("storage_path_outside_root")
        return target
