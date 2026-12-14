"""Fan decision logic: simple hysteresis on a humidity or temperature sensor (pure Python)."""
from __future__ import annotations


def decide_fan(*, is_on: bool | None, value: float | None, on_above: float, off_below: float) -> str | None:
    if value is None:
        return None
    if value >= on_above and is_on is False:
        return "on"
    if value <= off_below and is_on:
        return "off"
    return None
