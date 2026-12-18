from app.extraction.deterministic_extractor import (
    extract_from_structured_records,
    extract_from_text_chunks,
)
from app.extraction.entity_resolver import ConservativeEntityResolver
from app.extraction.schemas import ExtractedEntity
from app.extraction.temporal_normalizer import normalize_timestamp
from app.extraction.validator import validate_and_resolve_bundle
from app.ingestion.cleaner import TextChunk


def test_temporal_normalizer_formats_and_missing_timestamp() -> None:
    iso_res = normalize_timestamp("2026-04-05")
    assert iso_res.utc_iso == "2026-04-05T00:00:00Z"
    assert iso_res.is_missing is False

    mdy_res = normalize_timestamp("April 5, 2026: joined Project Alpha")
    assert mdy_res.utc_iso == "2026-04-05T00:00:00Z"

    month_res = normalize_timestamp("In March 2026, transferred to IT Department.")
    assert month_res.utc_iso == "2026-03-01T00:00:00Z"
    assert month_res.precision == "month"

    missing_res = normalize_timestamp("Employee A updated project notes.")
    assert missing_res.utc_iso is None
    assert missing_res.is_missing is True


def test_conservative_entity_resolver_avoids_case_duplicates() -> None:
    resolver = ConservativeEntityResolver()
    e1 = resolver.resolve(
        ExtractedEntity(
            name="  Finance   Department ",
            entity_type="Department",
            source_document="doc_1",
        )
    )
    e2 = resolver.resolve(
        ExtractedEntity(
            name="finance",
            entity_type="Department",
            source_document="doc_2",
        )
    )
    assert e1.id == e2.id


def test_text_extraction_and_validation_closes_superseded_department() -> None:
    text = (
        "In January 2026, Employee A worked in Finance Department as Financial Analyst.\n"
        "On 2026-03-01, Employee A transferred from Finance Department to IT Department as Systems Specialist.\n"
        "On April 5, 2026, Employee A joined Project Alpha as Contributor.\n"
        "On June 1, 2026, Employee A became Project Lead of Project Alpha."
    )
    bundle = extract_from_text_chunks(
        [TextChunk(chunk_id="c0", index=0, text=text, char_start=0, char_end=len(text))],
        doc_id="doc_memo",
    )
    entities, rels, events, _conflicts = validate_and_resolve_bundle(
        bundle, ConservativeEntityResolver()
    )

    assert any(e.name == "Employee A" and e.entity_type == "Employee" for e in entities)
    works_in = [r for r in rels if r.rel_type == "WORKS_IN"]
    assert len(works_in) == 2
    finance_edge = next(r for r in works_in if r.target_name == "Finance Department")
    assert finance_edge.valid_from == "2026-01-01T00:00:00Z"
    assert finance_edge.valid_to == "2026-03-01T00:00:00Z"
    assert any(r.rel_type == "MANAGES" and r.target_name == "Project Alpha" for r in rels)
    assert len(events) == 4


def test_structured_extraction_flags_missing_timestamp() -> None:
    bundle = extract_from_structured_records(
        [{"employee": "Employee X", "project": "Project Beta", "role": "Reviewer"}],
        doc_id="doc_csv",
    )
    _entities, rels, _events, conflicts = validate_and_resolve_bundle(
        bundle, ConservativeEntityResolver()
    )
    assert rels[0].timestamp_missing is True
    assert any(c.conflict_type == "missing_timestamp" for c in conflicts)
