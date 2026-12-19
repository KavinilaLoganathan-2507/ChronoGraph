from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_temporal_reasoning_service
from app.schemas.temporal import (
    EntityHistoryAnalysisResponse,
    EntityStateSnapshot,
    PeriodComparisonResponse,
    ProjectRosterResponse,
    RecordedFactsResponse,
)
from app.temporal.reasoning_service import TemporalReasoningService

router = APIRouter(prefix="/temporal", tags=["Temporal Reasoning"])


@router.get(
    "/entity/{entity_id}/state",
    response_model=EntityStateSnapshot,
    summary="Reconstruct an entity's active state at a specific UTC timestamp",
)
async def get_entity_state_at_time(
    entity_id: str,
    at_time: str = Query(..., description="UTC ISO 8601 date or datetime"),
    service: TemporalReasoningService = Depends(get_temporal_reasoning_service),
) -> EntityStateSnapshot:
    snapshot = service.get_state_at_time(entity_id=entity_id, at_time=at_time)
    if snapshot is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")
    return snapshot


@router.get(
    "/entity/{entity_id}/compare",
    response_model=PeriodComparisonResponse,
    summary="Compare an entity's roles, department, and project responsibilities between two UTC timestamps",
)
async def compare_entity_periods(
    entity_id: str,
    time_a: str = Query(..., description="Baseline UTC ISO 8601 date or datetime"),
    time_b: str = Query(..., description="Comparison UTC ISO 8601 date or datetime"),
    service: TemporalReasoningService = Depends(get_temporal_reasoning_service),
) -> PeriodComparisonResponse:
    comparison = service.compare_periods(
        entity_id=entity_id, time_a=time_a, time_b=time_b
    )
    if comparison is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")
    return comparison


@router.get(
    "/entity/{entity_id}/history",
    response_model=EntityHistoryAnalysisResponse,
    summary="Analyze an entity's full department, project, role-change, and event history",
)
async def analyze_entity_history(
    entity_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    service: TemporalReasoningService = Depends(get_temporal_reasoning_service),
) -> EntityHistoryAnalysisResponse:
    analysis = service.analyze_entity_history(
        entity_id=entity_id, start_date=start_date, end_date=end_date
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")
    return analysis


@router.get(
    "/project/{project_id}/membership",
    response_model=ProjectRosterResponse,
    summary="Retrieve project membership history or active roster at a UTC timestamp",
)
async def get_project_membership(
    project_id: str,
    at_time: Optional[str] = Query(default=None),
    service: TemporalReasoningService = Depends(get_temporal_reasoning_service),
) -> ProjectRosterResponse:
    roster = service.get_project_membership(project_id=project_id, at_time=at_time)
    if roster is None:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return roster


@router.get(
    "/entity/{entity_id}/recorded",
    response_model=RecordedFactsResponse,
    summary="Retrieve facts filtered by system ingestion timestamp (recorded_at)",
)
async def get_facts_by_recorded_time(
    entity_id: str,
    recorded_start: Optional[str] = Query(default=None),
    recorded_end: Optional[str] = Query(default=None),
    service: TemporalReasoningService = Depends(get_temporal_reasoning_service),
) -> RecordedFactsResponse:
    result = service.get_facts_by_recorded_time(
        entity_id=entity_id,
        recorded_start=recorded_start,
        recorded_end=recorded_end,
    )
    if result is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")
    return result
