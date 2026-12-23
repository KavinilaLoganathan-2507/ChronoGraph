from pathlib import Path

from app.extraction.deterministic_extractor import (
    extract_from_structured_records,
    extract_from_text_chunks,
)
from app.extraction.entity_resolver import ConservativeEntityResolver
from app.extraction.validator import validate_and_resolve_bundle
from app.ingestion.cleaner import chunk_text, clean_text
from app.ingestion.parsers import parse_document

DEMO_UPLOADS_DIR = (
    Path(__file__).resolve().parents[2] / "data" / "sample" / "demo_uploads"
)


def test_demo_csv_upload_parses_and_extracts() -> None:
    csv_path = DEMO_UPLOADS_DIR / "hr_transfers_synthetic.csv"
    parsed = parse_document(csv_path, "csv")
    assert parsed.row_count == 4

    bundle = extract_from_structured_records(parsed.structured_records, doc_id="demo_csv")
    entities, rels, events, _conflicts = validate_and_resolve_bundle(
        bundle, ConservativeEntityResolver()
    )
    assert len(entities) >= 5
    assert len(rels) == 4
    assert len(events) == 4
    # Confirm Finance -> IT transition closed earlier valid_to
    emp_a_fin = next(
        r
        for r in rels
        if r.source_name == "Employee A (Aarav Mehta)"
        and r.target_name == "Finance Department"
    )
    assert emp_a_fin.valid_to == "2026-03-01T00:00:00Z"


def test_demo_txt_upload_parses_and_extracts() -> None:
    txt_path = DEMO_UPLOADS_DIR / "project_alpha_memo_synthetic.txt"
    parsed = parse_document(txt_path, "txt")
    chunks = chunk_text(clean_text(parsed.raw_text), doc_id="demo_txt")
    bundle = extract_from_text_chunks(chunks, doc_id="demo_txt")
    entities, rels, events, _conflicts = validate_and_resolve_bundle(
        bundle, ConservativeEntityResolver()
    )
    assert any(e.name == "Project Alpha" for e in entities)
    assert any(r.rel_type == "MANAGES" and r.role == "Project Lead" for r in rels)
    assert len(events) == 3


def test_demo_json_upload_parses_and_extracts() -> None:
    json_path = DEMO_UPLOADS_DIR / "iam_audit_synthetic.json"
    parsed = parse_document(json_path, "json")
    assert parsed.row_count == 2
    bundle = extract_from_structured_records(parsed.structured_records, doc_id="demo_json")
    entities, rels, events, _conflicts = validate_and_resolve_bundle(
        bundle, ConservativeEntityResolver()
    )
    assert len(entities) == 4
    assert all(r.rel_type == "CONNECTED_TO" for r in rels)
    assert len(events) == 2
