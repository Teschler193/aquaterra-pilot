"""Pump programs: run always, or in a repeating on/off cycle (pure Python)."""
from __future__ import annotations

from datetime import datetime


def interval_should_run(now: datetime, on_min: float, off_min: float) -> bool:
    """Interval pump: the cycle (on, then off) repeats all day, starting at midnight."""
    cycle = float(on_min) + float(off_min)
    if cycle <= 0 or float(off_min) <= 0:
        return True
    minutes = now.hour * 60 + now.minute + now.second / 60.0
    return (minutes % cycle) < float(on_min)


def pump_wanted(pump: dict, now: datetime, feeding: bool) -> bool:
    """Should this pump run right now? Feeding mode pauses pumps that are marked for it."""
    if feeding and pump.get("pause_when_feeding", pump.get("pump_type") != "air"):
        return False
    if pump.get("pump_mode") == "interval":
        return interval_should_run(now, pump.get("on_min", 15), pump.get("off_min", 45))
    return True
