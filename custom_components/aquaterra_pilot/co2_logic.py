"""CO2 solenoid valve tied to the light period (pure Python, no Home Assistant imports).

The valve opens `lead_min` before light on and closes `early_off_min` before light off, so the plants have CO2 while
they use it and the fish get a night without it. Never open outside that window. With a pH sensor the valve also
closes when the pH falls below the limit (too much CO2 in the water) and opens again only from 0.2 above it; a pH
sensor that gives no reading closes it too, because then nobody can see whether the water is still safe.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from typing import Any

PH_HYSTERESIS = 0.2
PH_PLAUSIBLE = (3.0, 10.0)  # a reading outside this is a broken probe, not water


@dataclass
class Co2Decision:
    want: bool  # should the valve be open now
    reason: str  # window | night | ph_low | ph_lost | invalid
    alarms: dict[str, dict[str, Any]] = field(default_factory=dict)


def _mins(t: time) -> int:
    return t.hour * 60 + t.minute


def in_window(now: datetime, light_on: time, light_off: time, lead_min: float, early_off_min: float) -> bool:
    """Is `now` inside [light on - lead, light off - early off]? A window that ends up empty is never open."""
    on, off = _mins(light_on), _mins(light_off)
    length = (off - on) % 1440 or 1440  # light period in minutes (also across midnight)
    start = on - float(lead_min or 0)
    span = length + float(lead_min or 0) - float(early_off_min or 0)
    if span <= 0 or span >= 1440:
        return False if span <= 0 else True
    cur = now.hour * 60 + now.minute + now.second / 60
    return (cur - start) % 1440 < span


def ph_value(state: str | None, available: bool) -> float | None:
    if not available or state is None:
        return None
    try:
        v = float(state)
    except (TypeError, ValueError):
        return None
    return v if PH_PLAUSIBLE[0] <= v <= PH_PLAUSIBLE[1] else None


def decide_co2(now: datetime, *, light_on: time | None, light_off: time | None, lead_min: float, early_off_min: float,
               ph_configured: bool, ph: float | None, ph_min: float, was_ph_low: bool) -> Co2Decision:
    if light_on is None or light_off is None:
        return Co2Decision(False, "invalid")
    if not in_window(now, light_on, light_off, lead_min, early_off_min):
        return Co2Decision(False, "night")
    if ph_configured:
        if ph is None:
            return Co2Decision(False, "ph_lost", {"co2_ph_lost": {}})
        if ph_min and (ph < ph_min or (was_ph_low and ph < ph_min + PH_HYSTERESIS)):
            return Co2Decision(False, "ph_low", {"co2_ph_low": {"value": ph, "limit": ph_min}})
    return Co2Decision(True, "window")
