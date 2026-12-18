import re
from typing import Dict, List, Optional, Tuple

from app.extraction.schemas import ExtractedEntity
from app.graph.schema import normalize_entity_name


_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

TYPE_PREFIXES: Dict[str, str] = {
    "Employee": "emp",
    "Department": "dept",
    "Project": "proj",
    "Organization": "org",
    "System": "sys",
    "Location": "loc",
}


def canonical_entity_key(entity_type: str, name: str) -> str:
    """Build a conservative canonical key so casing/punctuation tweaks do not duplicate nodes."""
    norm = normalize_entity_name(name)
    # Strip trailing generic suffix only when normalizing department names conservatively
    if entity_type == "Department" and not norm.endswith("department") and norm in {
        "finance",
        "it",
        "hr",
        "legal",
        "operations",
    }:
        norm = f"{norm} department"
    slug = _NON_ALNUM_RE.sub("_", norm).strip("_")
    return slug or "unknown"


def generate_entity_id(entity_type: str, name: str) -> str:
    """Create a deterministic canonical entity ID."""
    prefix = TYPE_PREFIXES.get(entity_type, "ent")
    key = canonical_entity_key(entity_type, name)
    return f"{prefix}_{key}"


class ConservativeEntityResolver:
    """Deduplicates entities across chunks conservatively while preserving auditability."""

    def __init__(
        self,
        existing_entities: Optional[List[Dict[str, str]]] = None,
    ) -> None:
        # Maps (entity_type, canonical_key) -> (id, canonical_name)
        self._registry: Dict[Tuple[str, str], Tuple[str, str]] = {}
        for item in existing_entities or []:
            etype = item["entity_type"]
            name = item["name"]
            eid = item["id"]
            key = canonical_entity_key(etype, name)
            self._registry[(etype, key)] = (eid, name)
            # Also register exact normalized name without suffix expansion
            raw_slug = _NON_ALNUM_RE.sub("_", normalize_entity_name(name)).strip("_")
            self._registry.setdefault((etype, raw_slug), (eid, name))

    def resolve(self, entity: ExtractedEntity) -> ExtractedEntity:
        """Resolve an extracted entity to an existing or canonical entity ID."""
        key = canonical_entity_key(entity.entity_type, entity.name)
        lookup = (entity.entity_type, key)
        if lookup in self._registry:
            canonical_id, canonical_name = self._registry[lookup]
            return entity.model_copy(
                update={"id": canonical_id, "name": canonical_name}
            )

        assigned_id = entity.id or generate_entity_id(entity.entity_type, entity.name)
        clean_name = " ".join(entity.name.strip().split())
        self._registry[lookup] = (assigned_id, clean_name)
        return entity.model_copy(update={"id": assigned_id, "name": clean_name})
