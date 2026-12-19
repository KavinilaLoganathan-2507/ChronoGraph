import uuid
from typing import Any, Dict, List, Optional

from app.core.config import Settings
from app.core.logging import get_logger
from app.llm.provider import (
    DeterministicGroundedProvider,
    LLMProviderError,
    build_llm_provider,
)
from app.repositories.graph_repository import GraphRepository
from app.retrieval.question_analyzer import analyze_question
from app.retrieval.semantic_retriever import SemanticChunkRetriever
from app.schemas.graph import EntityNode, TemporalRelationship, TimelineEvent
from app.schemas.investigation import (
    AnswerMode,
    EvidenceItem,
    InvestigationRecord,
)
from app.schemas.temporal import ResponsibilityChange
from app.services.document_store import DocumentStore
from app.services.investigation_store import InvestigationStore
from app.temporal.clock import utc_now_iso
from app.temporal.reasoning_service import TemporalReasoningService

logger = get_logger(__name__)


class GraphRAGEngine:
    """Modular Temporal GraphRAG retrieval and grounded answer generation engine."""

    def __init__(
        self,
        repository: GraphRepository,
        reasoning_service: TemporalReasoningService,
        document_store: DocumentStore,
        investigation_store: InvestigationStore,
        settings: Settings,
    ) -> None:
        self._repository = repository
        self._reasoning = reasoning_service
        self._document_store = document_store
        self._investigation_store = investigation_store
        self._settings = settings
        self._semantic = SemanticChunkRetriever(document_store)

    def _filename_map(self) -> Dict[str, str]:
        return {d.id: d.filename for d in self._document_store.list_documents()}

    def run_investigation(
        self,
        question: str,
        use_llm: bool = True,
        max_results: int = 25,
        include_semantic: bool = True,
    ) -> InvestigationRecord:
        """Execute the full GraphRAG pipeline and persist the investigation record."""
        inv_id = f"inv_{uuid.uuid4().hex[:12]}"
        created_at = utc_now_iso()

        # 1. Load bounded entity catalog for conservative entity identification
        catalog_raw = self._repository.list_entities(limit=200, offset=0)
        catalog = [EntityNode(**item) for item in catalog_raw.get("items", [])]

        # 2. Question Understanding & Temporal Intent Extraction
        understanding = analyze_question(question, catalog)

        if understanding.needs_clarification:
            record = InvestigationRecord(
                id=inv_id,
                question=question.strip(),
                created_at=created_at,
                status="clarification_needed",
                answer_mode="clarification",
                llm_provider="none",
                llm_model="none",
                answer=understanding.clarification_question
                or "Please clarify which entity or time range you want to investigate.",
                confidence=0.0,
                limitations=[
                    "Question is too ambiguous to run a deterministic temporal graph query."
                ],
                understanding=understanding,
                follow_up_questions=[
                    "Which employee, department, or project are you investigating?",
                    "Which date or month range (e.g., April to June 2026) should be checked?",
                ],
                retrieval_summary="Paused at question understanding due to ambiguity.",
            )
            return self._investigation_store.save(record)

        # 3. Parameterized Graph Retrieval + Temporal Reasoning
        rels_by_id: Dict[str, TemporalRelationship] = {}
        events_by_id: Dict[str, TimelineEvent] = {}
        changes: List[ResponsibilityChange] = []
        comparison_summaries: List[str] = []

        t_intent = understanding.temporal_intent
        entities = understanding.identified_entities

        def add_rels(raw_list: List[Dict[str, Any]]) -> None:
            for item in raw_list:
                rel = TemporalRelationship(**item)
                rels_by_id[rel.rel_id] = rel

        def add_events(raw_list: List[Dict[str, Any]]) -> None:
            for item in raw_list:
                evt = TimelineEvent(**item)
                events_by_id[evt.id] = evt

        if t_intent.mode == "comparison" and t_intent.compare_time_a and t_intent.compare_time_b:
            for ent in entities:
                if ent.entity_type == "Project":
                    # Retrieve project memberships at both timestamps & compare associated employees
                    roster_a = self._reasoning.get_project_membership(
                        ent.id, at_time=t_intent.compare_time_a
                    )
                    roster_b = self._reasoning.get_project_membership(
                        ent.id, at_time=t_intent.compare_time_b
                    )
                    add_rels(
                        self._repository.get_relationships_at_time(
                            ent.id, t_intent.compare_time_a
                        )
                    )
                    add_rels(
                        self._repository.get_relationships_at_time(
                            ent.id, t_intent.compare_time_b
                        )
                    )
                    member_ids = sorted(
                        {
                            *(m.employee_id for m in (roster_a.memberships if roster_a else [])),
                            *(m.employee_id for m in (roster_b.memberships if roster_b else [])),
                        }
                    )
                    for emp_id in member_ids[:5]:
                        cmp_res = self._reasoning.compare_periods(
                            emp_id, t_intent.compare_time_a, t_intent.compare_time_b
                        )
                        if cmp_res and cmp_res.has_supported_changes:
                            project_changes = [
                                c
                                for c in cmp_res.changes
                                if c.target_id == ent.id
                            ]
                            if project_changes:
                                changes.extend(project_changes)
                                comparison_summaries.append(cmp_res.summary)
                else:
                    cmp_res = self._reasoning.compare_periods(
                        ent.id, t_intent.compare_time_a, t_intent.compare_time_b
                    )
                    if cmp_res:
                        for r in cmp_res.snapshot_a.active_relationships:
                            rels_by_id[r.rel_id] = r
                        for r in cmp_res.snapshot_b.active_relationships:
                            rels_by_id[r.rel_id] = r
                        changes.extend(cmp_res.changes)
                        comparison_summaries.append(cmp_res.summary)

                add_events(
                    self._repository.get_timeline(
                        entity_id=ent.id,
                        start_date=t_intent.start_date,
                        end_date=t_intent.end_date,
                        limit=max_results,
                    )
                )

        elif t_intent.mode == "point_in_time" and t_intent.target_time:
            for ent in entities:
                add_rels(
                    self._repository.get_relationships_at_time(
                        ent.id, t_intent.target_time
                    )
                )
                if t_intent.start_date and t_intent.end_date:
                    add_events(
                        self._repository.get_timeline(
                            entity_id=ent.id,
                            start_date=t_intent.start_date,
                            end_date=t_intent.end_date,
                            limit=max_results,
                        )
                    )

        elif t_intent.mode == "recorded_time":
            for ent in entities:
                add_rels(
                    self._repository.get_facts_recorded_in_range(
                        entity_id=ent.id,
                        recorded_start=t_intent.start_date,
                        recorded_end=t_intent.end_date,
                    )
                )

        elif t_intent.mode == "time_range":
            if entities:
                for ent in entities:
                    add_rels(
                        self._repository.get_relationships_in_range(
                            entity_id=ent.id,
                            start_date=t_intent.start_date,
                            end_date=t_intent.end_date,
                        )
                    )
                    add_events(
                        self._repository.get_timeline(
                            entity_id=ent.id,
                            start_date=t_intent.start_date,
                            end_date=t_intent.end_date,
                            limit=max_results,
                        )
                    )
            else:
                add_events(
                    self._repository.get_timeline(
                        entity_id=None,
                        start_date=t_intent.start_date,
                        end_date=t_intent.end_date,
                        limit=max_results,
                    )
                )
        else:
            for ent in entities:
                detail = self._repository.get_entity_with_history(ent.id)
                if detail:
                    add_rels(detail.get("relationships", []))
                add_events(
                    self._repository.get_timeline(
                        entity_id=ent.id,
                        limit=max_results,
                    )
                )

        relevant_rels = list(rels_by_id.values())[:max_results]
        relevant_events = sorted(
            events_by_id.values(), key=lambda e: e.event_time
        )[:max_results]

        # 4. Evidence Construction + Optional Semantic Retrieval
        filename_lookup = self._filename_map()
        evidence_items: List[EvidenceItem] = []

        for rel in relevant_rels:
            doc_id = rel.source_document
            evidence_items.append(
                EvidenceItem(
                    evidence_id=rel.rel_id,
                    kind="relationship",
                    title=f"{rel.source_name} [{rel.rel_type}] {rel.target_name}",
                    source_document=doc_id,
                    document_filename=filename_lookup.get(doc_id or "", None),
                    evidence_passage=rel.evidence_passage
                    or f"{rel.source_name} {rel.rel_type} {rel.target_name} ({rel.role or 'no role'})",
                    valid_from=rel.valid_from,
                    valid_to=rel.valid_to,
                    event_time=rel.event_time,
                    recorded_at=rel.recorded_at,
                    confidence=rel.confidence,
                )
            )

        for evt in relevant_events:
            doc_id = evt.source_document
            evidence_items.append(
                EvidenceItem(
                    evidence_id=evt.id,
                    kind="event",
                    title=evt.title,
                    source_document=doc_id,
                    document_filename=filename_lookup.get(doc_id or "", None),
                    evidence_passage=evt.evidence_passage or evt.description or evt.title,
                    event_time=evt.event_time,
                    recorded_at=evt.recorded_at,
                    confidence=evt.confidence,
                )
            )

        if include_semantic:
            semantic_hits = self._semantic.search(question, top_k=3)
            evidence_items.extend(semantic_hits)

        source_docs = sorted(
            {item.source_document for item in evidence_items if item.source_document}
        )

        # 5. Insufficient Evidence Check
        if not evidence_items:
            record = InvestigationRecord(
                id=inv_id,
                question=question.strip(),
                created_at=created_at,
                status="insufficient_evidence",
                answer_mode="insufficient_evidence",
                llm_provider="none",
                llm_model="none",
                answer=(
                    "Insufficient evidence found in the Temporal Knowledge Graph for this query. "
                    "No matching relationships, chronological events, or document passages were retrieved."
                ),
                confidence=0.0,
                limitations=[
                    "No graph facts or document chunks matched the identified entities and temporal constraints."
                ],
                understanding=understanding,
                relevant_relationships=[],
                relevant_events=[],
                changes_detected=changes,
                evidence=[],
                source_documents=[],
                follow_up_questions=[
                    "Try broadening the date range or verifying the entity name in Entities.",
                    "Upload or seed enterprise documents containing records for this period.",
                ],
                retrieval_summary=(
                    f"Analyzed intent={understanding.intent_type}, entities={[e.id for e in entities]}, "
                    f"mode={t_intent.mode}; retrieved 0 evidence items."
                ),
            )
            return self._investigation_store.save(record)

        # 6. Context Construction & Grounded Answer Generation
        context: Dict[str, Any] = {
            "entities": [e.model_dump() for e in entities],
            "temporal_intent": t_intent.model_dump(),
            "comparison_summary": " ".join(comparison_summaries),
            "changes": [c.model_dump() for c in changes],
            "relationships": [r.model_dump() for r in relevant_rels],
            "events": [e.model_dump() for e in relevant_events],
            "evidence": [ev.model_dump() for ev in evidence_items],
        }

        provider = build_llm_provider(self._settings, prefer_llm=use_llm)
        answer_mode: AnswerMode = (
            "deterministic_grounded"
            if isinstance(provider, DeterministicGroundedProvider)
            else "llm"
        )
        extra_limitations: List[str] = []

        try:
            llm_result = provider.generate_grounded_answer(question, context)
        except LLMProviderError as exc:
            logger.warning("LLM provider failed; using deterministic grounded fallback: %s", exc)
            fallback = DeterministicGroundedProvider()
            llm_result = fallback.generate_grounded_answer(question, context)
            provider = fallback
            answer_mode = "deterministic_grounded"
            extra_limitations.append(
                f"Configured LLM provider unavailable ({exc}); fell back to deterministic grounded synthesis."
            )

        valid_evidence_ids = {item.evidence_id for item in evidence_items}
        verified_citations = [
            cid for cid in llm_result.cited_evidence_ids if cid in valid_evidence_ids
        ]
        if len(verified_citations) < len(llm_result.cited_evidence_ids):
            extra_limitations.append(
                "Removed unverified citation IDs not present in retrieved evidence."
            )

        retrieval_summary = (
            f"intent={understanding.intent_type}; entities={[e.id for e in entities]}; "
            f"temporal_mode={t_intent.mode}; retrieved {len(relevant_rels)} relationship(s), "
            f"{len(relevant_events)} event(s), {len(evidence_items)} evidence item(s) across "
            f"{len(source_docs)} document(s)."
        )

        record = InvestigationRecord(
            id=inv_id,
            question=question.strip(),
            created_at=created_at,
            status="completed",
            answer_mode=answer_mode,
            llm_provider=provider.provider_name,
            llm_model=provider.model_name,
            answer=llm_result.answer,
            confidence=llm_result.confidence,
            limitations=[*extra_limitations, *llm_result.limitations],
            understanding=understanding,
            relevant_relationships=relevant_rels,
            relevant_events=relevant_events,
            changes_detected=changes,
            evidence=evidence_items,
            source_documents=source_docs,
            follow_up_questions=llm_result.follow_up_questions,
            retrieval_summary=retrieval_summary,
        )
        return self._investigation_store.save(record)
