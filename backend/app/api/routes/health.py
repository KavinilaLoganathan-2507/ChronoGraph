from datetime import datetime, timezone
from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.health import ComponentStatus, HealthComponents, HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check ChronoGraph backend health and subsystem configuration",
)
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return live backend health and honest subsystem readiness."""
    neo4j_status = (
        ComponentStatus(
            status="pending_integration",
            detail="Neo4j credentials configured; graph driver integration starts in Phase 2.",
        )
        if settings.is_neo4j_configured
        else ComponentStatus(
            status="not_configured",
            detail="Neo4j connection not configured yet (Phase 2 pending).",
        )
    )

    llm_status = (
        ComponentStatus(
            status="pending_integration",
            detail=f"Provider '{settings.llm_provider}' configured ({settings.llm_model}); LLM pipeline starts in Phase 5.",
        )
        if settings.is_llm_configured
        else ComponentStatus(
            status="not_configured",
            detail=f"Provider '{settings.llm_provider}' API key not set (Phase 5 pending).",
        )
    )

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp_utc=datetime.now(timezone.utc),
        components=HealthComponents(
            api=ComponentStatus(status="healthy", detail="FastAPI service is running."),
            neo4j=neo4j_status,
            llm_provider=llm_status,
        ),
    )
