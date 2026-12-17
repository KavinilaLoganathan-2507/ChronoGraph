import json
from pathlib import Path
from typing import Any, Dict

from app.core.logging import get_logger
from app.repositories.graph_repository import GraphRepository

logger = get_logger(__name__)

DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "sample"
    / "synthetic_enterprise_dataset.json"
)


def load_synthetic_dataset(dataset_path: Path = DEFAULT_DATASET_PATH) -> Dict[str, Any]:
    """Load the synthetic enterprise dataset JSON file."""
    with dataset_path.open("r", encoding="utf-8") as handle:
        data: Dict[str, Any] = json.load(handle)
    return data


def seed_synthetic_dataset(
    repository: GraphRepository,
    dataset_path: Path = DEFAULT_DATASET_PATH,
    reset_synthetic: bool = False,
) -> Dict[str, int]:
    """Ensure Neo4j schema and idempotently load the synthetic enterprise dataset."""
    data = load_synthetic_dataset(dataset_path)
    repository.ensure_schema()

    if reset_synthetic:
        repository.clear_synthetic_data()

    documents = data.get("documents", [])
    entities = data.get("entities", [])
    relationships = data.get("relationships", [])
    events = data.get("events", [])

    for doc in documents:
        repository.upsert_document(doc)

    for entity in entities:
        repository.upsert_entity(entity)

    for rel in relationships:
        repository.create_temporal_relationship(rel)

    for event in events:
        repository.upsert_event(event)

    counts = {
        "documents": len(documents),
        "entities": len(entities),
        "relationships": len(relationships),
        "events": len(events),
    }
    logger.info("Seeded synthetic dataset into Neo4j: %s", counts)
    return counts
