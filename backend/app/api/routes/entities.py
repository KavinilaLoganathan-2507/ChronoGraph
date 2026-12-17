from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_graph_repository
from app.repositories.graph_repository import GraphRepository
from app.schemas.graph import (
    EntityDetailResponse,
    EntityListResponse,
    EntityNode,
    TemporalRelationship,
)

router = APIRouter(prefix="/entities", tags=["Entities"])


@router.get(
    "",
    response_model=EntityListResponse,
    summary="List entities from the Neo4j Temporal Knowledge Graph",
)
async def list_entities(
    entity_type: Optional[str] = Query(default=None, description="Filter by entity label"),
    search: Optional[str] = Query(default=None, description="Case-insensitive name/description search"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    repository: GraphRepository = Depends(get_graph_repository),
) -> EntityListResponse:
    result = repository.list_entities(
        entity_type=entity_type,
        search=search,
        limit=limit,
        offset=offset,
    )
    items = [EntityNode(**item) for item in result["items"]]
    return EntityListResponse(
        items=items,
        total=result["total"],
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{entity_id}",
    response_model=EntityDetailResponse,
    summary="Get entity details and full historical relationship timeline",
)
async def get_entity(
    entity_id: str,
    at_time: Optional[str] = Query(
        default=None,
        description="Optional UTC ISO 8601 timestamp to reconstruct state at a point in time",
    ),
    repository: GraphRepository = Depends(get_graph_repository),
) -> EntityDetailResponse:
    detail = repository.get_entity_with_history(entity_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")

    relationships_raw = (
        repository.get_relationships_at_time(entity_id, at_time)
        if at_time
        else detail["relationships"]
    )

    return EntityDetailResponse(
        entity=EntityNode(**detail["entity"]),
        relationships=[TemporalRelationship(**rel) for rel in relationships_raw],
    )
