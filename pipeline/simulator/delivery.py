"""What goes wrong between the app and our files: repeated and late events."""

import random
from datetime import timedelta
from typing import Any

from pipeline.events.schema import Event, event_adapter

# The browser sends these over the open internet. The API records the others itself.
BROWSER_EVENTS = {"session_started", "search_submitted", "track_opened"}
LATE_CHANCE = 0.02
DUPLICATE_CHANCE = 0.03
LATE_HOURS = (1, 5 * 24)  # some arrive after the pipeline's 3-day rebuild window


def deliver(raw: dict[str, Any], rng: random.Random) -> list[Event]:
    """Return the event as received: usually once, sometimes late, sometimes twice."""
    from_browser = raw["event_type"] in BROWSER_EVENTS
    delay = timedelta(seconds=rng.uniform(0.05, 3))
    if from_browser and rng.random() < LATE_CHANCE:
        delay = timedelta(hours=rng.uniform(*LATE_HOURS))
    event = event_adapter.validate_python({**raw, "received_time": raw["event_time"] + delay})
    if not from_browser or rng.random() >= DUPLICATE_CHANCE:
        return [event]
    # A retry resends the same record, so only the time we received it changes.
    retry_time = event.received_time + timedelta(seconds=rng.uniform(1, 30))
    return [event, event.model_copy(update={"received_time": retry_time})]
