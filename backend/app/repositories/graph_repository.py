from typing import Any, Dict, List, Optional

from app.graph.connection import Neo4jConnectionManager
from app.graph.schema import (
    normalize_entity_name,
    validate_entity_label,
    validate_relationship_type,
)
from app.temporal.clock import parse_utc_datetime, utc_now_iso


class GraphRepository:
    """Repository encapsulating parameterized Neo4j Cypher operations for ChronoGraph."""

    def __init__(self, manager: Neo4jConnectionManager) -> None:
        self._manager = manager

    def ensure_schema(self) -> None:
        """Create constraints and indexes in Neo4j if not already present."""
        self._manager.ensure_schema()

    def upsert_document(self, doc: Dict[str, Any]) -> None:
        """Insert or update a source Document node."""
        uploaded_at = parse_utc_datetime(
            doc.get("uploaded_at") or utc_now_iso()
        ).isoformat().replace("+00:00", "Z")
        query = """
        MERGE (d:Document {id: $id})
        SET d.filename = $filename,
            d.doc_type = $doc_type,
            d.title = $title,
            d.source_system = $source_system,
            d.is_synthetic = $is_synthetic,
            d.uploaded_at = datetime($uploaded_at)
        """
        self._manager.execute_write(
            query,
            {
                "id": doc["id"],
                "filename": doc["filename"],
                "doc_type": doc["doc_type"],
                "title": doc.get("title", doc["filename"]),
                "source_system": doc.get("source_system", "manual_upload"),
                "is_synthetic": bool(doc.get("is_synthetic", False)),
                "uploaded_at": uploaded_at,
            },
        )

    def upsert_entity(self, entity: Dict[str, Any]) -> None:
        """Insert or update a domain Entity node using conservative normalized matching."""
        label = validate_entity_label(entity["entity_type"])
        normalized_name = normalize_entity_name(entity["name"])
        recorded_at = parse_utc_datetime(
            entity.get("recorded_at") or utc_now_iso()
        ).isoformat().replace("+00:00", "Z")

        # Validate label via allow-list before formatting the node label.
        query = f"""
        MERGE (n:Entity:{label} {{id: $id}})
        SET n.name = $name,
            n.normalized_name = $normalized_name,
            n.entity_type = $entity_type,
            n.description = $description,
            n.source_document = $source_document,
            n.confidence = $confidence,
            n.validation_status = $validation_status,
            n.is_synthetic = $is_synthetic,
            n.recorded_at = datetime($recorded_at)
        """
        self._manager.execute_write(
            query,
            {
                "id": entity["id"],
                "name": entity["name"].strip(),
                "normalized_name": normalized_name,
                "entity_type": label,
                "description": entity.get("description", ""),
                "source_document": entity.get("source_document"),
                "confidence": float(entity.get("confidence", 1.0)),
                "validation_status": entity.get("validation_status", "verified"),
                "is_synthetic": bool(entity.get("is_synthetic", False)),
                "recorded_at": recorded_at,
            },
        )

    def create_temporal_relationship(self, rel: Dict[str, Any]) -> None:
        """Create or update a unique temporal relationship without overwriting history."""
        rel_type = validate_relationship_type(rel["rel_type"])
        valid_from = (
            parse_utc_datetime(rel["valid_from"]).isoformat().replace("+00:00", "Z")
            if rel.get("valid_from")
            else None
        )
        valid_to = (
            parse_utc_datetime(rel["valid_to"]).isoformat().replace("+00:00", "Z")
            if rel.get("valid_to")
            else None
        )
        event_time = (
            parse_utc_datetime(rel["event_time"]).isoformat().replace("+00:00", "Z")
            if rel.get("event_time")
            else valid_from
        )
        recorded_at = parse_utc_datetime(
            rel.get("recorded_at") or utc_now_iso()
        ).isoformat().replace("+00:00", "Z")

        query = f"""
        MATCH (src:Entity {{id: $source_id}})
        MATCH (tgt:Entity {{id: $target_id}})
        MERGE (src)-[r:{rel_type} {{rel_id: $rel_id}}]->(tgt)
        SET r.role = $role,
            r.valid_from = CASE WHEN $valid_from IS NULL THEN NULL ELSE datetime($valid_from) END,
            r.valid_to = CASE WHEN $valid_to IS NULL THEN NULL ELSE datetime($valid_to) END,
            r.event_time = CASE WHEN $event_time IS NULL THEN NULL ELSE datetime($event_time) END,
            r.recorded_at = datetime($recorded_at),
            r.source_document = $source_document,
            r.evidence_passage = $evidence_passage,
            r.confidence = $confidence,
            r.is_synthetic = $is_synthetic
        """
        self._manager.execute_write(
            query,
            {
                "rel_id": rel["rel_id"],
                "source_id": rel["source_id"],
                "target_id": rel["target_id"],
                "role": rel.get("role"),
                "valid_from": valid_from,
                "valid_to": valid_to,
                "event_time": event_time,
                "recorded_at": recorded_at,
                "source_document": rel.get("source_document"),
                "evidence_passage": rel.get("evidence_passage"),
                "confidence": float(rel.get("confidence", 1.0)),
                "is_synthetic": bool(rel.get("is_synthetic", False)),
            },
        )

    def close_relationship(self, rel_id: str, valid_to: str) -> None:
        """Close an active temporal relationship by setting valid_to while preserving it."""
        valid_to_iso = parse_utc_datetime(valid_to).isoformat().replace("+00:00", "Z")
        query = """
        MATCH ()-[r {rel_id: $rel_id}]->()
        SET r.valid_to = datetime($valid_to)
        """
        self._manager.execute_write(
            query,
            {"rel_id": rel_id, "valid_to": valid_to_iso},
        )

    def close_superseded_relationships(
        self,
        source_id: str,
        rel_type: str,
        new_target_id: str,
        effective_from: str,
    ) -> None:
        """Set valid_to on older open-ended relationships when superseded by a later state."""
        validated_type = validate_relationship_type(rel_type)
        effective_iso = parse_utc_datetime(effective_from).isoformat().replace("+00:00", "Z")
        query = f"""
        MATCH (src:Entity {{id: $source_id}})-[r:{validated_type}]->(tgt:Entity)
        WHERE tgt.id <> $new_target_id
          AND r.valid_to IS NULL
          AND r.valid_from IS NOT NULL
          AND r.valid_from < datetime($effective_from)
        SET r.valid_to = datetime($effective_from)
        """
        self._manager.execute_write(
            query,
            {
                "source_id": source_id,
                "new_target_id": new_target_id,
                "effective_from": effective_iso,
            },
        )

    def upsert_event(self, event: Dict[str, Any]) -> None:
        """Insert or update an Event node and connect participating entities & evidence document."""
        event_time = parse_utc_datetime(event["event_time"]).isoformat().replace("+00:00", "Z")
        recorded_at = parse_utc_datetime(
            event.get("recorded_at") or utc_now_iso()
        ).isoformat().replace("+00:00", "Z")

        query = """
        MERGE (e:Event {id: $id})
        SET e.title = $title,
            e.event_type = $event_type,
            e.description = $description,
            e.event_time = datetime($event_time),
            e.recorded_at = datetime($recorded_at),
            e.source_document = $source_document,
            e.evidence_passage = $evidence_passage,
            e.confidence = $confidence,
            e.is_synthetic = $is_synthetic
        WITH e
        OPTIONAL MATCH (d:Document {id: $source_document})
        FOREACH (_ IN CASE WHEN d IS NOT NULL THEN [1] ELSE [] END |
            MERGE (e)-[:EVIDENCED_BY]->(d)
        )
        WITH e
        UNWIND $participant_ids AS pid
        MATCH (p:Entity {id: pid})
        MERGE (p)-[:PARTICIPATED_IN {
            rel_id: $id + '_' + pid,
            event_time: datetime($event_time),
            recorded_at: datetime($recorded_at),
            source_document: $source_document
        }]->(e)
        """
        self._manager.execute_write(
            query,
            {
                "id": event["id"],
                "title": event["title"],
                "event_type": event["event_type"],
                "description": event.get("description", ""),
                "event_time": event_time,
                "recorded_at": recorded_at,
                "source_document": event.get("source_document"),
                "evidence_passage": event.get("evidence_passage"),
                "confidence": float(event.get("confidence", 1.0)),
                "is_synthetic": bool(event.get("is_synthetic", False)),
                "participant_ids": event.get("participant_ids", []),
            },
        )

        target_id = event.get("target_entity_id")
        if target_id:
            occurred_query = """
            MATCH (e:Event {id: $event_id})
            MATCH (t:Entity {id: $target_id})
            MERGE (e)-[:OCCURRED_IN {
                rel_id: $event_id + '_in_' + $target_id,
                event_time: e.event_time,
                recorded_at: e.recorded_at,
                source_document: $source_document
            }]->(t)
            """
            self._manager.execute_write(
                occurred_query,
                {
                    "event_id": event["id"],
                    "target_id": target_id,
                    "source_document": event.get("source_document"),
                },
            )

    def get_dashboard_stats(self) -> Dict[str, int]:
        """Return live counts of documents, entities, temporal relationships, and events."""
        query = """
        CALL {
            MATCH (d:Document) RETURN count(d) AS documents_processed
        }
        CALL {
            MATCH (e:Entity) RETURN count(e) AS entities_extracted
        }
        CALL {
            MATCH (:Entity)-[r]->(:Entity) RETURN count(r) AS relationships_created
        }
        CALL {
            MATCH (ev:Event) RETURN count(ev) AS events_identified
        }
        RETURN documents_processed, entities_extracted, relationships_created, events_identified
        """
        rows = self._manager.execute_read(query)
        if not rows:
            return {
                "documents_processed": 0,
                "entities_extracted": 0,
                "relationships_created": 0,
                "events_identified": 0,
                "investigations_count": 0,
            }
        row = rows[0]
        return {
            "documents_processed": int(row.get("documents_processed", 0)),
            "entities_extracted": int(row.get("entities_extracted", 0)),
            "relationships_created": int(row.get("relationships_created", 0)),
            "events_identified": int(row.get("events_identified", 0)),
            "investigations_count": 0,
        }

    def get_recent_activity(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Return recent chronological events stored in Neo4j."""
        query = """
        MATCH (ev:Event)
        RETURN ev.id AS id,
               'event' AS kind,
               ev.title AS title,
               ev.description AS description,
               ev.event_time AS event_time,
               ev.recorded_at AS recorded_at,
               ev.source_document AS source_document
        ORDER BY ev.event_time DESC
        LIMIT $limit
        """
        return self._manager.execute_read(query, {"limit": limit})

    def list_entities(
        self,
        entity_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List entities with optional type and substring search filters."""
        if entity_type:
            validate_entity_label(entity_type)

        search_norm = normalize_entity_name(search) if search else None

        count_query = """
        MATCH (n:Entity)
        WHERE ($entity_type IS NULL OR n.entity_type = $entity_type)
          AND ($search IS NULL OR n.normalized_name CONTAINS $search OR toLower(n.description) CONTAINS $search)
        RETURN count(n) AS total
        """
        data_query = """
        MATCH (n:Entity)
        WHERE ($entity_type IS NULL OR n.entity_type = $entity_type)
          AND ($search IS NULL OR n.normalized_name CONTAINS $search OR toLower(n.description) CONTAINS $search)
        RETURN n.id AS id,
               n.name AS name,
               n.normalized_name AS normalized_name,
               n.entity_type AS entity_type,
               coalesce(n.description, '') AS description,
               n.source_document AS source_document,
               coalesce(n.confidence, 1.0) AS confidence,
               coalesce(n.validation_status, 'verified') AS validation_status,
               n.recorded_at AS recorded_at
        ORDER BY n.entity_type ASC, n.name ASC
        SKIP $offset
        LIMIT $limit
        """
        params = {
            "entity_type": entity_type,
            "search": search_norm,
            "offset": offset,
            "limit": limit,
        }
        total_rows = self._manager.execute_read(count_query, params)
        items = self._manager.execute_read(data_query, params)
        total = int(total_rows[0]["total"]) if total_rows else 0
        return {"items": items, "total": total}

    def get_entity_with_history(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single entity and all its historical incoming/outgoing relationships."""
        entity_query = """
        MATCH (n:Entity {id: $entity_id})
        RETURN n.id AS id,
               n.name AS name,
               n.normalized_name AS normalized_name,
               n.entity_type AS entity_type,
               coalesce(n.description, '') AS description,
               n.source_document AS source_document,
               coalesce(n.confidence, 1.0) AS confidence,
               coalesce(n.validation_status, 'verified') AS validation_status,
               n.recorded_at AS recorded_at
        """
        entity_rows = self._manager.execute_read(entity_query, {"entity_id": entity_id})
        if not entity_rows:
            return None

        rel_query = """
        MATCH (src:Entity)-[r]->(tgt:Entity)
        WHERE src.id = $entity_id OR tgt.id = $entity_id
        RETURN r.rel_id AS rel_id,
               src.id AS source_id,
               src.name AS source_name,
               src.entity_type AS source_type,
               tgt.id AS target_id,
               tgt.name AS target_name,
               tgt.entity_type AS target_type,
               type(r) AS rel_type,
               r.role AS role,
               r.valid_from AS valid_from,
               r.valid_to AS valid_to,
               r.event_time AS event_time,
               r.recorded_at AS recorded_at,
               r.source_document AS source_document,
               r.evidence_passage AS evidence_passage,
               coalesce(r.confidence, 1.0) AS confidence
        ORDER BY r.valid_from ASC, r.event_time ASC
        """
        relationships = self._manager.execute_read(rel_query, {"entity_id": entity_id})
        return {"entity": entity_rows[0], "relationships": relationships}

    def get_relationships_at_time(
        self, entity_id: str, at_time: str
    ) -> List[Dict[str, Any]]:
        """Reconstruct active relationships for an entity at a specific UTC point in time."""
        at_iso = parse_utc_datetime(at_time).isoformat().replace("+00:00", "Z")
        query = """
        MATCH (src:Entity)-[r]->(tgt:Entity)
        WHERE (src.id = $entity_id OR tgt.id = $entity_id)
          AND (r.valid_from IS NULL OR r.valid_from <= datetime($at_time))
          AND (r.valid_to IS NULL OR r.valid_to > datetime($at_time))
        RETURN r.rel_id AS rel_id,
               src.id AS source_id,
               src.name AS source_name,
               src.entity_type AS source_type,
               tgt.id AS target_id,
               tgt.name AS target_name,
               tgt.entity_type AS target_type,
               type(r) AS rel_type,
               r.role AS role,
               r.valid_from AS valid_from,
               r.valid_to AS valid_to,
               r.event_time AS event_time,
               r.recorded_at AS recorded_at,
               r.source_document AS source_document,
               r.evidence_passage AS evidence_passage,
               coalesce(r.confidence, 1.0) AS confidence
        ORDER BY r.valid_from ASC
        """
        return self._manager.execute_read(
            query, {"entity_id": entity_id, "at_time": at_iso}
        )

    def get_graph(
        self,
        entity_type: Optional[str] = None,
        rel_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        source_document: Optional[str] = None,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """Return filtered graph nodes and temporal edges."""
        if entity_type:
            validate_entity_label(entity_type)
        if rel_type:
            validate_relationship_type(rel_type)

        start_iso = (
            parse_utc_datetime(start_date).isoformat().replace("+00:00", "Z")
            if start_date
            else None
        )
        end_iso = (
            parse_utc_datetime(end_date).isoformat().replace("+00:00", "Z")
            if end_date
            else None
        )

        edge_query = """
        MATCH (src:Entity)-[r]->(tgt:Entity)
        WHERE ($rel_type IS NULL OR type(r) = $rel_type)
          AND ($source_document IS NULL OR r.source_document = $source_document)
          AND ($entity_type IS NULL OR src.entity_type = $entity_type OR tgt.entity_type = $entity_type)
          AND ($start_date IS NULL OR r.valid_to IS NULL OR r.valid_to >= datetime($start_date))
          AND ($end_date IS NULL OR r.valid_from IS NULL OR r.valid_from <= datetime($end_date))
        RETURN r.rel_id AS rel_id,
               src.id AS source,
               tgt.id AS target,
               type(r) AS rel_type,
               r.role AS role,
               r.valid_from AS valid_from,
               r.valid_to AS valid_to,
               r.event_time AS event_time,
               r.recorded_at AS recorded_at,
               r.source_document AS source_document,
               r.evidence_passage AS evidence_passage,
               coalesce(r.confidence, 1.0) AS confidence
        ORDER BY r.valid_from ASC
        LIMIT $limit
        """
        edges = self._manager.execute_read(
            edge_query,
            {
                "entity_type": entity_type,
                "rel_type": rel_type,
                "start_date": start_iso,
                "end_date": end_iso,
                "source_document": source_document,
                "limit": limit,
            },
        )

        node_ids = sorted({edge["source"] for edge in edges} | {edge["target"] for edge in edges})
        if node_ids:
            node_query = """
            MATCH (n:Entity)
            WHERE n.id IN $node_ids
            RETURN n.id AS id,
                   n.name AS name,
                   n.entity_type AS entity_type,
                   coalesce(n.description, '') AS description,
                   n.source_document AS source_document,
                   coalesce(n.confidence, 1.0) AS confidence,
                   coalesce(n.validation_status, 'verified') AS validation_status
            ORDER BY n.entity_type ASC, n.name ASC
            """
            nodes = self._manager.execute_read(node_query, {"node_ids": node_ids})
        else:
            node_query = """
            MATCH (n:Entity)
            WHERE ($entity_type IS NULL OR n.entity_type = $entity_type)
              AND ($source_document IS NULL OR n.source_document = $source_document)
            RETURN n.id AS id,
                   n.name AS name,
                   n.entity_type AS entity_type,
                   coalesce(n.description, '') AS description,
                   n.source_document AS source_document,
                   coalesce(n.confidence, 1.0) AS confidence,
                   coalesce(n.validation_status, 'verified') AS validation_status
            ORDER BY n.entity_type ASC, n.name ASC
            LIMIT $limit
            """
            nodes = self._manager.execute_read(
                node_query,
                {
                    "entity_type": entity_type,
                    "source_document": source_document,
                    "limit": limit,
                },
            )

        return {"nodes": nodes, "edges": edges}

    def get_neighborhood(
        self, entity_id: str, at_time: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Return 1-hop temporal neighborhood around an entity."""
        entity_check = self._manager.execute_read(
            "MATCH (n:Entity {id: $entity_id}) RETURN n.id AS id",
            {"entity_id": entity_id},
        )
        if not entity_check:
            return None

        at_iso = (
            parse_utc_datetime(at_time).isoformat().replace("+00:00", "Z")
            if at_time
            else None
        )
        edge_query = """
        MATCH (src:Entity)-[r]->(tgt:Entity)
        WHERE (src.id = $entity_id OR tgt.id = $entity_id)
          AND ($at_time IS NULL OR (
                (r.valid_from IS NULL OR r.valid_from <= datetime($at_time))
                AND (r.valid_to IS NULL OR r.valid_to > datetime($at_time))
          ))
        RETURN r.rel_id AS rel_id,
               src.id AS source,
               tgt.id AS target,
               type(r) AS rel_type,
               r.role AS role,
               r.valid_from AS valid_from,
               r.valid_to AS valid_to,
               r.event_time AS event_time,
               r.recorded_at AS recorded_at,
               r.source_document AS source_document,
               r.evidence_passage AS evidence_passage,
               coalesce(r.confidence, 1.0) AS confidence
        ORDER BY r.valid_from ASC
        """
        edges = self._manager.execute_read(
            edge_query, {"entity_id": entity_id, "at_time": at_iso}
        )
        node_ids = sorted(
            {entity_id}
            | {edge["source"] for edge in edges}
            | {edge["target"] for edge in edges}
        )
        node_query = """
        MATCH (n:Entity)
        WHERE n.id IN $node_ids
        RETURN n.id AS id,
               n.name AS name,
               n.entity_type AS entity_type,
               coalesce(n.description, '') AS description,
               n.source_document AS source_document,
               coalesce(n.confidence, 1.0) AS confidence,
               coalesce(n.validation_status, 'verified') AS validation_status
        """
        nodes = self._manager.execute_read(node_query, {"node_ids": node_ids})
        return {"nodes": nodes, "edges": edges}

    def get_timeline(
        self,
        entity_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Return chronological events, optionally filtered by entity or UTC time range."""
        start_iso = (
            parse_utc_datetime(start_date).isoformat().replace("+00:00", "Z")
            if start_date
            else None
        )
        end_iso = (
            parse_utc_datetime(end_date).isoformat().replace("+00:00", "Z")
            if end_date
            else None
        )

        query = """
        MATCH (ev:Event)
        OPTIONAL MATCH (p:Entity)-[:PARTICIPATED_IN]->(ev)
        OPTIONAL MATCH (ev)-[:OCCURRED_IN]->(loc:Entity)
        WITH ev, collect(DISTINCT p.id) AS participant_ids, collect(DISTINCT p.name) AS participant_names, head(collect(DISTINCT loc.name)) AS location_or_target
        WHERE ($entity_id IS NULL OR $entity_id IN participant_ids)
          AND ($start_date IS NULL OR ev.event_time >= datetime($start_date))
          AND ($end_date IS NULL OR ev.event_time <= datetime($end_date))
        RETURN ev.id AS id,
               ev.title AS title,
               ev.event_type AS event_type,
               coalesce(ev.description, '') AS description,
               ev.event_time AS event_time,
               ev.recorded_at AS recorded_at,
               ev.source_document AS source_document,
               ev.evidence_passage AS evidence_passage,
               coalesce(ev.confidence, 1.0) AS confidence,
               participant_ids,
               participant_names,
               location_or_target
        ORDER BY ev.event_time ASC
        LIMIT $limit
        """
        return self._manager.execute_read(
            query,
            {
                "entity_id": entity_id,
                "start_date": start_iso,
                "end_date": end_iso,
                "limit": limit,
            },
        )

    def get_relationships_in_range(
        self,
        entity_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return relationships for an entity overlapping [start_date, end_date] in UTC."""
        start_iso = (
            parse_utc_datetime(start_date).isoformat().replace("+00:00", "Z")
            if start_date
            else None
        )
        end_iso = (
            parse_utc_datetime(end_date).isoformat().replace("+00:00", "Z")
            if end_date
            else None
        )
        query = """
        MATCH (src:Entity)-[r]->(tgt:Entity)
        WHERE (src.id = $entity_id OR tgt.id = $entity_id)
          AND ($start_date IS NULL OR r.valid_to IS NULL OR r.valid_to > datetime($start_date))
          AND ($end_date IS NULL OR r.valid_from IS NULL OR r.valid_from <= datetime($end_date))
        RETURN r.rel_id AS rel_id,
               src.id AS source_id,
               src.name AS source_name,
               src.entity_type AS source_type,
               tgt.id AS target_id,
               tgt.name AS target_name,
               tgt.entity_type AS target_type,
               type(r) AS rel_type,
               r.role AS role,
               r.valid_from AS valid_from,
               r.valid_to AS valid_to,
               r.event_time AS event_time,
               r.recorded_at AS recorded_at,
               r.source_document AS source_document,
               r.evidence_passage AS evidence_passage,
               coalesce(r.confidence, 1.0) AS confidence
        ORDER BY r.valid_from ASC, r.event_time ASC
        """
        return self._manager.execute_read(
            query,
            {
                "entity_id": entity_id,
                "start_date": start_iso,
                "end_date": end_iso,
            },
        )

    def get_facts_recorded_in_range(
        self,
        entity_id: str,
        recorded_start: Optional[str] = None,
        recorded_end: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Query relationships by system ingestion time (recorded_at) rather than valid_from."""
        start_iso = (
            parse_utc_datetime(recorded_start).isoformat().replace("+00:00", "Z")
            if recorded_start
            else None
        )
        end_iso = (
            parse_utc_datetime(recorded_end).isoformat().replace("+00:00", "Z")
            if recorded_end
            else None
        )
        query = """
        MATCH (src:Entity)-[r]->(tgt:Entity)
        WHERE (src.id = $entity_id OR tgt.id = $entity_id)
          AND ($recorded_start IS NULL OR r.recorded_at >= datetime($recorded_start))
          AND ($recorded_end IS NULL OR r.recorded_at <= datetime($recorded_end))
        RETURN r.rel_id AS rel_id,
               src.id AS source_id,
               src.name AS source_name,
               src.entity_type AS source_type,
               tgt.id AS target_id,
               tgt.name AS target_name,
               tgt.entity_type AS target_type,
               type(r) AS rel_type,
               r.role AS role,
               r.valid_from AS valid_from,
               r.valid_to AS valid_to,
               r.event_time AS event_time,
               r.recorded_at AS recorded_at,
               r.source_document AS source_document,
               r.evidence_passage AS evidence_passage,
               coalesce(r.confidence, 1.0) AS confidence
        ORDER BY r.recorded_at ASC, r.valid_from ASC
        """
        return self._manager.execute_read(
            query,
            {
                "entity_id": entity_id,
                "recorded_start": start_iso,
                "recorded_end": end_iso,
            },
        )

    def clear_synthetic_data(self) -> None:
        """Remove only nodes/relationships marked is_synthetic = true."""
        self._manager.execute_write(
            "MATCH (n) WHERE n.is_synthetic = true DETACH DELETE n"
        )
