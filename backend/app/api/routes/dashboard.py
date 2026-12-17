from fastapi import APIRouter, Depends, Query

from app.api.deps import get_graph_repository
from app.graph.connection import (
    Neo4jConnectionError,
    Neo4jConnectionManager,
    get_neo4j_manager,
)
from app.repositories.graph_repository import GraphRepository
from app.schemas.graph import (
    ActivityItem,
    DashboardActivityResponse,
    DashboardStatsResponse,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/stats",
    response_model=DashboardStatsResponse,
    summary="Get real-time graph statistics from Neo4j",
)
async def get_dashboard_stats(
    repository: GraphRepository = Depends(get_graph_repository),
    neo4j_manager: Neo4jConnectionManager = Depends(get_neo4j_manager),
) -> DashboardStatsResponse:
    """Return real Neo4j node/edge counts, or zeros with status when Neo4j is offline."""
    neo4j_status, neo4j_detail = neo4j_manager.check_health()
    if neo4j_status != "healthy":
        return DashboardStatsResponse(
            documents_processed=0,
            entities_extracted=0,
            relationships_created=0,
            events_identified=0,
            investigations_count=0,
            neo4j_status=neo4j_status,
            neo4j_detail=neo4j_detail,
        )

    try:
        stats = repository.get_dashboard_stats()
    except Neo4jConnectionError as exc:
        return DashboardStatsResponse(
            documents_processed=0,
            entities_extracted=0,
            relationships_created=0,
            events_identified=0,
            investigations_count=0,
            neo4j_status="unavailable",
            neo4j_detail=str(exc),
        )

    return DashboardStatsResponse(
        **stats,
        neo4j_status=neo4j_status,
        neo4j_detail=neo4j_detail,
    )


@router.get(
    "/activity",
    response_model=DashboardActivityResponse,
    summary="Get recent graph events from Neo4j",
)
async def get_dashboard_activity(
    limit: int = Query(default=10, ge=1, le=50),
    repository: GraphRepository = Depends(get_graph_repository),
    neo4j_manager: Neo4jConnectionManager = Depends(get_neo4j_manager),
) -> DashboardActivityResponse:
    """Return recent graph events, or an empty feed when Neo4j is not connected."""
    neo4j_status, _ = neo4j_manager.check_health()
    if neo4j_status != "healthy":
        return DashboardActivityResponse(items=[], total=0)

    rows = repository.get_recent_activity(limit=limit)
    items = [ActivityItem(**row) for row in rows]
    return DashboardActivityResponse(items=items, total=len(items))
