import pytest

from app.core.config import get_settings
from app.graph.connection import Neo4jConnectionManager
from app.repositories.graph_repository import GraphRepository
from app.services.seed_service import seed_synthetic_dataset


@pytest.mark.integration
def test_live_neo4j_seed_and_temporal_queries() -> None:
    """Verify live Neo4j connectivity, schema creation, seeding, and historical queries.

    Skips cleanly if Neo4j is not configured or reachable in the current environment.
    """
    settings = get_settings()
    manager = Neo4jConnectionManager(settings)
    status, detail = manager.check_health()
    if status != "healthy":
        pytest.skip(f"Live Neo4j unavailable ({status}): {detail}")

    try:
        repo = GraphRepository(manager)
        counts = seed_synthetic_dataset(repo, reset_synthetic=True)
        assert counts["entities"] >= 20

        # Point-in-time check: Feb 2026 -> Employee A works in Finance
        feb_rels = repo.get_relationships_at_time("emp_01", "2026-02-15T00:00:00Z")
        assert any(
            r["rel_type"] == "WORKS_IN" and r["target_id"] == "dept_finance"
            for r in feb_rels
        )
        assert not any(
            r["rel_type"] == "WORKS_IN" and r["target_id"] == "dept_it"
            for r in feb_rels
        )

        # Point-in-time check: Apr 2026 -> Employee A works in IT & Contributor on Project Alpha
        apr_rels = repo.get_relationships_at_time("emp_01", "2026-04-15T00:00:00Z")
        assert any(
            r["rel_type"] == "WORKS_IN" and r["target_id"] == "dept_it"
            for r in apr_rels
        )
        assert any(
            r["rel_type"] == "ASSIGNED_TO"
            and r["target_id"] == "proj_alpha"
            and r["role"] == "Contributor"
            for r in apr_rels
        )

        # Point-in-time check: Jun 2026 -> Employee A manages Project Alpha
        jun_rels = repo.get_relationships_at_time("emp_01", "2026-06-15T00:00:00Z")
        assert any(
            r["rel_type"] == "MANAGES"
            and r["target_id"] == "proj_alpha"
            and r["role"] == "Project Lead"
            for r in jun_rels
        )

        # Historical preservation: both Finance and IT WORKS_IN edges coexist in full history
        full_history = repo.get_entity_with_history("emp_01")
        assert full_history is not None
        works_in_edges = [
            r for r in full_history["relationships"] if r["rel_type"] == "WORKS_IN"
        ]
        assert len(works_in_edges) == 2

        # Timeline ordering between March and June 2026
        events = repo.get_timeline(
            start_date="2026-03-01T00:00:00Z",
            end_date="2026-06-30T23:59:59Z",
        )
        assert [e["id"] for e in events] == ["evt_004", "evt_005", "evt_006", "evt_007"]
    finally:
        manager.close()
