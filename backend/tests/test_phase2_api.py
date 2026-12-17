from fastapi.testclient import TestClient

from app.api.deps import get_graph_repository
from app.graph.connection import Neo4jConnectionError, get_neo4j_manager
from app.main import app


class StubNeo4jManager:
    def __init__(self, status: str = "healthy", detail: str = "Connected") -> None:
        self._status = status
        self._detail = detail

    def check_health(self) -> tuple[str, str]:
        return self._status, self._detail


class StubGraphRepository:
    def get_dashboard_stats(self) -> dict:
        return {
            "documents_processed": 4,
            "entities_extracted": 25,
            "relationships_created": 32,
            "events_identified": 8,
            "investigations_count": 0,
        }

    def get_recent_activity(self, limit: int = 10) -> list:
        return [
            {
                "id": "evt_004",
                "kind": "event",
                "title": "Employee A Transferred from Finance to IT",
                "description": "Transfer recorded",
                "event_time": "2026-03-01T09:00:00Z",
                "recorded_at": "2026-08-15T10:00:00Z",
                "source_document": "doc_hr_ledger_2026",
            }
        ][:limit]

    def list_entities(self, **_kwargs) -> dict:
        return {
            "items": [
                {
                    "id": "emp_01",
                    "name": "Employee A (Aarav Mehta)",
                    "normalized_name": "employee a (aarav mehta)",
                    "entity_type": "Employee",
                    "description": "Test employee",
                    "source_document": "doc_hr_ledger_2026",
                    "confidence": 1.0,
                    "validation_status": "verified",
                    "recorded_at": "2026-08-15T10:00:00Z",
                }
            ],
            "total": 1,
        }

    def get_entity_with_history(self, entity_id: str):
        if entity_id != "emp_01":
            return None
        return {
            "entity": self.list_entities()["items"][0],
            "relationships": [
                {
                    "rel_id": "rel_emp01_works_finance_jan",
                    "source_id": "emp_01",
                    "source_name": "Employee A (Aarav Mehta)",
                    "source_type": "Employee",
                    "target_id": "dept_finance",
                    "target_name": "Finance Department",
                    "target_type": "Department",
                    "rel_type": "WORKS_IN",
                    "role": "Financial Analyst",
                    "valid_from": "2026-01-10T00:00:00Z",
                    "valid_to": "2026-03-01T00:00:00Z",
                    "event_time": "2026-01-10T09:00:00Z",
                    "recorded_at": "2026-08-15T10:00:00Z",
                    "source_document": "doc_hr_ledger_2026",
                    "evidence_passage": "Finance onboarding",
                    "confidence": 0.99,
                }
            ],
        }

    def get_relationships_at_time(self, entity_id: str, _at_time: str):
        return self.get_entity_with_history(entity_id)["relationships"]

    def get_graph(self, entity_type=None, **_kwargs) -> dict:
        if entity_type == "InvalidType":
            raise ValueError("Unsupported entity_type 'InvalidType'")
        return {
            "nodes": [
                {
                    "id": "emp_01",
                    "name": "Employee A (Aarav Mehta)",
                    "entity_type": "Employee",
                    "description": "",
                    "source_document": "doc_hr_ledger_2026",
                    "confidence": 1.0,
                    "validation_status": "verified",
                }
            ],
            "edges": [],
        }

    def get_neighborhood(self, entity_id: str, at_time=None):
        if entity_id != "emp_01":
            return None
        return {"nodes": self.get_graph()["nodes"], "edges": []}

    def get_timeline(self, **_kwargs):
        return [
            {
                "id": "evt_001",
                "title": "Employee A Onboarded",
                "event_type": "onboarding",
                "description": "Onboarded to Finance",
                "event_time": "2026-01-10T09:00:00Z",
                "recorded_at": "2026-08-15T10:00:00Z",
                "source_document": "doc_hr_ledger_2026",
                "evidence_passage": "Onboarded",
                "confidence": 0.99,
                "participant_ids": ["emp_01"],
                "participant_names": ["Employee A (Aarav Mehta)"],
                "location_or_target": "Finance Department",
            }
        ]


def test_dashboard_and_graph_endpoints_with_stub_neo4j() -> None:
    app.dependency_overrides[get_neo4j_manager] = lambda: StubNeo4jManager()
    app.dependency_overrides[get_graph_repository] = lambda: StubGraphRepository()
    try:
        client = TestClient(app)

        stats = client.get("/api/dashboard/stats")
        assert stats.status_code == 200
        assert stats.json()["entities_extracted"] == 25

        activity = client.get("/api/dashboard/activity")
        assert activity.status_code == 200
        assert activity.json()["total"] == 1

        entities = client.get("/api/entities")
        assert entities.status_code == 200
        assert entities.json()["items"][0]["id"] == "emp_01"

        detail = client.get("/api/entities/emp_01?at_time=2026-02-15T00:00:00Z")
        assert detail.status_code == 200
        assert len(detail.json()["relationships"]) == 1

        missing = client.get("/api/entities/nonexistent")
        assert missing.status_code == 404

        graph = client.get("/api/graph")
        assert graph.status_code == 200
        assert graph.json()["total_nodes"] == 1

        bad_graph = client.get("/api/graph?entity_type=InvalidType")
        assert bad_graph.status_code == 400

        timeline = client.get("/api/timeline/entity/emp_01")
        assert timeline.status_code == 200
        assert timeline.json()["events"][0]["id"] == "evt_001"
    finally:
        app.dependency_overrides.clear()


def test_graph_endpoint_returns_503_when_neo4j_unavailable() -> None:
    class DownRepo(StubGraphRepository):
        def get_graph(self, **_kwargs):
            raise Neo4jConnectionError("Neo4j unreachable")

    app.dependency_overrides[get_graph_repository] = lambda: DownRepo()
    try:
        client = TestClient(app)
        resp = client.get("/api/graph")
        assert resp.status_code == 503
        assert resp.json()["error"] == "neo4j_unavailable"
    finally:
        app.dependency_overrides.clear()
