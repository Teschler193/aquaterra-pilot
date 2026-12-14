"""Mister decision logic: day/night humidity windows, run-time limit, minimum pause (pure Python)."""
from __future__ import annotations

from datetime import time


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
