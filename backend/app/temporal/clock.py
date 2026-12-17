from datetime import datetime, timezone
from typing import Any, Optional


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Return the current UTC timestamp formatted as ISO 8601 with trailing Z."""
    return utc_now().isoformat().replace("+00:00", "Z")


def parse_utc_datetime(value: str | datetime) -> datetime:
    """Parse an ISO 8601 string or datetime into a timezone-aware UTC datetime.

    Naive datetimes and date-only strings (YYYY-MM-DD) are assumed to be UTC.
    """
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    cleaned = value.strip()
    if len(cleaned) == 10 and cleaned[4] == "-" and cleaned[7] == "-":
        cleaned = f"{cleaned}T00:00:00+00:00"
    elif cleaned.endswith("Z"):
        cleaned = f"{cleaned[:-1]}+00:00"

    parsed = datetime.fromisoformat(cleaned)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def to_utc_iso(value: Any) -> Optional[str]:
    """Convert Neo4j DateTime, Python datetime, or ISO string to UTC ISO 8601 string."""
    if value is None:
        return None
    if hasattr(value, "to_native"):
        value = value.to_native()
    if isinstance(value, datetime):
        dt = parse_utc_datetime(value)
        return dt.isoformat().replace("+00:00", "Z")
    if isinstance(value, str):
        dt = parse_utc_datetime(value)
        return dt.isoformat().replace("+00:00", "Z")
    return str(value)
