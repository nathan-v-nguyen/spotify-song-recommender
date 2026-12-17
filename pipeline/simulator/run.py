"""Command line: simulate traffic and write it to files partitioned by arrival date."""

import argparse
import json
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pipeline.events.schema import Event, event_adapter
from pipeline.simulator.behavior import Simulation, simulate_user
from pipeline.simulator.delivery import deliver

ROOT = Path(__file__).resolve().parents[2]
TRACK_IDS_PATH = ROOT / "models" / "track_id_map.json"
DEFAULT_OUTPUT = ROOT / "pipeline" / "data"


def simulate(seed: int, users: int, start: datetime, days: int) -> list[Event]:
    """Return all events as received, in arrival order. The same inputs give the same events."""
    rng = random.Random(seed)
    sim = Simulation(rng, json.loads(TRACK_IDS_PATH.read_text()))
    received = [
        event
        for _ in range(users)
        for raw in simulate_user(sim, start, days)
        for event in deliver(raw, rng)
    ]
    return sorted(received, key=lambda event: (event.received_time, str(event.event_id)))


def build_answer_key(events: list[Event]) -> dict[str, Any]:
    """Return the true totals, to check the pipeline's results against."""
    unique = {event.event_id: event for event in events}.values()
    return {
        "rows_in_files": len(events),
        "unique_events": len(unique),
        "duplicate_rows": len(events) - len(unique),
        "sessions": len({event.session_id for event in unique}),
        "users": len({event.anonymous_id for event in unique}),
        "unique_events_by_type": dict(sorted(Counter(event.event_type for event in unique).items())),
    }


def write_events(events: list[Event], raw_dir: Path) -> None:
    """Write one file per arrival date, replacing any from an earlier run."""
    for old_file in raw_dir.glob("received_date=*/events.jsonl"):
        old_file.unlink()
        old_file.parent.rmdir()
    by_date: dict[str, list[bytes]] = defaultdict(list)
    for event in events:
        by_date[event.received_time.date().isoformat()].append(event_adapter.dump_json(event))
    for received_date, lines in by_date.items():
        folder = raw_dir / f"received_date={received_date}"
        folder.mkdir(parents=True)
        (folder / "events.jsonl").write_bytes(b"\n".join(lines) + b"\n")


def main() -> None:
    """Read the options, simulate, and write the events and the answer key."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--users", type=int, default=500)
    parser.add_argument("--start", default="2026-12-01", help="first day, YYYY-MM-DD (UTC)")
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    start = datetime.fromisoformat(args.start).replace(tzinfo=timezone.utc)
    events = simulate(args.seed, args.users, start, args.days)
    write_events(events, args.output / "raw")
    answer_key = json.dumps(build_answer_key(events), indent=2)
    (args.output / "answer_key.json").write_text(answer_key + "\n")
    print(answer_key)


if __name__ == "__main__":
    main()
