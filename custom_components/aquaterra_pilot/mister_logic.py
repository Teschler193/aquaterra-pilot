"""Mister decision logic: day/night humidity windows, run-time limit, minimum pause (pure Python)."""
from __future__ import annotations

from datetime import datetime, time

NO_EFFECT_RUNS = 3  # this many full runs in a row ...
NO_EFFECT_TOTAL_MIN = 15  # ... and at least this much spraying without the humidity rising: something is wrong
NO_EFFECT_RISE = 3.0  # percent the humidity has to rise to count as an effect
NO_EFFECT_RETRY_MIN = 180  # after that one more run is tried


def is_day(now: time, day_start: time, night_start: time) -> bool:
    if day_start <= night_start:
        return day_start <= now < night_start
    return now >= day_start or now < night_start


def decide_mister(
    *,
    is_on: bool | None,
    humidity: float | None,
    now: time,
    day_start: time,
    night_start: time,
    day_on_below: float,
    day_off_above: float,
    night_on_below: float,
    night_off_above: float,
    running_min: float,
    since_off_min: float,
    max_runtime_min: float,
    min_pause_min: float,
) -> tuple[str | None, str | None]:
    """Return (action, reason). reason is "runtime" when it had to be stopped by the limit."""
    if humidity is None:
        # without a reading never keep it running
        return ("off", "no_reading") if is_on else (None, None)
    day = is_day(now, day_start, night_start)
    on_below = day_on_below if day else night_on_below
    off_above = day_off_above if day else night_off_above
    if is_on:
        if humidity >= off_above:
            return "off", "target"
        if running_min >= max_runtime_min:
            return "off", "runtime"
        return None, None
    if is_on is False and humidity <= on_below and since_off_min >= min_pause_min:
        return "on", None
    return None, None


class MisterEffect:
    """Notices that the mister runs to its limit again and again while the humidity does not rise (an empty reservoir,
    a broken sensor). Without it the mister would go on day and night and could flood the land part.

    `stuck_since` stays set (and the warning active) until the humidity rises or is no longer too low; meanwhile the
    sensor rule may only try one run every NO_EFFECT_RETRY_MIN minutes. Fixed times are not affected."""

    def __init__(self) -> None:
        self.stuck_since: datetime | None = None
        self._low: float | None = None  # lowest humidity since the first of these runs began
        self._runs = 0
        self._minutes = 0.0

    def _reset(self) -> None:
        self._low, self._runs, self._minutes = None, 0, 0.0

    def watch(self, *, is_on: bool | None, humidity: float | None, on_below: float) -> None:
        """Every check: an effect, or air that is humid enough again, ends the count and the lock."""
        if humidity is None:
            return
        if humidity > on_below or (self._low is not None and humidity >= self._low + NO_EFFECT_RISE):
            self.stuck_since = None
            self._reset()
        if self._low is not None:
            self._low = min(self._low, humidity)
        elif is_on:
            self._low = humidity

    def run_limit_reached(self, now: datetime, minutes: float) -> None:
        """A run of the sensor rule was ended by the run-time limit."""
        self._runs += 1
        self._minutes += minutes
        if self.stuck_since or (self._runs >= NO_EFFECT_RUNS and self._minutes >= NO_EFFECT_TOTAL_MIN):
            self.stuck_since = now

    def locked(self, now: datetime) -> bool:
        if self.stuck_since and self.stuck_since > now:
            self.stuck_since = now  # the clock was set back
        return self.stuck_since is not None and (now - self.stuck_since).total_seconds() / 60 < NO_EFFECT_RETRY_MIN
