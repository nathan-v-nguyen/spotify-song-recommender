"""Fake users: what they do in the app, before anything goes wrong in delivery."""

import hashlib
import random
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from itertools import count
from typing import Any
from uuid import UUID

SESSION_GAP = timedelta(minutes=30)  # a longer idle gap starts a new session
LIST_SIZE = 10
VISIT_CHANCE = 0.4  # chance that a user visits on a given day
OPEN_CHANCE_TOP = 0.20  # chance that the top result is opened; lower positions get less
VARIANT_B_LIFT = 1.25  # planted: B's results are opened more often
FEEDBACK_CHANCE = 0.3  # chance that an opened track is rated
LIKE_CHANCE = 0.8


@dataclass
class Simulation:
    """State shared by all users in one run."""

    rng: random.Random
    track_ids: list[str]
    log_ids: Iterator[int] = field(default_factory=lambda: count(1))

    def new_id(self) -> str:
        """Return a UUID drawn from the seeded generator, so reruns repeat it."""
        return str(UUID(int=self.rng.getrandbits(128), version=4))

    def seconds(self, low: float, high: float) -> timedelta:
        """Return a random duration between two numbers of seconds."""
        return timedelta(seconds=self.rng.uniform(low, high))


@dataclass
class Session:
    """One visit: a clock that moves forward as events are recorded."""

    sim: Simulation
    anonymous_id: str
    session_id: str
    now: datetime
    events: list[dict[str, Any]] = field(default_factory=list)

    @property
    def variant(self) -> str:
        """Return A or B from a hash of the user, so a user always gets the same one."""
        digest = hashlib.sha256(self.anonymous_id.encode()).hexdigest()
        return "A" if int(digest, 16) % 2 == 0 else "B"

    def record(self, event_type: str, **properties: Any) -> None:
        """Add an event at the session's current time."""
        self.events.append({
            "event_id": self.sim.new_id(),
            "event_type": event_type,
            "schema_version": 1,
            "anonymous_id": self.anonymous_id,
            "session_id": self.session_id,
            "event_time": self.now,
            "source": "simulator",
            "variant": self.variant,
            "properties": properties,
        })


def search(session: Session) -> None:
    """Submit a search, get a list back, then maybe open and rate some tracks."""
    sim = session.sim
    search_type = sim.rng.choice(["mood", "track"])
    session.record("search_submitted", search_type=search_type)
    session.now += sim.seconds(0.2, 4)
    log_id = next(sim.log_ids)
    tracks = sim.rng.sample(sim.track_ids, LIST_SIZE)
    session.record("recommendations_served", log_id=log_id, search_type=search_type, spotify_ids=tracks)

    lift = VARIANT_B_LIFT if session.variant == "B" else 1.0
    for position, spotify_id in enumerate(tracks, start=1):
        if sim.rng.random() >= OPEN_CHANCE_TOP * lift / position**0.5:
            continue
        session.now += sim.seconds(3, 240)
        session.record("track_opened", log_id=log_id, spotify_id=spotify_id, position=position)
        if sim.rng.random() < FEEDBACK_CHANCE:
            session.now += sim.seconds(5, 120)
            rating = 1 if sim.rng.random() < LIKE_CHANCE else -1
            session.record("feedback_submitted", log_id=log_id, spotify_id=spotify_id, rating=rating)


def simulate_user(sim: Simulation, start: datetime, days: int) -> list[dict[str, Any]]:
    """Return every event one user causes, in order, over the given days."""
    anonymous_id = sim.new_id()
    events: list[dict[str, Any]] = []
    free_from = start  # earliest time the next session may begin
    for day in range(days):
        if sim.rng.random() >= VISIT_CHANCE:
            continue
        for _ in range(sim.rng.randint(1, 2)):
            begins = start + timedelta(days=day) + sim.seconds(0, 86_399)
            session = Session(sim, anonymous_id, sim.new_id(), max(begins, free_from))
            session.record("session_started")
            for _ in range(sim.rng.randint(1, 4)):
                session.now += sim.seconds(5, 29 * 60 if sim.rng.random() < 0.1 else 300)
                search(session)
            events += session.events
            free_from = session.now + SESSION_GAP + sim.seconds(60, 7200)
    return events
