"""Deterministic calendar scheduling utilities for the JuryKit examples."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, Tuple


@dataclass(frozen=True)
class CalendarEvent:
    """Structured representation of a meeting outcome."""

    event_id: str
    topic: str
    participants: Tuple[str, ...]
    scheduled_for: datetime


def _make_event_id(topic: str, participants: Iterable[str], when: datetime) -> str:
    slug = topic.lower().replace(" ", "-")
    attendees = "-".join(sorted(name.split("@")[0] for name in participants))
    timestamp = when.strftime("%Y%m%dT%H%M")
    return f"evt-{slug}-{attendees}-{timestamp}"


def schedule_meeting(topic: str, participants: Iterable[str], *, hour_offset: int = 1) -> CalendarEvent:
    """Return a deterministic meeting scheduled relative to "now".

    The `hour_offset` exists so tests can create distinct events while keeping
    the base timestamp fixed to 2024-03-01.
    """

    base_time = datetime(2024, 3, 1, 15, 0, tzinfo=timezone.utc)
    scheduled_for = base_time.replace(hour=base_time.hour + hour_offset)
    participant_tuple = tuple(sorted(participants))
    event_id = _make_event_id(topic, participant_tuple, scheduled_for)
    return CalendarEvent(
        event_id=event_id,
        topic=topic,
        participants=participant_tuple,
        scheduled_for=scheduled_for,
    )
