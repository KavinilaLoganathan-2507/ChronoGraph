import json
from pathlib import Path
from threading import Lock
from typing import Dict, List, Optional

from app.schemas.investigation import InvestigationRecord, InvestigationSummary


class InvestigationStore:
    """Thread-safe persistent store for GraphRAG investigation queries and results."""

    def __init__(self, index_path: Path) -> None:
        self._index_path = index_path
        self._lock = Lock()
        self._index_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._index_path.exists():
            self._index_path.write_text("{}", encoding="utf-8")

    def _read(self) -> Dict[str, dict]:
        raw = self._index_path.read_text(encoding="utf-8")
        return json.loads(raw) if raw.strip() else {}

    def _write(self, data: Dict[str, dict]) -> None:
        tmp = self._index_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self._index_path)

    def save(self, record: InvestigationRecord) -> InvestigationRecord:
        with self._lock:
            data = self._read()
            data[record.id] = record.model_dump()
            self._write(data)
        return record

    def get(self, investigation_id: str) -> Optional[InvestigationRecord]:
        with self._lock:
            data = self._read()
            raw = data.get(investigation_id)
        return InvestigationRecord.model_validate(raw) if raw else None

    def list_investigations(self) -> List[InvestigationSummary]:
        with self._lock:
            data = self._read()
        records = [InvestigationRecord.model_validate(v) for v in data.values()]
        records.sort(key=lambda r: r.created_at, reverse=True)
        return [
            InvestigationSummary(
                id=r.id,
                question=r.question,
                created_at=r.created_at,
                status=r.status,
                answer_mode=r.answer_mode,
                confidence=r.confidence,
                evidence_count=len(r.evidence),
                source_documents=r.source_documents,
            )
            for r in records
        ]

    def count(self) -> int:
        with self._lock:
            return len(self._read())
