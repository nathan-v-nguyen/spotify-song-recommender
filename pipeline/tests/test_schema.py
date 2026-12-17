"""Tests for the event schema: what it accepts and what it must reject."""

from typing import Any

import pytest
from pydantic import ValidationError

from pipeline.events.schema import event_adapter

PROPERTIES: dict[str, dict[str, Any]] = {
    "session_started": {},
    "search_submitted": {"search_type": "mood"},
    "recommendations_served": {"log_id": 7, "search_type": "mood", "spotify_ids": ["a", "b"]},
    "track_opened": {"log_id": 7, "spotify_id": "a", "position": 1},
    "feedback_submitted": {"log_id": 7, "spotify_id": "a", "rating": 1},
}


def make_event(event_type: str, properties: dict[str, Any] | None = None, **envelope: Any) -> dict[str, Any]:
    """Return a valid raw event, with any given parts replaced."""
    return {
        "event_id": "6f1c1f0e-0f0a-4c57-9d0b-0a4a1f6f0001",
        "event_type": event_type,
        "schema_version": 1,
        "anonymous_id": "6f1c1f0e-0f0a-4c57-9d0b-0a4a1f6f0002",
        "session_id": "6f1c1f0e-0f0a-4c57-9d0b-0a4a1f6f0003",
        "event_time": "2026-12-14T23:58:00Z",
        "received_time": "2026-12-15T00:03:00Z",
        "source": "simulator",
        "variant": "A",
        "properties": PROPERTIES[event_type] if properties is None else properties,
        **envelope,
    }


@pytest.mark.parametrize("event_type", PROPERTIES)
def test_valid_event_survives_json_round_trip(event_type: str) -> None:
    """Writing an event to JSON and reading it back changes nothing."""
    event = event_adapter.validate_python(make_event(event_type))
    assert event_adapter.validate_json(event_adapter.dump_json(event)) == event


@pytest.mark.parametrize(
    "raw",
    [
        make_event("track_opened", {"log_id": 7, "spotify_id": "a", "position": 0}),
        make_event("track_opened", {"spotify_id": "a", "position": 1}),
        make_event("feedback_submitted", {"log_id": 7, "spotify_id": "a", "rating": 5}),
        make_event("session_started", event_time="2026-12-14T23:58:00"),
        make_event("session_started", schema_version=2),
        make_event("page_viewed", {}),
    ],
    ids=["position-zero", "no-log-id", "bad-rating", "no-timezone", "unknown-version", "unknown-type"],
)
def test_invalid_event_is_rejected(raw: dict[str, Any]) -> None:
    """Malformed events fail validation."""
    with pytest.raises(ValidationError):
        event_adapter.validate_python(raw)


def test_mood_text_is_rejected_and_not_echoed() -> None:
    """Mood text can't enter an event, and the error doesn't repeat it."""
    raw = make_event("search_submitted", {"search_type": "mood", "mood_string": "private words"})
    with pytest.raises(ValidationError) as error:
        event_adapter.validate_python(raw)
    assert "private words" not in str(error.value)
