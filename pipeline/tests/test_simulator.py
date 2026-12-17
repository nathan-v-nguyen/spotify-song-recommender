"""Tests for the simulator: repeatable output, and only the mistakes we planted."""

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pipeline.events.schema import Event, event_adapter
from pipeline.simulator.behavior import SESSION_GAP
from pipeline.simulator.run import build_answer_key, simulate, write_events

START = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def events() -> list[Event]:
    """Return one small simulated week."""
    return simulate(seed=1, users=80, start=START, days=7)


def read_files(folder: Path) -> dict[str, bytes]:
    """Return every file under a folder as relative path to contents."""
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*.jsonl")}


def test_same_seed_gives_identical_files(events: list[Event], tmp_path: Path) -> None:
    """Rerunning with one seed, even over old files, changes nothing."""
    write_events(simulate(seed=2, users=20, start=START, days=9), tmp_path / "again")
    write_events(events, tmp_path / "first")
    write_events(simulate(seed=1, users=80, start=START, days=7), tmp_path / "again")
    assert read_files(tmp_path / "first") == read_files(tmp_path / "again")


def test_files_hold_every_event_under_its_arrival_date(events: list[Event], tmp_path: Path) -> None:
    """Every line validates and sits in the right folder, and no row is lost."""
    write_events(events, tmp_path)
    rows = 0
    for name, content in read_files(tmp_path).items():
        for line in content.splitlines():
            event = event_adapter.validate_json(line)
            assert name == f"received_date={event.received_time.date()}/events.jsonl"
            rows += 1
    assert rows == len(events) == build_answer_key(events)["rows_in_files"]


def test_duplicates_differ_only_in_received_time(events: list[Event]) -> None:
    """A repeated event is the same record received again."""
    first_seen: dict[str, Event] = {}
    repeats = 0
    for event in events:
        original = first_seen.setdefault(str(event.event_id), event)
        if original is not event:
            repeats += 1
            assert event.received_time > original.received_time
            assert event.model_copy(update={"received_time": original.received_time}) == original
    assert repeats == build_answer_key(events)["duplicate_rows"] > 0


def test_session_ids_follow_the_30_minute_rule(events: list[Event]) -> None:
    """Gaps stay within 30 minutes inside a session and exceed it between sessions."""
    by_user: dict[str, list[Event]] = defaultdict(list)
    for event in {e.event_id: e for e in events}.values():
        by_user[str(event.anonymous_id)].append(event)
    for user_events in by_user.values():
        user_events.sort(key=lambda event: event.event_time)
        for previous, current in zip(user_events, user_events[1:]):
            same_session = previous.session_id == current.session_id
            assert same_session == (current.event_time - previous.event_time <= SESSION_GAP)
