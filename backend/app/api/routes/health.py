from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.graph.connection import Neo4jConnectionManager, get_neo4j_manager
from app.schemas.health import ComponentState, ComponentStatus, HealthComponents, HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check ChronoGraph backend health and live Neo4j connectivity",
)
async def health_check(
    settings: Settings = Depends(get_settings),
    neo4j_manager: Neo4jConnectionManager = Depends(get_neo4j_manager),
) -> HealthResponse:
    """Return live backend health, Neo4j connectivity, and LLM readiness."""
    neo4j_state, neo4j_detail = neo4j_manager.check_health()
    neo4j_component_state: ComponentState = (
        neo4j_state  # type: ignore[assignment]
        if neo4j_state in {"healthy", "not_configured", "pending_integration", "unavailable"}
        else "unavailable"
    )

    llm_status = (
        ComponentStatus(
            status="healthy",
            detail=f"Provider '{settings.llm_provider}' ({settings.llm_model}) configured with grounded fallback.",
        )
        if settings.is_llm_configured
        else ComponentStatus(
            status="not_configured",
            detail=f"Provider '{settings.llm_provider}' API key not set; deterministic grounded GraphRAG synthesis active.",
        )
    )

    overall_status: Literal["ok", "degraded"] = (
        "degraded" if neo4j_component_state == "unavailable" else "ok"
    )

    return HealthResponse(
        status=overall_status,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp_utc=datetime.now(timezone.utc),
        components=HealthComponents(
            api=ComponentStatus(status="healthy", detail="FastAPI service is running."),
            neo4j=ComponentStatus(status=neo4j_component_state, detail=neo4j_detail),
            llm_provider=llm_status,
        ),
    )
