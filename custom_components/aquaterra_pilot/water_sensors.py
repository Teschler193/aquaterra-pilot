"""Water temperature sensors that contradict each other (pure Python).

The average of a good and a bad sensor is wrong in any case: with one sensor hanging dry at 20 °C the heater would
warm the water to 28 °C to reach an average of 24 °C. With three or more sensors the majority is right. With two,
nobody can know at first which one is wrong, and both mistakes are bad: overheated water and a cold tank. So:

* the heater follows the lowest sensor (the fish do not get cold), but
* it goes off at the hard cut-off of the highest sensor (the water does not get too hot).
* If the highest sensor holds the heater off although the lowest one clearly cools down and it does not follow, it is
  the faulty one: it is ignored until the sensors agree again, or until it warms up together with the heater.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Any

from .watchdog_logic import SENSOR_DIFF_LIMIT

AGREE_BELOW = 1.5  # a contradiction ends when the sensors are closer than this again
CUT_HYSTERESIS = 0.5  # the cut-off by the highest sensor ends this much below the limit
COOLED_BY = 1.0  # the lowest sensor cooled this much more than the highest one while the heater was held off
WARMED_BY = 1.0  # an ignored sensor that rises this much does measure the water after all


@dataclass
class WaterReading:
    temp: float | None  # what the heater follows
    high: float | None  # what the hard cut-off follows
    conflict: bool = False
    diff: float = 0.0


def _mean(v: list[float]) -> float:
    return round(sum(v) / len(v), 2)


class SensorConflict:
    def __init__(self) -> None:
        self.active = False
        self.held: tuple[float, float] | None = None  # (lowest, highest) when the highest one cut the heater off
        self.ignored_at: float | None = None  # the highest sensor is ignored, and what it read then

    def export(self) -> dict[str, Any]:
        return {"active": self.active, "held": list(self.held) if self.held else None, "ignored_at": self.ignored_at}

    def restore(self, saved: Any) -> None:
        try:
            held = saved.get("held")
            self.active = bool(saved.get("active"))
            self.held = (float(held[0]), float(held[1])) if held else None
            self.ignored_at = float(saved["ignored_at"]) if saved.get("ignored_at") is not None else None
        except (AttributeError, TypeError, ValueError, IndexError):
            self.__init__()

    def resolve(self, values: list[float], hard_off: float) -> WaterReading:
        """`values`: the usable readings (missing and impossible ones are already left out)."""
        if not values:
            return WaterReading(None, None)  # a short gap of all sensors does not settle anything
        if len(values) == 1:
            return WaterReading(values[0], values[0])  # the others are gone for now; what was found out stays known
        diff = max(values) - min(values)
        if diff < (AGREE_BELOW if self.active else SENSOR_DIFF_LIMIT):
            self.__init__()
            return WaterReading(_mean(values), _mean(values))
        if len(values) > 2:
            mid = median(values)
            agree = [v for v in values if abs(v - mid) < SENSOR_DIFF_LIMIT]
            if len(agree) * 2 > len(values) and max(agree) - min(agree) < SENSOR_DIFF_LIMIT:
                self.__init__()
                self.active = True
                return WaterReading(_mean(agree), _mean(agree), True, diff)
        self.active = True
        low, high = min(values), max(values)
        if self.ignored_at is not None:
            if high - self.ignored_at < WARMED_BY:
                return WaterReading(low, low, True, diff)
            self.ignored_at = None
        if high >= hard_off and self.held is None:
            self.held = (low, high)
        elif self.held and high < hard_off - CUT_HYSTERESIS:
            self.held = None
        if self.held and (self.held[0] - low) - (self.held[1] - high) >= COOLED_BY:
            self.held, self.ignored_at = None, high
            return WaterReading(low, low, True, diff)
        return WaterReading(low, high, True, diff)
