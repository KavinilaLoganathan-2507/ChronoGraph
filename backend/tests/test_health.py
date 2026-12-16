from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    """Verify GET /api/health returns structured status and honest subsystem states."""
    response = client.get("/api/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ChronoGraph"
    assert payload["auth_mode"] == "local_mvp_no_auth"
    assert "timestamp_utc" in payload
    assert payload["components"]["api"]["status"] == "healthy"
    assert payload["components"]["neo4j"]["status"] in {
        "not_configured",
        "pending_integration",
    }
    assert payload["components"]["llm_provider"]["status"] in {
        "not_configured",
        "pending_integration",
    }


def test_root_endpoint_provides_links() -> None:
    """Verify root endpoint points to /api/health and /api/docs."""
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["health"] == "/api/health"
    assert payload["docs"] == "/api/docs"
