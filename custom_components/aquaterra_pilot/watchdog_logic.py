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
