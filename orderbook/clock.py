"""Where time and identity come from (provided, do not modify).

The order book never calls ``datetime.now`` or ``uuid.uuid4`` itself: it receives a *clock*
and an *id factory* when it is built. Production uses the real ones (the current UTC time,
random version-4 UUIDs); the tests and the printed examples of the manual use the
deterministic ones below, so that the same requests always produce the same note ``id``
and ``created`` (course policy: such ids are UUID version 5 in the course namespace).
"""
import itertools
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

COURSE_NAMESPACE = uuid.UUID("d1cce882-99bb-55b1-97aa-5f2687cef882")   # uuid5(DNS, "mboachop.example")
FROZEN_START = datetime(2026, 10, 5, 9, 0, 0, tzinfo=timezone.utc)    # Monday 5 October, 10:00 in Douala


def utc_now() -> datetime:
    """The real clock: the current time, timezone-aware, in UTC."""
    return datetime.now(timezone.utc)


def new_note_id() -> uuid.UUID:
    """The real id factory: a random version-4 UUID."""
    return uuid.uuid4()


class TickingClock:
    """A deterministic clock: the first call returns *start*, every later call *step* more."""

    def __init__(self, start: datetime = FROZEN_START,
                 step: timedelta = timedelta(minutes=1)) -> None:
        if start.tzinfo is None:
            raise ValueError("the start of a clock must be timezone-aware (UTC)")
        self._next = start
        self.step = step

    def __call__(self) -> datetime:
        now = self._next
        self._next = now + self.step
        return now


def sequential_ids(prefix: str = "note:lab04-new") -> Callable[[], uuid.UUID]:
    """A deterministic id factory: uuid5 of "<prefix>-1", "<prefix>-2", ... in the course namespace."""
    counter = itertools.count(1)

    def next_id() -> uuid.UUID:
        return uuid.uuid5(COURSE_NAMESPACE, f"{prefix}-{next(counter)}")

    return next_id
