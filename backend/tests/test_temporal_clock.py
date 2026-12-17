from datetime import datetime, timezone

from app.temporal.clock import parse_utc_datetime, to_utc_iso


def test_parse_utc_date_only_assumes_midnight_utc() -> None:
    dt = parse_utc_datetime("2026-04-15")
    assert dt == datetime(2026, 4, 15, 0, 0, 0, tzinfo=timezone.utc)


def test_parse_utc_converts_offset_to_utc() -> None:
    dt = parse_utc_datetime("2026-06-01T15:30:00+05:30")
    assert dt == datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)


def test_to_utc_iso_handles_z_and_none() -> None:
    assert to_utc_iso(None) is None
    assert to_utc_iso("2026-03-01T09:00:00Z") == "2026-03-01T09:00:00Z"
    assert to_utc_iso(datetime(2026, 1, 10, 9, 0, tzinfo=timezone.utc)) == "2026-01-10T09:00:00Z"
