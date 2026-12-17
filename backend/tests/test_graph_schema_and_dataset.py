import json
from pathlib import Path

import pytest

from app.graph.schema import (
    normalize_entity_name,
    validate_entity_label,
    validate_relationship_type,
)
from app.services.seed_service import DEFAULT_DATASET_PATH, load_synthetic_dataset
from app.temporal.clock import parse_utc_datetime


def test_validate_entity_label_rejects_cypher_injection() -> None:
    assert validate_entity_label("Employee") == "Employee"
    with pytest.raises(ValueError):
        validate_entity_label("Employee) DETACH DELETE (n")


def test_validate_relationship_type_rejects_unknown_type() -> None:
    assert validate_relationship_type("WORKS_IN") == "WORKS_IN"
    with pytest.raises(ValueError):
        validate_relationship_type("DROP_ALL")


def test_normalize_entity_name_conservative_dedup() -> None:
    assert normalize_entity_name("  Project   Alpha ") == "project alpha"
    assert normalize_entity_name("PROJECT ALPHA") == "project alpha"


def test_synthetic_dataset_meets_requirements() -> None:
    dataset = load_synthetic_dataset(DEFAULT_DATASET_PATH)
    assert dataset["is_synthetic"] is True
    assert dataset["timezone_standard"] == "UTC"

    entities = dataset["entities"]
    employees = [e for e in entities if e["entity_type"] == "Employee"]
    departments = [e for e in entities if e["entity_type"] == "Department"]
    projects = [e for e in entities if e["entity_type"] == "Project"]

    assert len(employees) >= 10
    assert len(departments) >= 4
    assert len(projects) >= 3
    assert len(dataset["documents"]) >= 3
    assert len(dataset["events"]) >= 5

    # Verify Employee A historical progression (Jan Finance -> Mar IT -> Apr Alpha Contributor -> Jun Alpha Lead)
    emp_a_rels = [r for r in dataset["relationships"] if r["source_id"] == "emp_01"]
    assert any(r["target_id"] == "dept_finance" and r["rel_type"] == "WORKS_IN" and r["valid_to"] is not None for r in emp_a_rels)
    assert any(r["target_id"] == "dept_it" and r["rel_type"] == "WORKS_IN" and r["valid_to"] is None for r in emp_a_rels)
    assert any(r["target_id"] == "proj_alpha" and r["role"] == "Contributor" for r in emp_a_rels)
    assert any(r["target_id"] == "proj_alpha" and r["rel_type"] == "MANAGES" and r["role"] == "Project Lead" for r in emp_a_rels)

    # Verify all relationship and event timestamps parse cleanly as UTC
    for rel in dataset["relationships"]:
        if rel.get("valid_from"):
            parse_utc_datetime(rel["valid_from"])
        if rel.get("valid_to"):
            parse_utc_datetime(rel["valid_to"])
        parse_utc_datetime(rel["event_time"])
        parse_utc_datetime(rel["recorded_at"])

    for evt in dataset["events"]:
        parse_utc_datetime(evt["event_time"])
        parse_utc_datetime(evt["recorded_at"])


def test_sample_questions_file_present_and_synthetic() -> None:
    questions_path = Path(DEFAULT_DATASET_PATH).parent / "sample_questions.json"
    with questions_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    assert payload["is_synthetic"] is True
    assert len(payload["questions"]) >= 7
