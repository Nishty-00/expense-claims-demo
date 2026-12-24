"""Clock abstractions used to timestamp claim lifecycle events."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """A source of the current UTC timestamp."""

    def now(self) -> datetime:
        """Return the current timezone-aware UTC datetime."""
        ...


class SystemClock:
    """Clock that reads the real system time in UTC."""

    def now(self) -> datetime:
        """Return ``datetime.now`` in UTC."""
        return datetime.now(timezone.utc)


class FixedClock:
    """Deterministic clock for tests and demos."""

    def __init__(self, instant: datetime) -> None:
        """Store ``instant``, converting naive values to UTC."""
        self._instant = _ensure_utc(instant)

    def now(self) -> datetime:
        """Return the currently stored instant."""
        return self._instant

    def set(self, instant: datetime) -> None:
        """Replace the stored instant."""
        self._instant = _ensure_utc(instant)

    def advance(self, **delta: float) -> datetime:
        """Move the stored instant forward by a timedelta and return it."""
        self._instant = self._instant + timedelta(**delta)
        return self._instant


def _ensure_utc(instant: datetime) -> datetime:
    """Return ``instant`` as a timezone-aware UTC datetime."""
    if instant.tzinfo is None:
        return instant.replace(tzinfo=timezone.utc)
    return instant.astimezone(timezone.utc)
