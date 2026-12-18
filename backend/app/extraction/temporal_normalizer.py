import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from app.temporal.clock import parse_utc_datetime

MONTH_MAP = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

_ISO_DATETIME_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?)\b"
)
_MONTH_DAY_YEAR_RE = re.compile(
    r"\b(January|Jan|February|Feb|March|Mar|April|Apr|May|June|Jun|July|Jul|August|Aug|September|Sept|Sep|October|Oct|November|Nov|December|Dec)\s+(\d{1,2}),?\s+(\d{4})\b",
    re.IGNORECASE,
)
_DAY_MONTH_YEAR_RE = re.compile(
    r"\b(\d{1,2})\s+(January|Jan|February|Feb|March|Mar|April|Apr|May|June|Jun|July|Jul|August|Aug|September|Sept|Sep|October|Oct|November|Nov|December|Dec),?\s+(\d{4})\b",
    re.IGNORECASE,
)
_MONTH_YEAR_RE = re.compile(
    r"\b(January|Jan|February|Feb|March|Mar|April|Apr|May|June|Jun|July|Jul|August|Aug|September|Sept|Sep|October|Oct|November|Nov|December|Dec)\s+(\d{4})\b",
    re.IGNORECASE,
)
_MONTH_ONLY_RE = re.compile(
    r"\b(?:in|during|by|from|since|on)\s+(January|Jan|February|Feb|March|Mar|April|Apr|May|June|Jun|July|Jul|August|Aug|September|Sept|Sep|October|Oct|November|Nov|December|Dec)\b",
    re.IGNORECASE,
)


@dataclass
class NormalizedTimestamp:
    """Result of parsing or extracting an event/validity timestamp in UTC."""

    utc_iso: Optional[str]
    precision: str  # exact | day | month | missing
    source_expression: Optional[str] = None
    is_missing: bool = False


def normalize_timestamp(
    value: Optional[str], default_year: int = 2026
) -> NormalizedTimestamp:
    """Normalize an explicit timestamp string or natural-language date into UTC ISO 8601.

    Never substitutes processing time (recorded_at) when a timestamp is missing.
    """
    if not value or not value.strip():
        return NormalizedTimestamp(utc_iso=None, precision="missing", is_missing=True)

    text = value.strip()

    # 1. Explicit ISO date / datetime
    iso_match = _ISO_DATETIME_RE.search(text)
    if iso_match:
        expr = iso_match.group(1).replace(" ", "T")
        try:
            dt = parse_utc_datetime(expr)
            precision = "exact" if "T" in expr else "day"
            return NormalizedTimestamp(
                utc_iso=dt.isoformat().replace("+00:00", "Z"),
                precision=precision,
                source_expression=iso_match.group(1),
                is_missing=False,
            )
        except ValueError:
            pass

    # 2. Month Day, Year (e.g., April 5, 2026)
    mdy = _MONTH_DAY_YEAR_RE.search(text)
    if mdy:
        month = MONTH_MAP[mdy.group(1).lower()]
        day = int(mdy.group(2))
        year = int(mdy.group(3))
        dt = datetime(year, month, day, 0, 0, 0, tzinfo=timezone.utc)
        return NormalizedTimestamp(
            utc_iso=dt.isoformat().replace("+00:00", "Z"),
            precision="day",
            source_expression=mdy.group(0),
            is_missing=False,
        )

    # 3. Day Month Year (e.g., 15 Jan 2026)
    dmy = _DAY_MONTH_YEAR_RE.search(text)
    if dmy:
        day = int(dmy.group(1))
        month = MONTH_MAP[dmy.group(2).lower()]
        year = int(dmy.group(3))
        dt = datetime(year, month, day, 0, 0, 0, tzinfo=timezone.utc)
        return NormalizedTimestamp(
            utc_iso=dt.isoformat().replace("+00:00", "Z"),
            precision="day",
            source_expression=dmy.group(0),
            is_missing=False,
        )

    # 4. Month Year (e.g., March 2026)
    my = _MONTH_YEAR_RE.search(text)
    if my:
        month = MONTH_MAP[my.group(1).lower()]
        year = int(my.group(2))
        dt = datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        return NormalizedTimestamp(
            utc_iso=dt.isoformat().replace("+00:00", "Z"),
            precision="month",
            source_expression=my.group(0),
            is_missing=False,
        )

    # 5. Month only with temporal preposition (e.g., "In January ...")
    mo = _MONTH_ONLY_RE.search(text)
    if mo:
        month = MONTH_MAP[mo.group(1).lower()]
        dt = datetime(default_year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        return NormalizedTimestamp(
            utc_iso=dt.isoformat().replace("+00:00", "Z"),
            precision="month",
            source_expression=mo.group(1),
            is_missing=False,
        )

    return NormalizedTimestamp(utc_iso=None, precision="missing", is_missing=True)
