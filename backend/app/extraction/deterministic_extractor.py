import hashlib
import re
from typing import Any, Dict, List, Optional

from app.extraction.schemas import (
    EntityTypeLiteral,
    ExtractedEntity,
    ExtractedEvent,
    ExtractedRelationship,
    ExtractionBundle,
    RelationshipTypeLiteral,
)
from app.extraction.temporal_normalizer import normalize_timestamp
from app.graph.schema import ALLOWED_ENTITY_LABELS, ALLOWED_RELATIONSHIP_TYPES
from app.ingestion.cleaner import TextChunk


_WORKS_IN_RE = re.compile(
    r"(?P<emp>(?:Employee\s+[A-Z0-9]+(?:\s*\([^)]+\))?|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+))\s+"
    r"(?:works?\s+in|worked\s+in|belongs?\s+to|onboarded\s+to)\s+(?:the\s+)?"
    r"(?P<dept>[A-Z][A-Za-z0-9\s&-]{1,40}?\s+Department)"
    r"(?:\s+as\s+(?:a|an)?\s*(?P<role>[A-Za-z0-9\s/-]{2,40}))?",
    re.IGNORECASE,
)

_TRANSFERRED_RE = re.compile(
    r"(?P<emp>(?:Employee\s+[A-Z0-9]+(?:\s*\([^)]+\))?|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+))\s+"
    r"transferred\s+(?:from\s+(?:the\s+)?(?P<from_dept>[A-Z][A-Za-z0-9\s&-]{1,40}?\s+Department)\s+)?"
    r"to\s+(?:the\s+)?(?P<to_dept>[A-Z][A-Za-z0-9\s&-]{1,40}?\s+Department)"
    r"(?:\s+as\s+(?:a|an)?\s*(?P<role>[A-Za-z0-9\s/-]{2,40}))?",
    re.IGNORECASE,
)

_JOINED_PROJ_RE = re.compile(
    r"(?P<emp>(?:Employee\s+[A-Z0-9]+(?:\s*\([^)]+\))?|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+))\s+"
    r"(?:joins?|joined|assigned\s+to)\s+(?P<proj>Project\s+[A-Z][A-Za-z0-9_-]{1,30})"
    r"(?:\s+as\s+(?:a|an)?\s*(?P<role>[A-Za-z0-9\s/-]{2,40}))?",
    re.IGNORECASE,
)

_BECAME_LEAD_RE = re.compile(
    r"(?P<emp>(?:Employee\s+[A-Z0-9]+(?:\s*\([^)]+\))?|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+))\s+"
    r"(?:becomes?|became|promoted\s+to|appointed|manages?)\s+(?:the\s+)?"
    r"(?P<role>Project\s+Lead|Manager|Lead)?\s*(?:of|for|on)?\s*"
    r"(?P<proj>Project\s+[A-Z][A-Za-z0-9_-]{1,30})",
    re.IGNORECASE,
)


def _clean_role(role: Optional[str]) -> Optional[str]:
    if not role:
        return None
    cleaned = re.split(r"[.;,\n]", role.strip())[0].strip()
    return cleaned or None


def _coerce_entity_type(value: Optional[str], default: EntityTypeLiteral = "Organization") -> EntityTypeLiteral:
    if value and value in ALLOWED_ENTITY_LABELS:
        return value  # type: ignore[return-value]
    return default


def _coerce_rel_type(value: Optional[str], default: RelationshipTypeLiteral = "ASSIGNED_TO") -> RelationshipTypeLiteral:
    if value:
        upper = value.strip().upper().replace(" ", "_")
        if upper in ALLOWED_RELATIONSHIP_TYPES and upper not in {"OCCURRED_IN", "EVIDENCED_BY"}:
            return upper  # type: ignore[return-value]
    return default


def _deterministic_event_id(doc_id: str, index: int, title: str) -> str:
    digest = hashlib.sha1(f"{doc_id}:{index}:{title}".encode("utf-8")).hexdigest()[:8]
    return f"evt_{doc_id[-6:]}_{digest}"


def extract_from_structured_records(
    records: List[Dict[str, Any]],
    doc_id: str,
) -> ExtractionBundle:
    """Deterministically extract entities, relationships, and events from CSV/JSON records."""
    entities: List[ExtractedEntity] = []
    relationships: List[ExtractedRelationship] = []
    events: List[ExtractedEvent] = []

    for idx, record in enumerate(records, start=1):
        # Support ChronoGraph native JSON structure directly if present
        if "entities" in record or "relationships" in record or "events" in record:
            for ent in record.get("entities", []):
                if isinstance(ent, dict) and ent.get("name") and ent.get("entity_type") in ALLOWED_ENTITY_LABELS:
                    entities.append(
                        ExtractedEntity(
                            id=ent.get("id"),
                            name=str(ent["name"]),
                            entity_type=ent["entity_type"],
                            description=str(ent.get("description", "")),
                            source_document=doc_id,
                            confidence=float(ent.get("confidence", 0.95)),
                        )
                    )
            for rel in record.get("relationships", []):
                if isinstance(rel, dict) and rel.get("source_name") and rel.get("target_name"):
                    norm_from = normalize_timestamp(rel.get("valid_from"))
                    norm_to = normalize_timestamp(rel.get("valid_to")) if rel.get("valid_to") else None
                    norm_evt = normalize_timestamp(rel.get("event_time") or rel.get("valid_from"))
                    relationships.append(
                        ExtractedRelationship(
                            rel_id=rel.get("rel_id"),
                            source_name=str(rel["source_name"]),
                            source_type=_coerce_entity_type(rel.get("source_type"), "Employee"),
                            target_name=str(rel["target_name"]),
                            target_type=_coerce_entity_type(rel.get("target_type"), "Project"),
                            rel_type=_coerce_rel_type(rel.get("rel_type")),
                            role=rel.get("role"),
                            valid_from=norm_from.utc_iso,
                            valid_to=norm_to.utc_iso if norm_to else None,
                            event_time=norm_evt.utc_iso,
                            source_document=doc_id,
                            evidence_passage=str(rel.get("evidence_passage") or f"Structured JSON record {idx}"),
                            confidence=float(rel.get("confidence", 0.95)),
                            timestamp_missing=norm_from.is_missing and norm_evt.is_missing,
                        )
                    )
            for evt in record.get("events", []):
                if isinstance(evt, dict) and evt.get("title"):
                    norm_evt = normalize_timestamp(evt.get("event_time"))
                    events.append(
                        ExtractedEvent(
                            id=evt.get("id"),
                            title=str(evt["title"]),
                            event_type=str(evt.get("event_type", "enterprise_event")),
                            description=str(evt.get("description", "")),
                            event_time=norm_evt.utc_iso,
                            timestamp_missing=norm_evt.is_missing,
                            participant_names=[str(p) for p in evt.get("participant_names", [])],
                            target_name=evt.get("target_name"),
                            source_document=doc_id,
                            evidence_passage=str(evt.get("evidence_passage") or evt["title"]),
                            confidence=float(evt.get("confidence", 0.95)),
                        )
                    )
            continue

        # Flat CSV / JSON row mapping
        lowered = {str(k).strip().lower(): str(v).strip() for k, v in record.items() if str(v).strip()}
        source_name = (
            lowered.get("source_name")
            or lowered.get("employee")
            or lowered.get("employee_name")
            or lowered.get("subject")
            or lowered.get("source")
        )
        target_name = (
            lowered.get("target_name")
            or lowered.get("department")
            or lowered.get("project")
            or lowered.get("system")
            or lowered.get("target")
        )
        if not source_name or not target_name:
            continue

        source_type = _coerce_entity_type(
            lowered.get("source_type"),
            "Employee",
        )
        default_target_type: EntityTypeLiteral = "Department"
        if "project" in lowered and lowered.get("project") == target_name:
            default_target_type = "Project"
        elif "system" in lowered and lowered.get("system") == target_name:
            default_target_type = "System"
        elif "location" in lowered and lowered.get("location") == target_name:
            default_target_type = "Location"
        elif "organization" in lowered and lowered.get("organization") == target_name:
            default_target_type = "Organization"

        target_type = _coerce_entity_type(lowered.get("target_type"), default_target_type)
        rel_type = _coerce_rel_type(
            lowered.get("rel_type") or lowered.get("relationship") or lowered.get("action"),
            "ASSIGNED_TO" if target_type == "Project" else "WORKS_IN",
        )
        role = lowered.get("role") or lowered.get("title")
        raw_time = (
            lowered.get("valid_from")
            or lowered.get("event_time")
            or lowered.get("date")
            or lowered.get("timestamp")
        )
        norm_from = normalize_timestamp(raw_time)
        norm_to = normalize_timestamp(lowered.get("valid_to")) if lowered.get("valid_to") else None
        norm_evt = normalize_timestamp(lowered.get("event_time") or raw_time)
        evidence = lowered.get("evidence_passage") or lowered.get("description") or (
            ", ".join(f"{k}={v}" for k, v in lowered.items())
        )

        entities.append(
            ExtractedEntity(
                name=source_name,
                entity_type=source_type,
                description=lowered.get("source_description", ""),
                source_document=doc_id,
                confidence=0.95,
            )
        )
        entities.append(
            ExtractedEntity(
                name=target_name,
                entity_type=target_type,
                description=lowered.get("target_description", ""),
                source_document=doc_id,
                confidence=0.95,
            )
        )
        relationships.append(
            ExtractedRelationship(
                source_name=source_name,
                source_type=source_type,
                target_name=target_name,
                target_type=target_type,
                rel_type=rel_type,
                role=role,
                valid_from=norm_from.utc_iso,
                valid_to=norm_to.utc_iso if norm_to else None,
                event_time=norm_evt.utc_iso,
                source_document=doc_id,
                evidence_passage=evidence,
                confidence=0.95,
                timestamp_missing=norm_from.is_missing and norm_evt.is_missing,
            )
        )
        events.append(
            ExtractedEvent(
                id=_deterministic_event_id(doc_id, idx, f"{source_name}_{rel_type}_{target_name}"),
                title=f"{source_name} {rel_type.replace('_', ' ').lower()} {target_name}",
                event_type=lowered.get("event_type") or rel_type.lower(),
                description=evidence,
                event_time=norm_evt.utc_iso,
                timestamp_missing=norm_evt.is_missing,
                participant_names=[source_name],
                target_name=target_name,
                source_document=doc_id,
                evidence_passage=evidence,
                confidence=0.95,
            )
        )

    return ExtractionBundle(
        source_document=doc_id,
        entities=entities,
        relationships=relationships,
        events=events,
    )


def extract_from_text_chunks(
    chunks: List[TextChunk],
    doc_id: str,
) -> ExtractionBundle:
    """Rule-based deterministic forensic extraction for unstructured text chunks."""
    entities: List[ExtractedEntity] = []
    relationships: List[ExtractedRelationship] = []
    events: List[ExtractedEvent] = []
    seen_sentences = set()
    event_counter = 0

    for chunk in chunks:
        lines = [seg.strip() for seg in re.split(r"(?<=[.!?])\s+|\n+", chunk.text) if seg.strip()]
        for sentence in lines:
            if sentence in seen_sentences:
                continue
            seen_sentences.add(sentence)

            ts = normalize_timestamp(sentence)

            # 1. Department transfer (e.g., Employee A transferred from Finance Department to IT Department)
            transfer_m = _TRANSFERRED_RE.search(sentence)
            if transfer_m:
                emp = transfer_m.group("emp").strip()
                from_dept = transfer_m.group("from_dept").strip() if transfer_m.group("from_dept") else None
                to_dept = transfer_m.group("to_dept").strip()
                role = _clean_role(transfer_m.group("role"))

                entities.append(ExtractedEntity(name=emp, entity_type="Employee", source_document=doc_id, confidence=0.88))
                entities.append(ExtractedEntity(name=to_dept, entity_type="Department", source_document=doc_id, confidence=0.88))
                if from_dept:
                    entities.append(ExtractedEntity(name=from_dept, entity_type="Department", source_document=doc_id, confidence=0.88))

                relationships.append(
                    ExtractedRelationship(
                        source_name=emp,
                        source_type="Employee",
                        target_name=to_dept,
                        target_type="Department",
                        rel_type="TRANSFERRED_TO",
                        role=role,
                        valid_from=ts.utc_iso,
                        event_time=ts.utc_iso,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.88,
                        timestamp_missing=ts.is_missing,
                    )
                )
                relationships.append(
                    ExtractedRelationship(
                        source_name=emp,
                        source_type="Employee",
                        target_name=to_dept,
                        target_type="Department",
                        rel_type="WORKS_IN",
                        role=role,
                        valid_from=ts.utc_iso,
                        event_time=ts.utc_iso,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.88,
                        timestamp_missing=ts.is_missing,
                    )
                )
                event_counter += 1
                events.append(
                    ExtractedEvent(
                        id=_deterministic_event_id(doc_id, event_counter, sentence),
                        title=f"{emp} transferred to {to_dept}",
                        event_type="department_transfer",
                        description=sentence,
                        event_time=ts.utc_iso,
                        timestamp_missing=ts.is_missing,
                        participant_names=[emp],
                        target_name=to_dept,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.88,
                    )
                )
                continue

            # 2. Works in Department
            works_m = _WORKS_IN_RE.search(sentence)
            if works_m:
                emp = works_m.group("emp").strip()
                dept = works_m.group("dept").strip()
                role = _clean_role(works_m.group("role"))
                entities.append(ExtractedEntity(name=emp, entity_type="Employee", source_document=doc_id, confidence=0.86))
                entities.append(ExtractedEntity(name=dept, entity_type="Department", source_document=doc_id, confidence=0.86))
                relationships.append(
                    ExtractedRelationship(
                        source_name=emp,
                        source_type="Employee",
                        target_name=dept,
                        target_type="Department",
                        rel_type="WORKS_IN",
                        role=role,
                        valid_from=ts.utc_iso,
                        event_time=ts.utc_iso,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.86,
                        timestamp_missing=ts.is_missing,
                    )
                )
                event_counter += 1
                events.append(
                    ExtractedEvent(
                        id=_deterministic_event_id(doc_id, event_counter, sentence),
                        title=f"{emp} assigned to {dept}",
                        event_type="department_assignment",
                        description=sentence,
                        event_time=ts.utc_iso,
                        timestamp_missing=ts.is_missing,
                        participant_names=[emp],
                        target_name=dept,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.86,
                    )
                )
                continue

            # 3. Became lead / manages Project
            lead_m = _BECAME_LEAD_RE.search(sentence)
            if lead_m:
                emp = lead_m.group("emp").strip()
                proj = lead_m.group("proj").strip()
                role = _clean_role(lead_m.group("role")) or "Project Lead"
                entities.append(ExtractedEntity(name=emp, entity_type="Employee", source_document=doc_id, confidence=0.88))
                entities.append(ExtractedEntity(name=proj, entity_type="Project", source_document=doc_id, confidence=0.88))
                relationships.append(
                    ExtractedRelationship(
                        source_name=emp,
                        source_type="Employee",
                        target_name=proj,
                        target_type="Project",
                        rel_type="MANAGES",
                        role=role,
                        valid_from=ts.utc_iso,
                        event_time=ts.utc_iso,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.88,
                        timestamp_missing=ts.is_missing,
                    )
                )
                event_counter += 1
                events.append(
                    ExtractedEvent(
                        id=_deterministic_event_id(doc_id, event_counter, sentence),
                        title=f"{emp} became {role} of {proj}",
                        event_type="role_change",
                        description=sentence,
                        event_time=ts.utc_iso,
                        timestamp_missing=ts.is_missing,
                        participant_names=[emp],
                        target_name=proj,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.88,
                    )
                )
                continue

            # 4. Joined / assigned to Project
            proj_m = _JOINED_PROJ_RE.search(sentence)
            if proj_m:
                emp = proj_m.group("emp").strip()
                proj = proj_m.group("proj").strip()
                role = _clean_role(proj_m.group("role")) or "Contributor"
                entities.append(ExtractedEntity(name=emp, entity_type="Employee", source_document=doc_id, confidence=0.86))
                entities.append(ExtractedEntity(name=proj, entity_type="Project", source_document=doc_id, confidence=0.86))
                relationships.append(
                    ExtractedRelationship(
                        source_name=emp,
                        source_type="Employee",
                        target_name=proj,
                        target_type="Project",
                        rel_type="ASSIGNED_TO",
                        role=role,
                        valid_from=ts.utc_iso,
                        event_time=ts.utc_iso,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.86,
                        timestamp_missing=ts.is_missing,
                    )
                )
                event_counter += 1
                events.append(
                    ExtractedEvent(
                        id=_deterministic_event_id(doc_id, event_counter, sentence),
                        title=f"{emp} joined {proj}",
                        event_type="project_assignment",
                        description=sentence,
                        event_time=ts.utc_iso,
                        timestamp_missing=ts.is_missing,
                        participant_names=[emp],
                        target_name=proj,
                        source_document=doc_id,
                        evidence_passage=sentence,
                        confidence=0.86,
                    )
                )

    return ExtractionBundle(
        source_document=doc_id,
        entities=entities,
        relationships=relationships,
        events=events,
    )
