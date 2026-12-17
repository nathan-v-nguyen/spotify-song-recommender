"""Event schema, version 1: one shared envelope plus typed properties per event."""

from typing import Annotated, Literal, Union
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, TypeAdapter

SearchType = Literal["mood", "track"]
SpotifyId = Annotated[str, Field(min_length=1)]
LogId = Annotated[int, Field(gt=0)]


class StrictModel(BaseModel):
    """Rejects unknown fields, so free text such as a mood can't slip into an event."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class SessionStartedProperties(StrictModel):
    """Nothing beyond the envelope."""


class SearchSubmittedProperties(StrictModel):
    """No log_id: the API has not produced a list yet."""

    search_type: SearchType


class RecommendationsServedProperties(StrictModel):
    """The one place that describes a list. Other events point to it by log_id."""

    log_id: LogId
    search_type: SearchType
    spotify_ids: Annotated[tuple[SpotifyId, ...], Field(min_length=1)]  # in ranked order


class TrackOpenedProperties(StrictModel):
    """A click through to Spotify. Song details and search type come from joins."""

    log_id: LogId
    spotify_id: SpotifyId
    position: Annotated[int, Field(ge=1)]  # 1 is the top result


class FeedbackSubmittedProperties(StrictModel):
    """A like (1) or dislike (-1) on one recommended track."""

    log_id: LogId
    spotify_id: SpotifyId
    rating: Literal[1, -1]


class Envelope(StrictModel):
    """Fields every event carries."""

    event_id: UUID  # created once, when the event happens, so retries share it
    schema_version: Literal[1]
    anonymous_id: UUID
    session_id: UUID
    event_time: AwareDatetime  # when it happened
    received_time: AwareDatetime  # when our system got it
    source: Literal["app", "simulator"]
    variant: Literal["A", "B"]


class SessionStarted(Envelope):
    """A new visit began."""

    event_type: Literal["session_started"]
    properties: SessionStartedProperties


class SearchSubmitted(Envelope):
    """The user submitted a search."""

    event_type: Literal["search_submitted"]
    properties: SearchSubmittedProperties


class RecommendationsServed(Envelope):
    """The API returned a list of recommendations."""

    event_type: Literal["recommendations_served"]
    properties: RecommendationsServedProperties


class TrackOpened(Envelope):
    """The user opened a recommended track in Spotify."""

    event_type: Literal["track_opened"]
    properties: TrackOpenedProperties


class FeedbackSubmitted(Envelope):
    """The user liked or disliked a recommended track."""

    event_type: Literal["feedback_submitted"]
    properties: FeedbackSubmittedProperties


# event_type tells Pydantic which class, and so which properties, to check against
Event = Annotated[
    Union[SessionStarted, SearchSubmitted, RecommendationsServed, TrackOpened, FeedbackSubmitted],
    Field(discriminator="event_type"),
]
# hide_input_in_errors keeps a rejected value (maybe mood text) out of the logs. It has to be set
# here: the outermost validator formats the error, so setting it on the models has no effect.
event_adapter: TypeAdapter[Event] = TypeAdapter(Event, config=ConfigDict(hide_input_in_errors=True))
