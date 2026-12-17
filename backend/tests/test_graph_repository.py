from typing import Any, Dict, List, Optional, Tuple

from app.repositories.graph_repository import GraphRepository
from app.services.seed_service import seed_synthetic_dataset


class FakeNeo4jManager:
    """In-memory spy manager recording parameterized Cypher writes and reads."""

    def __init__(self) -> None:
        self.writes: List[Tuple[str, Dict[str, Any]]] = []
        self.reads: List[Tuple[str, Dict[str, Any]]] = []
        self.schema_called = False
        self.read_responses: List[List[Dict[str, Any]]] = []

    def ensure_schema(self) -> None:
        self.schema_called = True

    def execute_write(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        self.writes.append((query, parameters or {}))
        return []

    def execute_read(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        self.reads.append((query, parameters or {}))
        if self.read_responses:
            return self.read_responses.pop(0)
        return []


def test_seed_synthetic_dataset_uses_parameterized_queries() -> None:
    fake_manager = FakeNeo4jManager()
    repo = GraphRepository(fake_manager)  # type: ignore[arg-type]

    counts = seed_synthetic_dataset(repo, reset_synthetic=True)
    assert fake_manager.schema_called is True
    assert counts["documents"] >= 4
    assert counts["entities"] >= 20
    assert counts["relationships"] >= 25
    assert counts["events"] >= 8

    # Ensure clear_synthetic_data ran before seeding and all queries used parameters
    assert "n.is_synthetic = true DETACH DELETE n" in fake_manager.writes[0][0]
    for query, params in fake_manager.writes[1:]:
        assert "$" in query
        assert isinstance(params, dict)


def test_get_relationships_at_time_passes_utc_parameter() -> None:
    fake_manager = FakeNeo4jManager()
    fake_manager.read_responses.append(
        [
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
        ]
    )
    repo = GraphRepository(fake_manager)  # type: ignore[arg-type]

    results = repo.get_relationships_at_time("emp_01", "2026-02-15")
    assert len(results) == 1
    assert results[0]["target_id"] == "dept_finance"
    assert fake_manager.reads[0][1]["at_time"] == "2026-02-15T00:00:00Z"
    assert "r.valid_from <= datetime($at_time)" in fake_manager.reads[0][0]
