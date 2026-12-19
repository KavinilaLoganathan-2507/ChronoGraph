from functools import lru_cache
from pathlib import Path
from fastapi import Depends

from app.core.config import Settings, get_settings
from app.graph.connection import Neo4jConnectionManager, get_neo4j_manager
from app.repositories.graph_repository import GraphRepository
from app.services.document_store import DocumentStore
from app.services.ingestion_pipeline import IngestionPipeline
from app.temporal.reasoning_service import TemporalReasoningService

PROJECT_ROOT = Path(__file__).resolve().parents[3]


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
        uploads_dir=PROJECT_ROOT / "data" / "uploads",
        index_path=PROJECT_ROOT / "data" / "processed" / "documents_index.json",
    )


def get_ingestion_pipeline(
    store: DocumentStore = Depends(get_document_store),
    repository: GraphRepository = Depends(get_graph_repository),
    settings: Settings = Depends(get_settings),
) -> IngestionPipeline:
    """FastAPI dependency creating an IngestionPipeline."""
    return IngestionPipeline(store=store, repository=repository, settings=settings)
