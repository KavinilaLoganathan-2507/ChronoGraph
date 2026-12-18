import hashlib
import json
import re
import shutil
from pathlib import Path
from threading import Lock
from typing import Dict, List, Optional, Tuple

from app.schemas.document import DocumentRecord, DocumentSummary
from app.temporal.clock import utc_now_iso

ALLOWED_EXTENSIONS = {"pdf", "csv", "json", "txt"}
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class DocumentValidationError(ValueError):
    """Raised when an uploaded file fails format or size validation."""


class DocumentStore:
    """Thread-safe local file and metadata store for uploaded enterprise documents."""

    def __init__(self, uploads_dir: Path, index_path: Path) -> None:
        self._uploads_dir = uploads_dir
        self._index_path = index_path
        self._lock = Lock()
        self._uploads_dir.mkdir(parents=True, exist_ok=True)
        self._index_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._index_path.exists():
            self._index_path.write_text("{}", encoding="utf-8")

    def _read_index(self) -> Dict[str, dict]:
        raw = self._index_path.read_text(encoding="utf-8")
        if not raw.strip():
            return {}
        return json.loads(raw)

    def _write_index(self, data: Dict[str, dict]) -> None:
        tmp_path = self._index_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp_path.replace(self._index_path)

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        base = Path(filename or "uploaded_file.txt").name
        cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
        return cleaned or "document.txt"

    @staticmethod
    def validate_upload(
        filename: str,
        content: bytes,
        max_size_mb: int,
    ) -> Tuple[str, str]:
        """Validate extension, non-empty payload, and max upload size."""
        if not filename:
            raise DocumentValidationError("Uploaded file must include a filename.")

        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in ALLOWED_EXTENSIONS:
            raise DocumentValidationError(
                f"Unsupported file type '.{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}"
            )

        if not content or len(content) == 0:
            raise DocumentValidationError("Uploaded file is empty.")

        max_bytes = max_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise DocumentValidationError(
                f"File size ({len(content)} bytes) exceeds limit of {max_size_mb} MB."
            )

        return DocumentStore.sanitize_filename(filename), ext

    def save_upload(
        self,
        filename: str,
        content: bytes,
        max_size_mb: int = 25,
        source_system: str = "manual_upload",
    ) -> DocumentRecord:
        """Persist uploaded bytes privately and create metadata record."""
        safe_name, ext = self.validate_upload(filename, content, max_size_mb)
        sha256 = hashlib.sha256(content).hexdigest()
        doc_id = f"doc_{sha256[:12]}"

        with self._lock:
            index = self._read_index()
            doc_dir = self._uploads_dir / doc_id
            doc_dir.mkdir(parents=True, exist_ok=True)
            file_path = doc_dir / safe_name
            file_path.write_bytes(content)

            record = DocumentRecord(
                id=doc_id,
                filename=safe_name,
                doc_type=ext,
                size_bytes=len(content),
                sha256=sha256,
                source_system=source_system,
                status="uploaded",
                uploaded_at=utc_now_iso(),
                processing_logs=[f"Uploaded {safe_name} ({len(content)} bytes, sha256={sha256[:12]})."],
            )
            index[doc_id] = record.model_dump()
            self._write_index(index)
            return record

    def get_file_path(self, doc_id: str) -> Optional[Path]:
        record = self.get_document(doc_id)
        if not record:
            return None
        path = self._uploads_dir / doc_id / record.filename
        return path if path.exists() else None

    def list_documents(self) -> List[DocumentSummary]:
        with self._lock:
            index = self._read_index()
        records = [DocumentRecord.model_validate(v) for v in index.values()]
        records.sort(key=lambda r: r.uploaded_at, reverse=True)
        return [
            DocumentSummary(
                id=r.id,
                filename=r.filename,
                doc_type=r.doc_type,
                size_bytes=r.size_bytes,
                sha256=r.sha256,
                source_system=r.source_system,
                status=r.status,
                uploaded_at=r.uploaded_at,
                processed_at=r.processed_at,
                chunk_count=r.chunk_count,
                entity_count=r.entity_count,
                relationship_count=r.relationship_count,
                event_count=r.event_count,
                graph_persisted=r.graph_persisted,
                error_message=r.error_message,
            )
            for r in records
        ]

    def get_document(self, doc_id: str) -> Optional[DocumentRecord]:
        with self._lock:
            index = self._read_index()
            raw = index.get(doc_id)
        return DocumentRecord.model_validate(raw) if raw else None

    def update_document(self, record: DocumentRecord) -> DocumentRecord:
        with self._lock:
            index = self._read_index()
            index[record.id] = record.model_dump()
            self._write_index(index)
        return record

    def delete_document(self, doc_id: str) -> bool:
        with self._lock:
            index = self._read_index()
            if doc_id not in index:
                return False
            del index[doc_id]
            self._write_index(index)

        doc_dir = self._uploads_dir / doc_id
        if doc_dir.exists():
            shutil.rmtree(doc_dir, ignore_errors=True)
        return True
