from typing import FrozenSet

ALLOWED_ENTITY_LABELS: FrozenSet[str] = frozenset(
    {
        "Employee",
        "Department",
        "Project",
        "Organization",
        "System",
        "Location",
    }
)

ALLOWED_RELATIONSHIP_TYPES: FrozenSet[str] = frozenset(
    {
        "WORKS_IN",
        "ASSIGNED_TO",
        "MANAGES",
        "MEMBER_OF",
        "PARTICIPATED_IN",
        "TRANSFERRED_TO",
        "CONNECTED_TO",
        "OCCURRED_IN",
        "LOCATED_IN",
        "EVIDENCED_BY",
    }
)

SCHEMA_STATEMENTS: tuple[str, ...] = (
    "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE",
    "CREATE CONSTRAINT document_id_unique IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE",
    "CREATE INDEX entity_normalized_name_idx IF NOT EXISTS FOR (n:Entity) ON (n.normalized_name)",
    "CREATE INDEX entity_type_idx IF NOT EXISTS FOR (n:Entity) ON (n.entity_type)",
    "CREATE INDEX event_time_idx IF NOT EXISTS FOR (e:Event) ON (e.event_time)",
)


def validate_entity_label(entity_type: str) -> str:
    """Validate an entity type against the strict Cypher label allow-list."""
    if entity_type not in ALLOWED_ENTITY_LABELS:
        raise ValueError(
            f"Unsupported entity_type '{entity_type}'. Allowed: {sorted(ALLOWED_ENTITY_LABELS)}"
        )
    return entity_type


def validate_relationship_type(rel_type: str) -> str:
    """Validate a relationship type against the strict Cypher relationship allow-list."""
    if rel_type not in ALLOWED_RELATIONSHIP_TYPES:
        raise ValueError(
            f"Unsupported relationship type '{rel_type}'. Allowed: {sorted(ALLOWED_RELATIONSHIP_TYPES)}"
        )
    return rel_type


def normalize_entity_name(name: str) -> str:
    """Normalize an entity name conservatively for deduplication."""
    return " ".join(name.strip().lower().split())
