"""Watchdogs that need a power measurement or sensor readings (pure Python)."""
from __future__ import annotations

from typing import Any

PUMP_MIN_POWER_W = 1.0
SENSOR_DIFF_LIMIT = 2.0


def pump_no_power(is_on: bool | None, power: float | None, low_min: float, delay_min: float) -> bool:
    """A pump that is switched on but draws (almost) nothing, for longer than the delay."""
    return bool(is_on) and power is not None and power < PUMP_MIN_POWER_W and low_min >= delay_min


def sensor_difference(values: list[float]) -> float | None:
    """Largest difference between redundant sensors, None if there are fewer than two."""
    if len(values) < 2:
        return None
    return max(values) - min(values)


def sensor_alarms(unavailable_min: dict[str, float], delay_min: float) -> dict[str, dict[str, Any]]:
    return {
        f"sensor_unavailable:{eid}": {"entity": eid, "minutes": int(m)}
        for eid, m in unavailable_min.items()
        if m >= delay_min
    }


DEFAULT_STALE_MIN = 180
FAN_MIN_POWER_W = 1.0


def sensor_stale(age_min: float | None, limit_min: float) -> bool:
    """A sensor that is still 'available' but has not reported anything for a long time (limit 0 = off)."""
    return bool(limit_min) and age_min is not None and age_min >= limit_min


def stale_alarms(age_min: dict[str, float | None], limit_min: float) -> dict[str, dict[str, Any]]:
    return {
        f"sensor_stale:{eid}": {"entity": eid, "minutes": int(m)}
        for eid, m in age_min.items()
        if sensor_stale(m, limit_min)
    }


def limit_breached(value: float | None, limit: Any, below: bool, active: bool, margin: float) -> bool:
    """A value beyond a warning limit. An active warning only ends `margin` inside the limit (no flapping).

    No value or no limit (None, empty, 0) means no warning.
    """
    try:
        lim = float(limit)
    except (TypeError, ValueError):
        return False
    if value is None or not lim:
        return False
    if below:
        return value < (lim + margin if active else lim)
    return value > (lim - margin if active else lim)


def overheat_active(air: float | None, limit: float, active: bool, hysteresis: float) -> bool:
    """Air too warm for the light. Once active it stays until the air is `hysteresis` below the limit;
    a lost air sensor keeps it active (on the safe side)."""
    if active:
        return air is None or air >= limit - hysteresis
    return air is not None and air > limit
