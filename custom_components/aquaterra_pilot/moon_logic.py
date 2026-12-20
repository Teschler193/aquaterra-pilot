"""Where the real moon is and how full it is, without extra libraries.

Low-precision formulas (as in the well-known SunCalc library, after Meeus):
good to a few tenths of a degree, plenty to decide "is the moon up" and
"how bright". Pure Python, no Home Assistant.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import acos, asin, atan2, cos, pi, sin, tan

RAD = pi / 180
_E = RAD * 23.4397  # obliquity of the earth
_J1970 = 2440588
_J2000 = 2451545

# below this lit fraction the moon counts as "new": the moonlight stays off
NEW_MOON_FRACTION = 0.03


def _days(when: datetime) -> float:
    """Days since J2000; a datetime without a zone counts as UTC."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.timestamp() / 86400 - 0.5 + _J1970 - _J2000


def _ra(l: float, b: float) -> float:
    return atan2(sin(l) * cos(_E) - (sin(b) / cos(b)) * sin(_E), cos(l))


def _dec(l: float, b: float) -> float:
    return asin(sin(b) * cos(_E) + cos(b) * sin(_E) * sin(l))


def _moon_coords(d: float) -> tuple[float, float, float]:
    """Right ascension, declination (radians) and distance (km)."""
    L = RAD * (218.316 + 13.176396 * d)
    M = RAD * (134.963 + 13.064993 * d)
    F = RAD * (93.272 + 13.229350 * d)
    l = L + RAD * 6.289 * sin(M)
    b = RAD * 5.128 * sin(F)
    dist = 385001 - 20905 * cos(M)
    return _ra(l, b), _dec(l, b), dist


def _sun_coords(d: float) -> tuple[float, float]:
    M = RAD * (357.5291 + 0.98560028 * d)
    C = RAD * (1.9148 * sin(M) + 0.02 * sin(2 * M) + 0.0003 * sin(3 * M))
    l = M + C + RAD * 102.9372 + pi
    return _ra(l, 0), _dec(l, 0)


def moon_altitude(when: datetime, lat: float, lon: float) -> float:
    """Height of the moon's centre above the horizon in degrees (with refraction)."""
    d = _days(when)
    phi, lw = RAD * lat, RAD * -lon
    ra, dec, _ = _moon_coords(d)
    sidereal = RAD * (280.16 + 360.9856235 * d) - lw
    H = sidereal - ra
    h = asin(sin(phi) * sin(dec) + cos(phi) * cos(dec) * cos(H))
    # atmospheric refraction, as SunCalc does it
    hd = max(h, 0.0)
    h += 0.0002967 / tan(hd + 0.00312536 / (hd + 0.08901179))
    return h / RAD


def moon_fraction(when: datetime) -> float:
    """Lit part of the moon, 0 (new moon) to 1 (full moon)."""
    d = _days(when)
    s_ra, s_dec = _sun_coords(d)
    m_ra, m_dec, m_dist = _moon_coords(d)
    sdist = 149598000
    phi = acos(sin(s_dec) * sin(m_dec) + cos(s_dec) * cos(m_dec) * cos(s_ra - m_ra))
    inc = atan2(sdist * sin(phi), m_dist - sdist * cos(phi))
    return (1 + cos(inc)) / 2


def real_moon(when: datetime, lat: float, lon: float, full_pct: int) -> int:
    """Brightness in percent the moonlight should have now; 0 = off.

    On while the real moon is above the horizon; full moon gives full_pct,
    a thinner moon less (at least 1 %), a new moon nothing.
    """
    if moon_altitude(when, lat, lon) <= 0:
        return 0
    f = moon_fraction(when)
    if f < NEW_MOON_FRACTION:
        return 0
    return max(1, round(full_pct * f))


def moon_track(when: datetime, lat: float, lon: float, step_min: int = 5) -> float | None:
    """How far the moon has come from its rise to its set: 0.0 at moonrise, 1.0 at moonset.

    None while the moon is below the horizon. Searches back and forward up to a day
    in steps of step_min minutes (enough for a lamp that wanders across a strip).
    """
    from datetime import timedelta

    if moon_altitude(when, lat, lon) <= 0:
        return None
    step = timedelta(minutes=step_min)
    n = 0
    rise = when
    while n < 24 * 60 // step_min and moon_altitude(rise - step, lat, lon) > 0:
        rise -= step
        n += 1
    n = 0
    set_ = when
    while n < 24 * 60 // step_min and moon_altitude(set_ + step, lat, lon) > 0:
        set_ += step
        n += 1
    total = (set_ - rise).total_seconds()
    if total <= 0:
        return 0.5
    return max(0.0, min(1.0, (when - rise).total_seconds() / total))
