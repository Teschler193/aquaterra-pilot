"""Alarm bookkeeping and condition timers (pure Python)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any


class Timers:
    """Tells for how many minutes a condition has been continuously true."""

    def __init__(self) -> None:
        self._since: dict[str, datetime] = {}

    def minutes(self, key: str, cond: bool, now: datetime) -> float:
        if not cond:
            self._since.pop(key, None)
            return 0.0
        start = self._since.setdefault(key, now)
        return (now - start).total_seconds() / 60.0


@dataclass
class Event:
    kind: str  # raised | repeat | cleared
    key: str
    params: dict[str, Any] = field(default_factory=dict)


class AlarmBook:
    """Turns the set of currently active alarms into notification events.

    raised   - alarm just became active
    repeat   - still active after `repeat_min` minutes since the last message
    cleared  - alarm went away
    """

    def __init__(self, repeat_min: int = 360) -> None:
        self.repeat = timedelta(minutes=repeat_min)
        self.active: dict[str, dict[str, Any]] = {}
        self._last: dict[str, datetime] = {}

    def drop(self, key: str) -> None:
        """Forget a warning without a "resolved" message: it is not checked any more, but nothing got better."""
        self.active.pop(key, None)
        self._last.pop(key, None)

    def update(self, current: dict[str, dict[str, Any]], now: datetime) -> list[Event]:
        events: list[Event] = []
        for key, params in current.items():
            if key not in self.active:
                events.append(Event("raised", key, params))
                self._last[key] = now
            elif now - self._last[key] >= self.repeat:
                events.append(Event("repeat", key, params))
                self._last[key] = now
        for key in list(self.active):
            if key not in current:
                events.append(Event("cleared", key, self.active[key]))
                self._last.pop(key, None)
        self.active = {k: dict(v) for k, v in current.items()}
        return events
