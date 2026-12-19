from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_graphrag_engine, get_investigation_store
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.schemas.investigation import (
    InvestigationListResponse,
    InvestigationQueryRequest,
    InvestigationRecord,
)
from app.services.investigation_store import InvestigationStore

router = APIRouter(prefix="/investigations", tags=["Investigations"])


@router.post(
    "/query",
    response_model=InvestigationRecord,
    summary="Run a natural-language Temporal GraphRAG forensic investigation",
)
async def query_investigation(
    payload: InvestigationQueryRequest,
    engine: GraphRAGEngine = Depends(get_graphrag_engine),
) -> InvestigationRecord:
    return engine.run_investigation(
        question=payload.question,
        use_llm=payload.use_llm,
        max_results=payload.max_results,
        include_semantic=payload.include_semantic,
    )


@router.get(
    "",
    response_model=InvestigationListResponse,
    summary="List past forensic investigations",
)
async def list_investigations(
    store: InvestigationStore = Depends(get_investigation_store),
) -> InvestigationListResponse:
    items = store.list_investigations()
    return InvestigationListResponse(items=items, total=len(items))


@router.get(
    "/{investigation_id}",
    response_model=InvestigationRecord,
    summary="Retrieve full evidence and answer details for a saved investigation",
)
async def get_investigation(
    investigation_id: str,
    store: InvestigationStore = Depends(get_investigation_store),
) -> InvestigationRecord:
    record = store.get(investigation_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    return record
