import os
from functools import lru_cache
from pathlib import Path
from fastapi import Depends

from app.core.config import Settings, get_settings
from app.graph.connection import Neo4jConnectionManager, get_neo4j_manager
from app.repositories.graph_repository import GraphRepository
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.services.document_store import DocumentStore
from app.services.ingestion_pipeline import IngestionPipeline
from app.services.investigation_store import InvestigationStore
from app.temporal.reasoning_service import TemporalReasoningService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = Path(os.getenv("CHRONOGRAPH_DATA_DIR", str(PROJECT_ROOT / "data")))


def get_graph_repository(
    manager: Neo4jConnectionManager = Depends(get_neo4j_manager),
) -> GraphRepository:
    """FastAPI dependency returning a GraphRepository bound to the Neo4j manager."""
    return GraphRepository(manager)


def get_temporal_reasoning_service(
    repository: GraphRepository = Depends(get_graph_repository),
) -> TemporalReasoningService:
    """FastAPI dependency returning a TemporalReasoningService."""
    return TemporalReasoningService(repository)


@lru_cache
def get_document_store() -> DocumentStore:
    """Return cached local DocumentStore instance."""
    return DocumentStore(
        uploads_dir=DATA_DIR / "uploads",
        index_path=DATA_DIR / "processed" / "documents_index.json",
    )


@lru_cache
def get_investigation_store() -> InvestigationStore:
    """Return cached local InvestigationStore instance."""
    return InvestigationStore(
        index_path=DATA_DIR / "processed" / "investigations_index.json",
    )


def get_ingestion_pipeline(
    store: DocumentStore = Depends(get_document_store),
    repository: GraphRepository = Depends(get_graph_repository),
    settings: Settings = Depends(get_settings),
) -> IngestionPipeline:
    """FastAPI dependency creating an IngestionPipeline."""
    return IngestionPipeline(store=store, repository=repository, settings=settings)


def get_graphrag_engine(
    repository: GraphRepository = Depends(get_graph_repository),
    reasoning_service: TemporalReasoningService = Depends(get_temporal_reasoning_service),
    document_store: DocumentStore = Depends(get_document_store),
    investigation_store: InvestigationStore = Depends(get_investigation_store),
    settings: Settings = Depends(get_settings),
) -> GraphRAGEngine:
    """FastAPI dependency creating a GraphRAGEngine."""
    return GraphRAGEngine(
        repository=repository,
        reasoning_service=reasoning_service,
        document_store=document_store,
        investigation_store=investigation_store,
        settings=settings,
    )
