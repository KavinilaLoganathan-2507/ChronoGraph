import hashlib
from typing import Dict, List, Tuple

from app.extraction.entity_resolver import ConservativeEntityResolver
from app.extraction.schemas import (
    ExtractedEntity,
    ExtractedEvent,
    ExtractedRelationship,
    ExtractionBundle,
    ExtractionConflict,
)


def _stable_rel_id(rel: ExtractedRelationship, source_id: str, target_id: str) -> str:
    if rel.rel_id:
        return rel.rel_id
    sig = f"{rel.source_document}|{source_id}|{rel.rel_type}|{target_id}|{rel.role or ''}|{rel.valid_from or ''}|{rel.event_time or ''}"
    digest = hashlib.sha1(sig.encode("utf-8")).hexdigest()[:12]
    return f"rel_{digest}"


def validate_and_resolve_bundle(
    bundle: ExtractionBundle,
    resolver: ConservativeEntityResolver,
) -> Tuple[
    List[ExtractedEntity],
    List[ExtractedRelationship],
    List[ExtractedEvent],
    List[ExtractionConflict],
]:
    """Deduplicate entities, resolve relationship endpoints, and flag temporal conflicts."""
    resolved_entities_map: Dict[str, ExtractedEntity] = {}
    conflicts: List[ExtractionConflict] = list(bundle.conflicts)

    def ensure_entity(name: str, entity_type: str, description: str = "", confidence: float = 0.9) -> ExtractedEntity:
        candidate = ExtractedEntity(
            name=name,
            entity_type=entity_type,  # type: ignore[arg-type]
            description=description,
            source_document=bundle.source_document,
            confidence=confidence,
        )
        resolved = resolver.resolve(candidate)
        assert resolved.id is not None
        if resolved.id not in resolved_entities_map:
            resolved_entities_map[resolved.id] = resolved
        return resolved_entities_map[resolved.id]

    for ent in bundle.entities:
        resolved = resolver.resolve(ent)
        assert resolved.id is not None
        existing = resolved_entities_map.get(resolved.id)
        if existing is None or len(resolved.description) > len(existing.description):
            resolved_entities_map[resolved.id] = resolved

    resolved_rels_map: Dict[str, ExtractedRelationship] = {}
    active_works_in_by_emp: Dict[str, List[ExtractedRelationship]] = {}

    for rel in bundle.relationships:
        src = ensure_entity(rel.source_name, rel.source_type, confidence=rel.confidence)
        tgt = ensure_entity(rel.target_name, rel.target_type, confidence=rel.confidence)
        assert src.id and tgt.id

        rel_id = _stable_rel_id(rel, src.id, tgt.id)
        resolved_rel = rel.model_copy(
            update={
                "rel_id": rel_id,
                "source_name": src.name,
                "target_name": tgt.name,
            }
        )
        # Attach resolved IDs via helper lookup during graph persistence
        resolved_rels_map[rel_id] = resolved_rel

        if resolved_rel.timestamp_missing:
            conflicts.append(
                ExtractionConflict(
                    conflict_type="missing_timestamp",
                    severity="warning",
                    message=(
                        f"Relationship '{src.name} -[{resolved_rel.rel_type}]-> {tgt.name}' "
                        "lacks an explicit event/validity timestamp; recorded_at will not be substituted."
                    ),
                    related_ids=[rel_id],
                )
            )

        if resolved_rel.rel_type == "WORKS_IN" and resolved_rel.valid_to is None:
            active_works_in_by_emp.setdefault(src.id, []).append(resolved_rel)

    # Detect multiple open-ended WORKS_IN departments and close earlier ones only on clear chronological order
    for emp_id, active_rels in active_works_in_by_emp.items():
        if len(active_rels) > 1:
            dated = [r for r in active_rels if r.valid_from]
            dated.sort(key=lambda r: r.valid_from or "")
            if len(dated) >= 2:
                for earlier, later in zip(dated, dated[1:]):
                    if earlier.target_name != later.target_name and earlier.rel_id:
                        resolved_rels_map[earlier.rel_id] = earlier.model_copy(
                            update={"valid_to": later.valid_from}
                        )
            else:
                conflicts.append(
                    ExtractionConflict(
                        conflict_type="concurrent_active_department",
                        severity="warning",
                        message=(
                            f"Entity '{emp_id}' has {len(active_rels)} active WORKS_IN departments "
                            "without sufficient timestamps to order transitions."
                        ),
                        related_ids=[r.rel_id or "" for r in active_rels],
                    )
                )

    resolved_events_map: Dict[str, ExtractedEvent] = {}
    for idx, evt in enumerate(bundle.events, start=1):
        evt_id = evt.id or f"evt_{bundle.source_document}_{idx:03d}"
        if evt.timestamp_missing:
            conflicts.append(
                ExtractionConflict(
                    conflict_type="missing_event_timestamp",
                    severity="warning",
                    message=f"Event '{evt.title}' has no explicit event_time; timeline placement deferred.",
                    related_ids=[evt_id],
                )
            )
        resolved_events_map[evt_id] = evt.model_copy(update={"id": evt_id})

    return (
        list(resolved_entities_map.values()),
        list(resolved_rels_map.values()),
        list(resolved_events_map.values()),
        conflicts,
    )
