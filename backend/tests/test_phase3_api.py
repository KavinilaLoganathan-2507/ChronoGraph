from pathlib import Path
from typing import Any, Dict, List

from fastapi.testclient import TestClient

from app.api.deps import get_document_store, get_graph_repository
from app.graph.connection import Neo4jConnectionError
from app.main import app
from app.services.document_store import DocumentStore


class SpyGraphRepository:
    def __init__(self, fail_on_write: bool = False) -> None:
        self.fail_on_write = fail_on_write
        self.documents: List[Dict[str, Any]] = []
        self.entities: List[Dict[str, Any]] = []
        self.relationships: List[Dict[str, Any]] = []
        self.events: List[Dict[str, Any]] = []

    def list_entities(self, **_kwargs) -> dict:
        return {"items": [], "total": 0}

    def ensure_schema(self) -> None:
        if self.fail_on_write:
            raise Neo4jConnectionError("Neo4j offline during test")

    def upsert_document(self, doc: Dict[str, Any]) -> None:
        self.documents.append(doc)

    def upsert_entity(self, entity: Dict[str, Any]) -> None:
        self.entities.append(entity)

    def close_superseded_relationships(self, **_kwargs) -> None:
        pass

    def create_temporal_relationship(self, rel: Dict[str, Any]) -> None:
        self.relationships.append(rel)

    def upsert_event(self, event: Dict[str, Any]) -> None:
        self.events.append(event)


def test_document_upload_process_list_and_delete(tmp_path: Path) -> None:
    store = DocumentStore(
        uploads_dir=tmp_path / "uploads",
        index_path=tmp_path / "processed" / "index.json",
    )
    spy_repo = SpyGraphRepository()

    app.dependency_overrides[get_document_store] = lambda: store
    app.dependency_overrides[get_graph_repository] = lambda: spy_repo

    try:
        client = TestClient(app)

        # 1. Reject unsupported file extension
        bad_upload = client.post(
            "/api/documents/upload",
            files={"file": ("malware.exe", b"binary", "application/octet-stream")},
        )
        assert bad_upload.status_code == 400

        # 2. Reject empty file
        empty_upload = client.post(
            "/api/documents/upload",
            files={"file": ("empty.txt", b"", "text/plain")},
        )
        assert empty_upload.status_code == 400

        # 3. Upload valid CSV
        csv_bytes = (
            b"employee,department,rel_type,valid_from,role\n"
            b"Employee A,Finance Department,WORKS_IN,2026-01-10,Financial Analyst\n"
            b"Employee A,IT Department,WORKS_IN,2026-03-01,Systems Specialist\n"
        )
        upload_resp = client.post(
            "/api/documents/upload",
            files={"file": ("transfers.csv", csv_bytes, "text/csv")},
            data={"source_system": "HRIS_TEST"},
        )
        assert upload_resp.status_code == 201
        doc_id = upload_resp.json()["document"]["id"]
        assert upload_resp.json()["document"]["status"] == "uploaded"

        # 4. List documents
        list_resp = client.get("/api/documents")
        assert list_resp.status_code == 200
        assert list_resp.json()["total"] == 1

        # 5. Process document into spy Neo4j repository
        proc_resp = client.post(f"/api/documents/{doc_id}/process")
        assert proc_resp.status_code == 200
        processed = proc_resp.json()["document"]
        assert processed["status"] == "completed"
        assert processed["graph_persisted"] is True
        assert processed["entity_count"] == 3
        assert processed["relationship_count"] == 2
        assert len(spy_repo.relationships) == 2

        # 6. Fetch detail
        detail_resp = client.get(f"/api/documents/{doc_id}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["extractor_mode"] == "deterministic"

        # 7. Delete document
        del_resp = client.delete(f"/api/documents/{doc_id}")
        assert del_resp.status_code == 200
        assert client.get(f"/api/documents/{doc_id}").status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_process_document_records_failure_when_neo4j_down(tmp_path: Path) -> None:
    store = DocumentStore(
        uploads_dir=tmp_path / "uploads",
        index_path=tmp_path / "processed" / "index.json",
    )
    failing_repo = SpyGraphRepository(fail_on_write=True)

    app.dependency_overrides[get_document_store] = lambda: store
    app.dependency_overrides[get_graph_repository] = lambda: failing_repo

    try:
        client = TestClient(app)
        upload_resp = client.post(
            "/api/documents/upload",
            files={"file": ("note.txt", b"In March 2026, Employee A transferred to IT Department.", "text/plain")},
        )
        doc_id = upload_resp.json()["document"]["id"]

        proc_resp = client.post(f"/api/documents/{doc_id}/process")
        assert proc_resp.status_code == 200
        doc = proc_resp.json()["document"]
        assert doc["status"] == "failed"
        assert doc["graph_persisted"] is False
        assert "Neo4j offline" in doc["error_message"]
        # Extraction diagnostics are still preserved on failure
        assert doc["entity_count"] == 2
    finally:
        app.dependency_overrides.clear()
