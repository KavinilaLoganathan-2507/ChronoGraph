from pathlib import Path

from fastapi.testclient import TestClient

from app.api.deps import (
    get_graph_repository,
    get_graphrag_engine,
    get_investigation_store,
    get_neo4j_manager,
)
from app.core.config import Settings
from app.main import app
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.services.document_store import DocumentStore
from app.services.investigation_store import InvestigationStore
from app.temporal.reasoning_service import TemporalReasoningService
from tests.test_graphrag_engine import FullInMemoryRepository
from tests.test_phase2_api import StubNeo4jManager


def test_investigation_api_query_list_detail_and_dashboard_count(tmp_path: Path) -> None:
    repo = FullInMemoryRepository()
    reasoning = TemporalReasoningService(repo)  # type: ignore[arg-type]
    doc_store = DocumentStore(tmp_path / "uploads", tmp_path / "processed" / "docs.json")
    inv_store = InvestigationStore(tmp_path / "processed" / "invs.json")
    engine = GraphRAGEngine(
        repository=repo,  # type: ignore[arg-type]
        reasoning_service=reasoning,
        document_store=doc_store,
        investigation_store=inv_store,
        settings=Settings(LLM_API_KEY=""),
    )

    app.dependency_overrides[get_graphrag_engine] = lambda: engine
    app.dependency_overrides[get_investigation_store] = lambda: inv_store
    app.dependency_overrides[get_graph_repository] = lambda: repo
    app.dependency_overrides[get_neo4j_manager] = lambda: StubNeo4jManager()

    try:
        client = TestClient(app)

        query_resp = client.post(
            "/api/investigations/query",
            json={"question": "Compare Employee A's responsibilities in April and June."},
        )
        assert query_resp.status_code == 200
        payload = query_resp.json()
        inv_id = payload["id"]
        assert payload["status"] == "completed"
        assert "Project Lead" in payload["answer"]
        assert len(payload["source_documents"]) >= 2

        list_resp = client.get("/api/investigations")
        assert list_resp.status_code == 200
        assert list_resp.json()["total"] == 1

        detail_resp = client.get(f"/api/investigations/{inv_id}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["id"] == inv_id

        missing_resp = client.get("/api/investigations/inv_nonexistent")
        assert missing_resp.status_code == 404

        # Dashboard stats reflects real saved investigation count
        stats_resp = client.get("/api/dashboard/stats")
        assert stats_resp.status_code == 200
        assert stats_resp.json()["investigations_count"] == 1
    finally:
        app.dependency_overrides.clear()
