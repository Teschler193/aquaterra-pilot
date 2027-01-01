"""Heater decision logic for the three stages (pure Python).

Stage 1: on/off only. The heater runs permanently (it has its own thermostat).
Stage 2: stage 1 plus a power-measuring socket: watchdog if it is on but draws no power.
Stage 3: stage 2 plus temperature sensors: own hysteresis control and a hard cut-off.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .water_sensors import CUT_HYSTERESIS

IDLE_NO_POWER_MIN = 180  # stage 2 has no temperature: a thermostat may idle for a long time


@dataclass
class HeaterDecision:
    action: str | None  # "on" | "off" | None
    state: str  # off | on | idle | heating | cutoff
    latched: bool
    alarms: dict[str, dict[str, Any]] = field(default_factory=dict)


def decide_heater(
    stage: int,
    *,
    is_on: bool | None,
    temp: float | None,
    high: float | None = None,
    power: float | None,
    on_below: float = 22.0,
    off_above: float = 23.0,
    hard_off: float = 26.0,
    alarm_below: float = 19.0,
    min_power: float = 5.0,
    latched: bool = False,
    no_sensor_min: float = 0.0,
    no_power_min: float = 0.0,
    delay_min: float = 15.0,
) -> HeaterDecision:
    """`high`: the reading the hard cut-off follows when the sensors contradict each other (see water_sensors.py)."""
    alarms: dict[str, dict[str, Any]] = {}

    if stage <= 2:
        action = "on" if is_on is False else None
        if stage == 2 and is_on and power is not None and power < min_power and no_power_min >= IDLE_NO_POWER_MIN:
            alarms["heater_no_power"] = {}
        return HeaterDecision(action, "on" if is_on else "off", False, alarms)

    # stage 3
    if temp is None:
        if no_sensor_min >= delay_min:
            alarms["heater_sensor_lost"] = {}
            return HeaterDecision("off" if is_on else None, "off", latched, alarms)
        return HeaterDecision(None, "on" if is_on else "off", latched, alarms)

    top = temp if high is None else max(temp, high)
    if top >= hard_off:
        latched = True
        alarms["heater_temp_high"] = {"value": top, "limit": hard_off}
    elif latched and (temp < off_above and (top == temp or top < hard_off - CUT_HYSTERESIS)):
        latched = False
    if temp < alarm_below:
        alarms["heater_temp_low"] = {"value": temp, "limit": alarm_below}
    if is_on and temp < on_below - 1.0 and power is not None and power < min_power and no_power_min >= delay_min:
        alarms["heater_no_power"] = {}

    if latched:
        action = "off" if is_on else None
        return HeaterDecision(action, "cutoff", True, alarms)
    if temp < on_below:
        action = "on" if is_on is not True else None
    elif temp > off_above:
        action = "off" if is_on is not False else None
    else:
        action = None
    will_be_on = (is_on and action != "off") or action == "on"
    state = "heating" if will_be_on else "idle"
    return HeaterDecision(action, state, False, alarms)
