"""Fan decision logic: simple hysteresis on a humidity or temperature sensor (pure Python)."""
from __future__ import annotations

from datetime import datetime

NO_EFFECT_MIN = 30  # the fan has run this long and the humidity did not fall: a wet or broken sensor, or no air flow
NO_EFFECT_DROP = 3.0  # percent it has to fall within that time
NO_EFFECT_RETRY_MIN = 180  # after that the sensor rule tries again


def decide_fan(*, is_on: bool | None, value: float | None, on_above: float, off_below: float) -> str | None:
    if value is None:
        return None
    if value >= on_above and is_on is False:
        return "on"
    if value <= off_below and is_on:
        return "off"
    return None


class FanEffect:
    """Notices that the fan runs and runs while the humidity stays high (a drop of water in the sensor, a blocked fan).

    Without it the fan would run without end on a wrong reading and cool the tank down. `stuck_since` stays set (and
    the warning active) until the humidity is clearly below "on above" again; meanwhile the sensor rule may only try
    again every NO_EFFECT_RETRY_MIN minutes."""

    def __init__(self) -> None:
        self.stuck_since: datetime | None = None
        self.value = 100.0  # the last reading, for the warning
        self._ref: tuple[datetime, float] | None = None  # when the current look at the fan started, and the humidity then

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

    def locked(self, now: datetime) -> bool:
        """The sensor rule must not switch the fan on right now."""
        if self.stuck_since and self.stuck_since > now:
            self.stuck_since = now  # the clock was set back
        return self.stuck_since is not None and (now - self.stuck_since).total_seconds() / 60 < NO_EFFECT_RETRY_MIN
