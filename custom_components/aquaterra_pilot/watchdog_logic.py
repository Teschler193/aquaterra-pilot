"""Watchdogs that need a power measurement or sensor readings (pure Python)."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

PUMP_MIN_POWER_W = 1.0
SENSOR_DIFF_LIMIT = 2.0
# a water temperature outside this range is a sensor fault, not the water (DS18B20 reports 85 or -127 °C on errors)
WATER_TEMP_MIN = 0.0
WATER_TEMP_MAX = 50.0

# the same for a sensor on land; a basking spot can be much warmer than water
LAND_TEMP_MIN = -20.0
LAND_TEMP_MAX = 80.0


def land_temp_plausible(value: float | None) -> bool:
    """True for a reading that can be real air, ground or a basking spot."""
    return value is not None and LAND_TEMP_MIN < value < LAND_TEMP_MAX


def water_temp_plausible(value: float | None) -> bool:
    """True for a reading that can be real water; faulty readings are left out like a missing sensor."""
    return value is not None and WATER_TEMP_MIN < value < WATER_TEMP_MAX


def pump_no_power(
    is_on: bool | None, power: float | None, low_min: float, delay_min: float, min_w: float = PUMP_MIN_POWER_W
) -> bool:
    """A pump (or fan) that is switched on but draws less than min_w, for longer than the delay."""
    return bool(is_on) and power is not None and power < min_w and low_min >= delay_min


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


DEFAULT_STALE_MIN = 360  # used until a sensor's own rhythm is known; 0 = no "no readings" check
FAN_MIN_POWER_W = 1.0
FAN_LEARN_MIN = 3  # the fan must show its power this many minutes in a row before a missing power counts
STALE_LEARN_MIN = 24 * 60  # watch a sensor this long before its own rhythm counts
STALE_FACTOR = 3  # "no readings" = three times the longest normal pause of this sensor
STALE_FLOOR_MIN = 30
STALE_CAP_MIN = 24 * 60
STALE_KEEP_DAYS = 7


class ReportGaps:
    """Learns how often each sensor reports by itself.

    Some sensors only send when the value changes (often 1 to 3 hours of silence with a steady temperature), others
    every minute. Each sensor gets its own limit: three times its longest pause of the last 7 days (at least 30 min,
    at most 24 h). Until a sensor has been watched for a day, the set limit applies. `data` can be saved as JSON."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        self.data: dict[str, dict[str, Any]] = dict(data or {})

    def observe(self, eid: str, seen: datetime | None, now: datetime) -> bool:
        """Note the time of the sensor's last report. True when something changed (worth saving)."""
        if seen is None:
            return False
        rec = self.data.get(eid)
        if rec is None:
            self.data[eid] = {"first": now.isoformat(), "last": seen.isoformat(), "days": {}}
            return True
        last = rec.get("last")
        if last == seen.isoformat():
            return False
        if last:
            try:
                gap = (seen - datetime.fromisoformat(last)).total_seconds() / 60.0
            except (TypeError, ValueError):
                gap = 0.0
            if gap > 0:
                day = seen.date().isoformat()
                days = rec.setdefault("days", {})
                days[day] = max(float(days.get(day, 0.0)), round(gap, 1))
                oldest = (seen.date() - timedelta(days=STALE_KEEP_DAYS)).isoformat()
                for k in [k for k in days if k < oldest]:
                    del days[k]
        rec["last"] = seen.isoformat()
        return True

    def limit(self, eid: str, fallback: float, now: datetime) -> float:
        """Minutes without a report after which this sensor counts as silent."""
        rec = self.data.get(eid)
        if not rec or not rec.get("days"):
            return fallback
        try:
            watched = (now - datetime.fromisoformat(rec["first"])).total_seconds() / 60.0
        except (TypeError, ValueError, KeyError):
            return fallback
        if watched < STALE_LEARN_MIN:
            return fallback
        longest = max(float(v) for v in rec["days"].values())
        return max(STALE_FLOOR_MIN, min(STALE_CAP_MIN, STALE_FACTOR * longest))


def sensor_stale(age_min: float | None, limit_min: float) -> bool:
    """A sensor that is still 'available' but has not reported anything for a long time (limit 0 = off)."""
    return bool(limit_min) and age_min is not None and age_min >= limit_min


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


FLAT_HOURS = 4  # default: warn when the humidity has not moved for this long
FLAT_BAND = 0.5  # percent: less than this is no change


class FlatReadings:
    """How long a sensor has shown (nearly) the same value. Real air moves all the time; a wet humidity sensor shows
    99.9 % for hours. Saved, so a restart does not start the count again."""

    def __init__(self) -> None:
        self._seen: dict[str, tuple[float, datetime]] = {}

    def observe(self, sid: str, value: float | None, now: datetime) -> bool:
        """True when the count starts again. No reading at all is somebody else's warning and ends nothing."""
        if value is None:
            return False
        ref = self._seen.get(sid)
        if ref and abs(value - ref[0]) < FLAT_BAND and ref[1] <= now:
            return False
        self._seen[sid] = (value, now)
        return True

    def hours(self, sid: str, now: datetime) -> float:
        ref = self._seen.get(sid)
        return (now - ref[1]).total_seconds() / 3600 if ref else 0.0

    def value(self, sid: str) -> float:
        return self._seen[sid][0]

    def export(self) -> dict[str, list[Any]]:
        return {sid: [value, since.isoformat()] for sid, (value, since) in self._seen.items()}

    def restore(self, saved: Any) -> None:
        for sid, ref in (saved.items() if isinstance(saved, dict) else ()):
            try:
                self._seen[sid] = (float(ref[0]), datetime.fromisoformat(ref[1]))
            except (IndexError, KeyError, TypeError, ValueError):
                continue
