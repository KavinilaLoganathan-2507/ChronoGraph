from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_graph_repository
from app.repositories.graph_repository import GraphRepository
from app.schemas.graph import TimelineEvent, TimelineResponse

router = APIRouter(prefix="/timeline", tags=["Timeline"])


@router.get(
    "",
    response_model=TimelineResponse,
    summary="Retrieve chronological events ordered by UTC event_time",
)
async def get_timeline(
    entity_id: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    repository: GraphRepository = Depends(get_graph_repository),
) -> TimelineResponse:
    rows = repository.get_timeline(
        entity_id=entity_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    events = [TimelineEvent(**row) for row in rows]
    return TimelineResponse(events=events, total=len(events))


@router.get(
    "/entity/{entity_id}",
    response_model=TimelineResponse,
    summary="Retrieve chronological events for a specific entity",
)
async def get_entity_timeline(
    entity_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    repository: GraphRepository = Depends(get_graph_repository),
) -> TimelineResponse:
    rows = repository.get_timeline(
        entity_id=entity_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    events = [TimelineEvent(**row) for row in rows]
    return TimelineResponse(events=events, total=len(events))
