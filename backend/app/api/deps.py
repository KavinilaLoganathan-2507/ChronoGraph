from fastapi import Depends

from app.graph.connection import Neo4jConnectionManager, get_neo4j_manager
from app.repositories.graph_repository import GraphRepository


def get_graph_repository(
    manager: Neo4jConnectionManager = Depends(get_neo4j_manager),
) -> GraphRepository:
    """FastAPI dependency returning a GraphRepository bound to the Neo4j manager."""
    return GraphRepository(manager)
