"""Fan decision logic: simple hysteresis on a humidity or temperature sensor (pure Python)."""
from __future__ import annotations

from datetime import datetime
from typing import Any

NO_EFFECT_MIN = 30  # the fan has run this long and the humidity did not fall: a wet or broken sensor, or no air flow
NO_EFFECT_DROP = 3.0  # percent it has to fall within that time
NO_EFFECT_RETRY_MIN = 180  # after that the sensor rule tries again
MIN_RUN_MIN = 5  # the sensor rule lets the fan run at least this long ...
MIN_PAUSE_MIN = 10  # ... and keeps it off at least this long


SETTLE_MIN = 5  # after a run of a set length the reading needs this long to recover from the air flow
MAX_HOLD_MIN = 60  # a very long run does not keep the mister waiting for longer than this


def decide_fan(*, is_on: bool | None, value: float | None, on_above: float, off_below: float) -> str | None:
    if value is None:
        return None
    if value >= on_above and is_on is False:
        return "on"
    if value <= off_below and is_on:
        return "off"
    return None


class FanPace:
    """Keeps the sensor rule from switching the fan on and off all the time.

    A fan that blows on its own sensor makes the reading swing between "on above" and "off below" within a minute or
    two, and the relay of the socket wears out. Only for the sensor rule: the mister, fixed times, a lost sensor and
    the check for a wet sensor do not wait."""

    def __init__(self) -> None:
        self._on: bool | None = None
        self._since: datetime | None = None  # None: not known how long it has been like this (after a start)

    def update(self, now: datetime, is_on: bool | None) -> bool:
        """True when something changed that has to be saved."""
        if is_on is None:
            return False  # not reachable: keep what is known
        before = self._on
        if self._on is not None and is_on != self._on:
            self._since = now
        elif self._since and self._since > now:
            self._since = now  # the clock was set back
        self._on = is_on
        return before != is_on

    def timed(self, now: datetime, is_on: bool | None, *, wanted: bool, run: float, pause: float) -> str | None:
        """Runs of a set length: started when wanted and the pause is over, ended by the clock alone."""
        if is_on is None:
            return None
        if self._since is None:
            if not is_on:
                return "on" if wanted else None
            self._since = now  # not known since when it runs: a full run from here
        if is_on:
            return "off" if self.minutes(now) >= run else None
        return "on" if wanted and self.minutes(now) >= pause else None

    def holds_mister(self, now: datetime, run: float) -> bool:
        """A run of a set length is under way or has just ended: the low humidity comes from the air flow."""
        if not run or self._on is None or (self._since is None and not self._on):
            return False
        # still on a little longer than set: the fan is switched off after the mister was looked at
        return self.minutes(now) < (min(run, MAX_HOLD_MIN) + SETTLE_MIN if self._on else SETTLE_MIN)

    def minutes(self, now: datetime) -> float:
        return (now - self._since).total_seconds() / 60 if self._since else 0.0

    def export(self) -> dict[str, Any]:
        return {"on": self._on, "since": self._since.isoformat() if self._since else None}

    def restore(self, saved: Any) -> None:
        """A restart ends neither a run nor a pause."""
        try:
            self._since = datetime.fromisoformat(saved["since"])
            self._on = bool(saved["on"])
        except (KeyError, TypeError, ValueError):
            self._since = self._on = None

    def allow(self, now: datetime, act: str | None, *, min_run: float, min_pause: float) -> str | None:
        if act is None or self._since is None:
            return act
        wait = min_run if act == "off" else min_pause
        return act if (now - self._since).total_seconds() / 60 >= wait else None


class FanEffect:
    """Notices that the fan runs and runs while the humidity stays high (a drop of water in the sensor, a blocked fan).

    Without it the fan would run without end on a wrong reading and cool the tank down. `stuck_since` stays set (and
    the warning active) until the humidity is clearly below "on above" again; meanwhile the sensor rule may only try
    again every NO_EFFECT_RETRY_MIN minutes."""

    def __init__(self) -> None:
        self.stuck_since: datetime | None = None
        self.value = 100.0  # the last reading, for the warning
        self._ref: tuple[datetime, float] | None = None  # when the current look at the fan started, and the humidity then
        self._run: tuple[datetime, float, float] | None = None  # runs of a set length: start, humidity then, lowest since
        self._wasted = 0.0  # minutes of runs in a row that did not lower the humidity

    def update(self, now: datetime, *, is_on: bool | None, value: float | None, on_above: float, limit_min: float) -> bool:
        """True when the fan has just been found to have no effect: it has to be switched off."""
        if is_on is False:
            self._ref = None
        if value is None:
            return False
        self.value = value
        if value < on_above - NO_EFFECT_DROP:
            self.stuck_since = None
        if not is_on:
            return False
        if self._ref is None or self._ref[0] > now or value < on_above or value <= self._ref[1] - NO_EFFECT_DROP:
            self._ref = (now, value)  # just started, below the limit, or it does fall: look again from here
            return False
        if (now - self._ref[0]).total_seconds() / 60 < limit_min:
            return False
        self._ref = None
        self.stuck_since = now
        return True

    def watch_runs(self, now: datetime, *, is_on: bool | None, value: float | None, on_above: float, limit_min: float) -> None:
        """For runs of a set length, which may each be too short to judge: several in a row without effect count."""
        if value is None or is_on is None:
            return
        self.value = value
        if value < on_above - NO_EFFECT_DROP:
            self.stuck_since, self._wasted = None, 0.0
        if is_on:
            start, first, low = self._run or (now, value, value)
            self._run = (start, first, min(low, value))
        elif self._run:
            start, first, low = self._run
            self._run = None
            if low < on_above or first - low >= NO_EFFECT_DROP:
                self._wasted = 0.0
                return
            self._wasted += max(0.0, (now - start).total_seconds() / 60)
            if self._wasted >= limit_min:
                self.stuck_since, self._wasted = now, 0.0

    def forget_run(self) -> None:
        """The mister cut the run short: it says nothing about the fan."""
        self._run = None

    def locked(self, now: datetime) -> bool:
        """The sensor rule must not switch the fan on right now."""
        if self.stuck_since and self.stuck_since > now:
            self.stuck_since = now  # the clock was set back
        return self.stuck_since is not None and (now - self.stuck_since).total_seconds() / 60 < NO_EFFECT_RETRY_MIN
