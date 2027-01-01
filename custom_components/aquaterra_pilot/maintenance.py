"""Maintenance: no device except the light comes on by itself, and it always ends (pure Python).

This part only keeps the time. What it means for each device is in controller.py.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

DEFAULT_MIN = 60
MIN_MIN = 5
MAX_MIN = 240  # never longer than this in one go: a forgotten maintenance must not harm the animals
SOON_MIN = 5  # a message goes out this long before everything comes back on

# warnings that still matter while somebody works on the tank
_KEEP = {
    "leak", "topup_overflow", "topup_no_rise", "topup_locked", "light_overheat", "heater_temp_high", "water_temp_high",
    "air_temp_high", "land_cool_high", "co2_ph_low", "part_error",
}


def keep_alarm(key: str) -> bool:
    return key.split(":")[0] in _KEEP


class Maintenance:
    def __init__(self) -> None:
        self.until: datetime | None = None
        self.pumps_on: list[str] = []  # pumps that ran when it began
        self._warned = False
        self._stop = False

    @property
    def active(self) -> bool:
        return self.until is not None and not self._stop

    def start(self, now: datetime, minutes: float, pumps_on: list[str] | None) -> None:
        """`pumps_on` None: it already runs and only gets a new end."""
        minutes = max(MIN_MIN, min(MAX_MIN, float(minutes)))
        self.until = now + timedelta(minutes=minutes)
        self._warned = minutes <= SOON_MIN
        self._stop = False
        if pumps_on is not None:
            self.pumps_on = list(pumps_on)

    def stop(self) -> None:
        if self.until is not None:
            self._stop = True

    def clear(self) -> None:
        self.__init__()

    def check(self, now: datetime) -> str | None:
        """What happens now: "soon" (once, shortly before the end), "timeout", "stopped" or None."""
        if self.until is None:
            return None
        if self._stop:
            return "stopped"
        self.until = min(self.until, now + timedelta(minutes=MAX_MIN))  # the clock was set back
        if now >= self.until:
            return "timeout"
        if not self._warned and self.until - now <= timedelta(minutes=SOON_MIN):
            self._warned = True
            return "soon"
        return None

    # ------------------------------------------------------------ saved state
    def export(self) -> dict[str, Any] | None:
        if self.until is None:
            return None
        return {"until": self.until.isoformat(), "pumps_on": list(self.pumps_on), "warned": self._warned}

    def restore(self, saved: Any) -> None:
        if not isinstance(saved, dict):
            return
        try:
            self.until = datetime.fromisoformat(saved["until"])
        except (KeyError, TypeError, ValueError):
            return
        self.pumps_on = [str(e) for e in saved.get("pumps_on") or []]
        self._warned = bool(saved.get("warned"))
