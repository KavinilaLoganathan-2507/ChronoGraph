import re
from dataclasses import dataclass
from typing import List


@dataclass
class TextChunk:
    """Deterministic text chunk retaining provenance offsets."""

    chunk_id: str
    index: int
    text: str
    char_start: int
    char_end: int


_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean_text(raw_text: str) -> str:
    """Normalize line endings, strip control characters, and collapse extra whitespace."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_CHARS_RE.sub("", text)
    cleaned_lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    joined = "\n".join(cleaned_lines)
    joined = _MULTI_NEWLINE_RE.sub("\n\n", joined)
    return joined.strip()


def chunk_text(
    text: str,
    doc_id: str,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> List[TextChunk]:
    """Split cleaned text into overlapping chunks without breaking lines unnecessarily."""
    if not text:
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    chunks: List[TextChunk] = []
    start = 0
    length = len(text)
    index = 0

    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            newline_pos = text.rfind("\n", start + chunk_size // 2, end)
            period_pos = text.rfind(". ", start + chunk_size // 2, end)
            split_at = max(newline_pos, period_pos + 1 if period_pos != -1 else -1)
            if split_at > start:
                end = split_at

        chunk_str = text[start:end].strip()
        if chunk_str:
            chunks.append(
                TextChunk(
                    chunk_id=f"{doc_id}_chunk_{index:04d}",
                    index=index,
                    text=chunk_str,
                    char_start=start,
                    char_end=end,
                )
            )
            index += 1

        if end >= length:
            break
        start = max(end - overlap, start + 1)

    return chunks
