from typing import List

from app.core.config import Settings
from app.core.logging import get_logger
from app.extraction.deterministic_extractor import (
    extract_from_structured_records,
    extract_from_text_chunks,
)
from app.extraction.entity_resolver import ConservativeEntityResolver
from app.extraction.llm_extractor import LLMExtractionClient
from app.extraction.schemas import ExtractionBundle
from app.extraction.validator import validate_and_resolve_bundle
from app.graph.connection import Neo4jConnectionError
from app.ingestion.cleaner import chunk_text, clean_text
from app.ingestion.parsers import DocumentParseError, parse_document
from app.repositories.graph_repository import GraphRepository
from app.schemas.document import ChunkPreview, DocumentRecord
from app.services.document_store import DocumentStore
from app.temporal.clock import utc_now_iso

logger = get_logger(__name__)


class IngestionPipeline:
    """10-stage modular ingestion pipeline from uploaded file to Neo4j Temporal Graph."""

    def __init__(
        self,
        store: DocumentStore,
        repository: GraphRepository,
        settings: Settings,
    ) -> None:
        self._store = store
        self._repository = repository
        self._settings = settings
        self._llm_client = LLMExtractionClient(settings)

    def _load_existing_entities(self) -> list:
        try:
            result = self._repository.list_entities(limit=500, offset=0)
            return result.get("items", [])
        except Exception:
            return []

    def process_document(
        self,
        doc_id: str,
        use_llm: bool = False,
    ) -> DocumentRecord:
        """Execute extraction, normalization, validation, and Neo4j graph construction."""
        record = self._store.get_document(doc_id)
        if record is None:
            raise KeyError(f"Document '{doc_id}' not found.")

        file_path = self._store.get_file_path(doc_id)
        if file_path is None:
            raise FileNotFoundError(f"Source file for document '{doc_id}' is missing on disk.")

        logs: List[str] = list(record.processing_logs)
        logs.append(f"[{utc_now_iso()}] Starting ingestion pipeline (use_llm={use_llm}).")
        record = record.model_copy(update={"status": "processing", "error_message": None, "processing_logs": logs})
        self._store.update_document(record)

        try:
            # Stage 2: Text & Structure Extraction
            parsed = parse_document(file_path, record.doc_type)
            logs.append(
                f"Parsed {parsed.doc_type.upper()}: pages={parsed.page_count}, rows={parsed.row_count}."
            )

            # Stage 3 & 4: Text Cleaning & Chunking
            cleaned = clean_text(parsed.raw_text)
            chunks = chunk_text(cleaned, doc_id=doc_id)
            chunk_previews = [
                ChunkPreview(
                    chunk_id=c.chunk_id,
                    index=c.index,
                    char_start=c.char_start,
                    char_end=c.char_end,
                    preview=c.text[:240],
                )
                for c in chunks[:50]
            ]
            logs.append(f"Cleaned text ({len(cleaned)} chars) into {len(chunks)} chunks.")

            # Stage 5-8: Entity, Relationship, Event Extraction & Temporal Normalization
            extractor_mode = "deterministic"
            raw_bundle = ExtractionBundle(source_document=doc_id)

            if parsed.structured_records:
                structured_bundle = extract_from_structured_records(
                    parsed.structured_records, doc_id=doc_id
                )
                raw_bundle.entities.extend(structured_bundle.entities)
                raw_bundle.relationships.extend(structured_bundle.relationships)
                raw_bundle.events.extend(structured_bundle.events)

            if chunks and (not parsed.structured_records or record.doc_type in {"txt", "pdf"}):
                llm_bundle = None
                if use_llm and self._llm_client.is_available:
                    llm_bundle = self._llm_client.extract_chunks(chunks, doc_id=doc_id)
                    if llm_bundle:
                        extractor_mode = "llm_with_validation"
                        raw_bundle.entities.extend(llm_bundle.entities)
                        raw_bundle.relationships.extend(llm_bundle.relationships)
                        raw_bundle.events.extend(llm_bundle.events)

                if llm_bundle is None:
                    text_bundle = extract_from_text_chunks(chunks, doc_id=doc_id)
                    raw_bundle.entities.extend(text_bundle.entities)
                    raw_bundle.relationships.extend(text_bundle.relationships)
                    raw_bundle.events.extend(text_bundle.events)

            # Stage 9: Conservative Entity Resolution & Data Validation
            existing_entities = self._load_existing_entities()
            resolver = ConservativeEntityResolver(existing_entities)
            entities, relationships, events, conflicts = validate_and_resolve_bundle(
                raw_bundle, resolver
            )
            logs.append(
                f"Extracted & validated {len(entities)} entities, "
                f"{len(relationships)} relationships, {len(events)} events, "
                f"{len(conflicts)} conflict/warning flags (mode={extractor_mode})."
            )

            # Persist extraction results before graph construction so failures preserve diagnostics
            record = record.model_copy(
                update={
                    "page_count": parsed.page_count,
                    "row_count": parsed.row_count,
                    "chunk_count": len(chunks),
                    "entity_count": len(entities),
                    "relationship_count": len(relationships),
                    "event_count": len(events),
                    "extractor_mode": extractor_mode,
                    "processing_logs": logs,
                    "chunks": chunk_previews,
                    "extracted_entities": entities,
                    "extracted_relationships": relationships,
                    "extracted_events": events,
                    "conflicts": conflicts,
                }
            )
            self._store.update_document(record)

            # Stage 10: Neo4j Temporal Graph Construction
            entity_id_by_key = {(e.entity_type, e.name): e.id for e in entities if e.id}
            now_iso = utc_now_iso()
            graph_persisted = False

            self._repository.ensure_schema()
            self._repository.upsert_document(
                {
                    "id": record.id,
                    "filename": record.filename,
                    "doc_type": record.doc_type,
                    "title": record.filename,
                    "source_system": record.source_system,
                    "is_synthetic": False,
                    "uploaded_at": record.uploaded_at,
                }
            )

            for ent in entities:
                self._repository.upsert_entity(
                    {
                        "id": ent.id,
                        "name": ent.name,
                        "entity_type": ent.entity_type,
                        "description": ent.description,
                        "source_document": doc_id,
                        "confidence": ent.confidence,
                        "validation_status": ent.validation_status,
                        "is_synthetic": False,
                        "recorded_at": now_iso,
                    }
                )

            for rel in relationships:
                src_id = entity_id_by_key.get((rel.source_type, rel.source_name))
                tgt_id = entity_id_by_key.get((rel.target_type, rel.target_name))
                if not src_id or not tgt_id:
                    continue
                if rel.rel_type == "WORKS_IN" and rel.valid_from:
                    self._repository.close_superseded_relationships(
                        source_id=src_id,
                        rel_type="WORKS_IN",
                        new_target_id=tgt_id,
                        effective_from=rel.valid_from,
                    )
                self._repository.create_temporal_relationship(
                    {
                        "rel_id": rel.rel_id,
                        "source_id": src_id,
                        "target_id": tgt_id,
                        "rel_type": rel.rel_type,
                        "role": rel.role,
                        "valid_from": rel.valid_from,
                        "valid_to": rel.valid_to,
                        "event_time": rel.event_time,
                        "recorded_at": now_iso,
                        "source_document": doc_id,
                        "evidence_passage": rel.evidence_passage,
                        "confidence": rel.confidence,
                        "is_synthetic": False,
                    }
                )

            for evt in events:
                if evt.event_time is None:
                    # Skip graph Event node creation if timestamp is missing, preserving conflict flag
                    continue
                participant_ids = [
                    ent.id
                    for ent in entities
                    if ent.id and ent.name in evt.participant_names
                ]
                target_id = next(
                    (ent.id for ent in entities if ent.id and ent.name == evt.target_name),
                    None,
                )
                self._repository.upsert_event(
                    {
                        "id": evt.id,
                        "title": evt.title,
                        "event_type": evt.event_type,
                        "description": evt.description,
                        "event_time": evt.event_time,
                        "recorded_at": now_iso,
                        "source_document": doc_id,
                        "evidence_passage": evt.evidence_passage,
                        "confidence": evt.confidence,
                        "participant_ids": participant_ids,
                        "target_entity_id": target_id,
                        "is_synthetic": False,
                    }
                )

            graph_persisted = True
            logs.append(f"[{utc_now_iso()}] Graph construction completed in Neo4j.")

            updated = record.model_copy(
                update={
                    "status": "completed",
                    "processed_at": now_iso,
                    "page_count": parsed.page_count,
                    "row_count": parsed.row_count,
                    "chunk_count": len(chunks),
                    "entity_count": len(entities),
                    "relationship_count": len(relationships),
                    "event_count": len(events),
                    "graph_persisted": graph_persisted,
                    "extractor_mode": extractor_mode,
                    "processing_logs": logs,
                    "chunks": chunk_previews,
                    "extracted_entities": entities,
                    "extracted_relationships": relationships,
                    "extracted_events": events,
                    "conflicts": conflicts,
                }
            )
            return self._store.update_document(updated)

        except (DocumentParseError, Neo4jConnectionError, Exception) as exc:
            logger.error("Document %s processing failed: %s", doc_id, exc)
            logs.append(f"[{utc_now_iso()}] ERROR: {exc}")
            failed = record.model_copy(
                update={
                    "status": "failed",
                    "processed_at": utc_now_iso(),
                    "error_message": str(exc),
                    "processing_logs": logs,
                }
            )
            return self._store.update_document(failed)
