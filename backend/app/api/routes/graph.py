from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_graph_repository
from app.repositories.graph_repository import GraphRepository
from app.schemas.graph import GraphEdge, GraphNode, GraphResponse, NeighborhoodResponse

router = APIRouter(prefix="/graph", tags=["Graph"])


@router.get(
    "",
    response_model=GraphResponse,
    summary="Query temporal subgraph with entity, relationship, date, and source filters",
)
async def get_graph(
    entity_type: Optional[str] = Query(default=None),
    rel_type: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None, description="UTC ISO 8601 start bound"),
    end_date: Optional[str] = Query(default=None, description="UTC ISO 8601 end bound"),
    source_document: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    repository: GraphRepository = Depends(get_graph_repository),
) -> GraphResponse:
    result = repository.get_graph(
        entity_type=entity_type,
        rel_type=rel_type,
        start_date=start_date,
        end_date=end_date,
        source_document=source_document,
        limit=limit,
    )
    nodes = [GraphNode(**node) for node in result["nodes"]]
    edges = [GraphEdge(**edge) for edge in result["edges"]]
    return GraphResponse(
        nodes=nodes,
        edges=edges,
        total_nodes=len(nodes),
        total_edges=len(edges),
    )


@router.get(
    "/neighborhood/{entity_id}",
    response_model=NeighborhoodResponse,
    summary="Retrieve 1-hop temporal neighborhood for an entity",
)
async def get_neighborhood(
    entity_id: str,
    at_time: Optional[str] = Query(
        default=None,
        description="Optional UTC ISO 8601 timestamp to filter edges active at that time",
    ),
    repository: GraphRepository = Depends(get_graph_repository),
) -> NeighborhoodResponse:
    result = repository.get_neighborhood(entity_id=entity_id, at_time=at_time)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")

    return NeighborhoodResponse(
        center_entity_id=entity_id,
        at_time=at_time,
        nodes=[GraphNode(**node) for node in result["nodes"]],
        edges=[GraphEdge(**edge) for edge in result["edges"]],
    )
