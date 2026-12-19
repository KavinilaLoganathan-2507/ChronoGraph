import calendar
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from app.extraction.temporal_normalizer import MONTH_MAP
from app.graph.schema import normalize_entity_name
from app.schemas.graph import EntityNode
from app.schemas.investigation import QuestionUnderstanding, TemporalIntent
from app.temporal.clock import parse_utc_datetime

_ISO_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2})?Z?)?)\b")
_MONTH_EXPR_RE = re.compile(
    r"\b(January|Jan|February|Feb|March|Mar|April|Apr|May|June|Jun|July|Jul|August|Aug|September|Sept|Sep|October|Oct|November|Nov|December|Dec)(?:\s+(\d{1,2}),?)?(?:\s+(\d{4}))?\b",
    re.IGNORECASE,
)

_COMPARISON_KEYWORDS = (
    "compare",
    "change",
    "changed",
    "changes",
    "difference",
    "differ",
    "evolution",
    "evolve",
    "transition",
    "vs",
    "versus",
    "before and after",
)
_RANGE_CONNECTORS = ("between", "from", "through", "until", "during")
_RECORDED_KEYWORDS = ("recorded", "uploaded", "ingested", "learned", "stored")
_PROVENANCE_KEYWORDS = ("document", "documents", "source", "sources", "evidence", "support")
_MEMBERSHIP_KEYWORDS = ("assigned", "member", "managed", "manages", "lead", "who worked", "associated")


def _month_midpoint_iso(year: int, month: int) -> str:
    return datetime(year, month, 15, 0, 0, 0, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def _month_start_iso(year: int, month: int) -> str:
    return datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def _month_end_iso(year: int, month: int) -> str:
    last_day = calendar.monthrange(year, month)[1]
    return datetime(year, month, last_day, 23, 59, 59, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def _entity_aliases(entity: EntityNode) -> List[str]:
    """Generate conservative aliases for an entity (e.g. 'Employee A (Aarav Mehta)' -> ['employee a (aarav mehta)', 'employee a', 'aarav mehta'])."""
    norm = normalize_entity_name(entity.name)
    aliases = [norm]
    if "(" in norm and ")" in norm:
        prefix = norm.split("(", 1)[0].strip()
        inside = norm.split("(", 1)[1].split(")", 1)[0].strip()
        if len(prefix) >= 3:
            aliases.append(prefix)
        if len(inside) >= 3:
            aliases.append(inside)
    if norm.endswith(" department"):
        short = norm[: -len(" department")].strip()
        if len(short) >= 4:
            aliases.append(short)
    return list(dict.fromkeys(aliases))


def identify_entities(question: str, catalog: List[EntityNode]) -> List[EntityNode]:
    """Match entities from the graph catalog mentioned in the user's question."""
    q_norm = normalize_entity_name(question)
    matched: Dict[str, EntityNode] = {}

    for entity in catalog:
        # Match by explicit entity ID if mentioned
        if re.search(rf"\b{re.escape(entity.id.lower())}\b", q_norm):
            matched[entity.id] = entity
            continue

        for alias in _entity_aliases(entity):
            if len(alias) < 3:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", q_norm):
                matched[entity.id] = entity
                break

    return list(matched.values())


def extract_temporal_intent(question: str, default_year: int = 2026) -> TemporalIntent:
    """Extract point-in-time, comparison, range, or recorded_at temporal intent."""
    q_lower = question.lower()
    extracted: List[str] = []

    # 1. Explicit ISO dates
    iso_dates: List[str] = []
    for m in _ISO_DATE_RE.finditer(question):
        expr = m.group(1)
        extracted.append(expr)
        iso_dates.append(parse_utc_datetime(expr).isoformat().replace("+00:00", "Z"))

    # 2. Month expressions (excluding false positives like 'may' when used as modal verb without context)
    month_hits: List[Tuple[int, Optional[int], int, str]] = []
    for m in _MONTH_EXPR_RE.finditer(question):
        word = m.group(1).lower()
        # Avoid interpreting lowercase modal "may" unless preceded by preposition or followed by year/day
        if word == "may" and not m.group(2) and not m.group(3):
            prefix = question[max(0, m.start() - 10) : m.start()].lower()
            if not re.search(r"\b(in|of|by|from|since|on|to|and|between|during)\s+$", prefix):
                continue
        month_num = MONTH_MAP[word]
        day_num = int(m.group(2)) if m.group(2) else None
        year_num = int(m.group(3)) if m.group(3) else default_year
        extracted.append(m.group(0))
        month_hits.append((month_num, day_num, year_num, m.group(0)))

    is_recorded = any(kw in q_lower for kw in _RECORDED_KEYWORDS)
    is_comparison = any(kw in q_lower for kw in _COMPARISON_KEYWORDS)
    is_range = any(
        re.search(rf"\b{kw}\b", q_lower) for kw in _RANGE_CONNECTORS
    )

    if is_recorded:
        if len(iso_dates) >= 2:
            return TemporalIntent(
                mode="recorded_time",
                start_date=iso_dates[0],
                end_date=iso_dates[1],
                extracted_expressions=extracted,
            )
        if len(month_hits) >= 2:
            m1, _, y1, _ = month_hits[0]
            m2, _, y2, _ = month_hits[1]
            return TemporalIntent(
                mode="recorded_time",
                start_date=_month_start_iso(y1, m1),
                end_date=_month_end_iso(y2, m2),
                extracted_expressions=extracted,
            )
        if len(month_hits) == 1:
            m1, d1, y1, _ = month_hits[0]
            if d1:
                iso = datetime(y1, m1, d1, 0, 0, 0, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
                return TemporalIntent(
                    mode="recorded_time",
                    start_date=iso,
                    end_date=iso.replace("T00:00:00Z", "T23:59:59Z"),
                    extracted_expressions=extracted,
                )
            return TemporalIntent(
                mode="recorded_time",
                start_date=_month_start_iso(y1, m1),
                end_date=_month_end_iso(y1, m1),
                extracted_expressions=extracted,
            )

    if len(iso_dates) >= 2:
        if is_comparison and not ("between" in q_lower and "event" in q_lower):
            return TemporalIntent(
                mode="comparison",
                compare_time_a=iso_dates[0],
                compare_time_b=iso_dates[1],
                start_date=iso_dates[0],
                end_date=iso_dates[1],
                extracted_expressions=extracted,
            )
        return TemporalIntent(
            mode="time_range",
            start_date=iso_dates[0],
            end_date=iso_dates[1],
            extracted_expressions=extracted,
        )

    if len(month_hits) >= 2:
        m1, d1, y1, _ = month_hits[0]
        m2, d2, y2, _ = month_hits[1]
        if is_comparison:
            t_a = (
                datetime(y1, m1, d1, 0, 0, 0, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
                if d1
                else _month_midpoint_iso(y1, m1)
            )
            t_b = (
                datetime(y2, m2, d2, 0, 0, 0, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
                if d2
                else _month_midpoint_iso(y2, m2)
            )
            return TemporalIntent(
                mode="comparison",
                compare_time_a=t_a,
                compare_time_b=t_b,
                start_date=_month_start_iso(y1, m1),
                end_date=_month_end_iso(y2, m2),
                extracted_expressions=extracted,
            )
        if is_range or len(month_hits) == 2:
            return TemporalIntent(
                mode="time_range",
                start_date=_month_start_iso(y1, m1),
                end_date=_month_end_iso(y2, m2),
                extracted_expressions=extracted,
            )

    if len(iso_dates) == 1:
        iso = iso_dates[0]
        day_prefix = iso[:10]
        return TemporalIntent(
            mode="point_in_time",
            target_time=iso,
            start_date=f"{day_prefix}T00:00:00Z",
            end_date=f"{day_prefix}T23:59:59Z",
            extracted_expressions=extracted,
        )

    if len(month_hits) == 1:
        m1, d1, y1, _ = month_hits[0]
        target = (
            datetime(y1, m1, d1, 0, 0, 0, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
            if d1
            else _month_midpoint_iso(y1, m1)
        )
        return TemporalIntent(
            mode="point_in_time",
            target_time=target,
            start_date=_month_start_iso(y1, m1),
            end_date=_month_end_iso(y1, m1),
            extracted_expressions=extracted,
        )

    return TemporalIntent(mode="all_history", extracted_expressions=[])


def analyze_question(question: str, catalog: List[EntityNode]) -> QuestionUnderstanding:
    """Parse question intent, entities, temporal constraints, and ambiguity."""
    cleaned = question.strip()
    entities = identify_entities(cleaned, catalog)
    temporal = extract_temporal_intent(cleaned)
    q_lower = cleaned.lower()

    # Detect underspecified / ambiguous queries (no entity and no explicit date/time scope, or dangling pronoun without entity)
    has_dangling_pronoun = bool(re.search(r"\b(he|she|they|them|their|it)\b", q_lower)) and not entities
    if (not entities and temporal.mode == "all_history") or (has_dangling_pronoun and len(cleaned.split()) <= 8):
        return QuestionUnderstanding(
            question=cleaned,
            intent_type="ambiguous",
            identified_entities=entities,
            temporal_intent=temporal,
            needs_clarification=True,
            clarification_question=(
                "Your question does not specify an entity (employee, project, or department) "
                "or a time period. Which person, project, or date range would you like to investigate?"
            ),
        )

    if temporal.mode == "comparison":
        intent_type = "comparison"
    elif any(kw in q_lower for kw in _PROVENANCE_KEYWORDS):
        intent_type = "provenance"
    elif "event" in q_lower or temporal.mode == "time_range":
        intent_type = "timeline_events"
    elif any(kw in q_lower for kw in _MEMBERSHIP_KEYWORDS):
        intent_type = "membership"
    elif temporal.mode == "point_in_time":
        intent_type = "state_at_time"
    else:
        intent_type = "change_history"

    return QuestionUnderstanding(
        question=cleaned,
        intent_type=intent_type,
        identified_entities=entities,
        temporal_intent=temporal,
        needs_clarification=False,
        clarification_question=None,
    )
