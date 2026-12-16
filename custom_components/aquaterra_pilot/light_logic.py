"""Pure scheduling logic for the light module (no Home Assistant imports, easy to test)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta

OFF = "off"
SUNRISE = "sunrise"
DAY = "day"
SUNSET = "sunset"


@dataclass(frozen=True)
class LightState:
    """Result of evaluating the schedule at one moment."""

    phase: str  # off | sunrise | day | sunset
    progress: float  # 0.0 .. 1.0 inside sunrise/sunset, 1.0 in day, 0.0 off


def _at(now: datetime, t: time) -> datetime:
    return now.replace(hour=t.hour, minute=t.minute, second=t.second, microsecond=0)


def evaluate(now: datetime, on: time, off: time, ramp_min: int = 60) -> LightState:
    """Return the light phase at `now`.

    Sunrise starts at `on` and lasts `ramp_min`; sunset ends at `off`.
    If the window is shorter than two ramps, each ramp gets half of it.
    Windows crossing midnight (off < on) are supported.
    """
    start = _at(now, on)
    end = _at(now, off)
    if end <= start:  # crosses midnight
        if now >= start:
            end += timedelta(days=1)
        else:
            start -= timedelta(days=1)
    total = (end - start).total_seconds()
    if not start <= now < end:
        return LightState(OFF, 0.0)
    ramp = min(ramp_min * 60, total / 2)
    if ramp <= 0:
        return LightState(DAY, 1.0)
    since = (now - start).total_seconds()
    until = (end - now).total_seconds()
    if since < ramp:
        return LightState(SUNRISE, since / ramp)
    if until <= ramp:
        return LightState(SUNSET, 1 - until / ramp)
    return LightState(DAY, 1.0)


def socket_window(now: datetime, on: time, off: time, lead_min: float = 0, lag_min: float = 0) -> bool:
    """True while the socket in front of the lamp should be on: from `lead_min` before light on
    until `lag_min` after light off (so the lamp's controller is ready, and can finish its fade)."""
    start = (_at(now, on) - timedelta(minutes=lead_min or 0)).time()
    end = (_at(now, off) + timedelta(minutes=lag_min or 0)).time()
    return evaluate(now, start, end, 0).phase != OFF


def wave_stage(progress: float) -> int:
    """Three-stage wave: 0 = red, 1 = orange, 2 = white (progress 0..1)."""
    return min(int(progress * 3), 2)
