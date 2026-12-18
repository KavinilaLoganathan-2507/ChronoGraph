import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List


class DocumentParseError(ValueError):
    """Raised when an uploaded document cannot be parsed."""


@dataclass
class ParsedDocument:
    """Normalized output produced by document format parsers."""

    doc_type: str
    raw_text: str
    structured_records: List[Dict[str, Any]] = field(default_factory=list)
    page_count: int = 1
    row_count: int = 0


def _decode_text_bytes(raw_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentParseError("Unable to decode text file using supported encodings.")


def parse_txt(file_path: Path) -> ParsedDocument:
    raw_text = _decode_text_bytes(file_path.read_bytes())
    lines = [line for line in raw_text.splitlines() if line.strip()]
    return ParsedDocument(
        doc_type="txt",
        raw_text=raw_text,
        page_count=1,
        row_count=len(lines),
    )


def parse_json(file_path: Path) -> ParsedDocument:
    text = _decode_text_bytes(file_path.read_bytes())
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DocumentParseError(f"Invalid JSON document: {exc}") from exc

    records: List[Dict[str, Any]] = []
    if isinstance(data, list):
        records = [item for item in data if isinstance(item, dict)]
    elif isinstance(data, dict):
        if isinstance(data.get("records"), list):
            records = [item for item in data["records"] if isinstance(item, dict)]
        elif isinstance(data.get("events"), list) or isinstance(data.get("relationships"), list):
            records = [data]
        else:
            records = [data]

    pretty_text = json.dumps(data, indent=2, ensure_ascii=False)
    return ParsedDocument(
        doc_type="json",
        raw_text=pretty_text,
        structured_records=records,
        page_count=1,
        row_count=len(records),
    )


def parse_csv(file_path: Path) -> ParsedDocument:
    import pandas as pd

    try:
        df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    except Exception as exc:
        raise DocumentParseError(f"Failed to parse CSV file: {exc}") from exc

    df.columns = [str(col).strip() for col in df.columns]
    records: List[Dict[str, Any]] = df.to_dict(orient="records")
    row_lines = []
    for idx, row in enumerate(records, start=1):
        pairs = ", ".join(f"{k}: {v}" for k, v in row.items() if str(v).strip() != "")
        row_lines.append(f"Row {idx}: {pairs}")

    return ParsedDocument(
        doc_type="csv",
        raw_text="\n".join(row_lines),
        structured_records=records,
        page_count=1,
        row_count=len(records),
    )


def parse_pdf(file_path: Path) -> ParsedDocument:
    import pymupdf

    try:
        doc = pymupdf.open(str(file_path))
    except Exception as exc:
        raise DocumentParseError(f"Failed to open PDF file: {exc}") from exc

    pages_text: List[str] = []
    try:
        for page in doc:
            pages_text.append(page.get_text("text"))
        page_count = len(doc)
    finally:
        doc.close()

    combined = "\n\n".join(text for text in pages_text if text.strip())
    return ParsedDocument(
        doc_type="pdf",
        raw_text=combined,
        page_count=page_count,
        row_count=len([line for line in combined.splitlines() if line.strip()]),
    )


def parse_document(file_path: Path, doc_type: str) -> ParsedDocument:
    """Dispatch document parsing by normalized file extension."""
    normalized = doc_type.lower().lstrip(".")
    if normalized == "txt":
        return parse_txt(file_path)
    if normalized == "json":
        return parse_json(file_path)
    if normalized == "csv":
        return parse_csv(file_path)
    if normalized == "pdf":
        return parse_pdf(file_path)
    raise DocumentParseError(f"Unsupported document format: '{doc_type}'.")
