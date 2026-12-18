from pathlib import Path

import pymupdf
import pytest

from app.ingestion.cleaner import chunk_text, clean_text
from app.ingestion.parsers import DocumentParseError, parse_document


def test_parse_txt_and_chunk(tmp_path: Path) -> None:
    file_path = tmp_path / "memo.txt"
    file_path.write_text(
        "In January 2026, Employee A worked in Finance Department.\r\n\r\n\r\n"
        "In March 2026, Employee A transferred to IT Department.\x00",
        encoding="utf-8",
    )
    parsed = parse_document(file_path, "txt")
    assert parsed.doc_type == "txt"
    cleaned = clean_text(parsed.raw_text)
    assert "\x00" not in cleaned
    assert "\r" not in cleaned
    chunks = chunk_text(cleaned, doc_id="doc_test", chunk_size=60, overlap=10)
    assert len(chunks) >= 2
    assert chunks[0].chunk_id == "doc_test_chunk_0000"


def test_parse_csv_with_pandas(tmp_path: Path) -> None:
    csv_path = tmp_path / "transfers.csv"
    csv_path.write_text(
        "employee,department,rel_type,valid_from,role\n"
        "Employee A,Finance Department,WORKS_IN,2026-01-10,Financial Analyst\n",
        encoding="utf-8",
    )
    parsed = parse_document(csv_path, "csv")
    assert parsed.row_count == 1
    assert parsed.structured_records[0]["employee"] == "Employee A"
    assert "Finance Department" in parsed.raw_text


def test_parse_json_and_invalid_json(tmp_path: Path) -> None:
    good_json = tmp_path / "records.json"
    good_json.write_text('[{"employee": "Employee A", "project": "Project Alpha"}]', encoding="utf-8")
    parsed = parse_document(good_json, "json")
    assert parsed.row_count == 1

    bad_json = tmp_path / "broken.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(DocumentParseError):
        parse_document(bad_json, "json")


def test_parse_pdf_with_pymupdf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "audit.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "On 2026-04-05, Employee A joined Project Alpha as Contributor.")
    doc.save(str(pdf_path))
    doc.close()

    parsed = parse_document(pdf_path, "pdf")
    assert parsed.doc_type == "pdf"
    assert parsed.page_count == 1
    assert "Project Alpha" in parsed.raw_text
