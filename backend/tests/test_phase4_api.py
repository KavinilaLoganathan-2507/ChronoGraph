from fastapi.testclient import TestClient

from app.api.deps import get_temporal_reasoning_service
from app.main import app
from app.temporal.reasoning_service import TemporalReasoningService
from tests.test_temporal_reasoning import InMemoryDatasetRepository


def test_temporal_api_endpoints_end_to_end() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]
    app.dependency_overrides[get_temporal_reasoning_service] = lambda: service

    try:
        client = TestClient(app)

        # 1. State at Feb 15
        state_resp = client.get("/api/temporal/entity/emp_01/state?at_time=2026-02-15")
        assert state_resp.status_code == 200
        assert state_resp.json()["departments"] == ["Finance Department (Financial Analyst)"]

        # 2. Compare April vs June
        cmp_resp = client.get(
            "/api/temporal/entity/emp_01/compare?time_a=2026-04-15&time_b=2026-06-15"
        )
        assert cmp_resp.status_code == 200
        cmp_payload = cmp_resp.json()
        assert cmp_payload["has_supported_changes"] is True
        assert "Project Lead" in cmp_payload["summary"]

        # 3. Full history analysis
        hist_resp = client.get("/api/temporal/entity/emp_01/history")
        assert hist_resp.status_code == 200
        assert len(hist_resp.json()["detected_transitions"]) >= 2

        # 4. Project Alpha membership in April
        proj_resp = client.get("/api/temporal/project/proj_alpha/membership?at_time=2026-04-15")
        assert proj_resp.status_code == 200
        assert len(proj_resp.json()["memberships"]) == 4

        # 5. Recorded-at query
        rec_resp = client.get(
            "/api/temporal/entity/emp_01/recorded?recorded_start=2026-08-01&recorded_end=2026-08-31"
        )
        assert rec_resp.status_code == 200
        assert len(rec_resp.json()["facts"]) >= 5

        # 6. Unknown entity -> 404
        missing_resp = client.get("/api/temporal/entity/emp_999/state?at_time=2026-04-15")
        assert missing_resp.status_code == 404

        # 7. Invalid timestamp -> 400
        bad_date_resp = client.get("/api/temporal/entity/emp_01/state?at_time=not-a-date")
        assert bad_date_resp.status_code == 400
    finally:
        app.dependency_overrides.clear()
