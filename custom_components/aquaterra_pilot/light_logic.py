"""Pure scheduling logic for the light module (no Home Assistant imports, easy to test)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta

OFF = "off"
SUNRISE = "sunrise"
DAY = "day"
SUNSET = "sunset"


@dataclass(frozen=True)
class LightState:
    """Result of evaluating the schedule at one moment."""

    phase: str  # off | sunrise | day | sunset
    progress: float  # 0.0 .. 1.0 inside sunrise/sunset, 1.0 in day, 0.0 off


def _at(now: datetime, t: time) -> datetime:
    return now.replace(hour=t.hour, minute=t.minute, second=t.second, microsecond=0)


def evaluate(now: datetime, on: time, off: time, ramp_min: int = 60) -> LightState:
    """Return the light phase at `now`.

    Sunrise starts at `on` and lasts `ramp_min`; sunset ends at `off`.
    If the window is shorter than two ramps, each ramp gets half of it.
    Windows crossing midnight (off < on) are supported.
    """
    start = _at(now, on)
    end = _at(now, off)
    if end <= start:  # crosses midnight
        if now >= start:
            end += timedelta(days=1)
        else:
            start -= timedelta(days=1)
    total = (end - start).total_seconds()
    if not start <= now < end:
        return LightState(OFF, 0.0)
    ramp = min(ramp_min * 60, total / 2)
    if ramp <= 0:
        return LightState(DAY, 1.0)
    since = (now - start).total_seconds()
    until = (end - now).total_seconds()
    if since < ramp:
        return LightState(SUNRISE, since / ramp)
    if until <= ramp:
        return LightState(SUNSET, 1 - until / ramp)
    return LightState(DAY, 1.0)


def socket_window(now: datetime, on: time, off: time, lead_min: float = 0, lag_min: float = 0) -> bool:
    """True while the socket in front of the lamp should be on: from `lead_min` before light on
    until `lag_min` after light off (so the lamp's controller is ready, and can finish its fade)."""
    start = (_at(now, on) - timedelta(minutes=lead_min or 0)).time()
    end = (_at(now, off) + timedelta(minutes=lag_min or 0)).time()
    return evaluate(now, start, end, 0).phase != OFF


def wave_stage(progress: float) -> int:
    """Three-stage wave: 0 = red, 1 = orange, 2 = white (progress 0..1)."""
    return min(int(progress * 3), 2)


# ---------------------------------------------------------------- light wave
# Levels of one lamp or segment in the wave: 0 = off, 1 = red, 2 = orange (warm), 3 = day.
WAVE_OFF, WAVE_RED, WAVE_WARM, WAVE_DAY = 0, 1, 2, 3


def wave_levels(phase: str, progress: float, ramp_s: float, n: int) -> list[tuple[int, float]]:
    """Where each of `n` lamps (in the order the wave runs) should be: (level, seconds left of its fade).

    The sunrise runs in three waves over the lamps: all go red one after another, then orange, then day; the sunset
    the other way round. Each wave takes a third of the ramp. Lamp i starts each wave i steps later (a step is
    1/(n+3) of a wave) and fades over 4 steps, so the last lamp is done exactly at the end of the ramp.
    """
    if n <= 0:
        return []
    if phase == OFF:
        return [(WAVE_OFF, 0.0)] * n
    if phase not in (SUNRISE, SUNSET) or ramp_s <= 0:
        return [(WAVE_DAY, 0.0)] * n
    seq = (WAVE_OFF, WAVE_RED, WAVE_WARM, WAVE_DAY) if phase == SUNRISE else (WAVE_DAY, WAVE_WARM, WAVE_RED, WAVE_OFF)
    stage = ramp_s / 3
    step = stage / (n + 3)
    fade = 4 * step
    elapsed = progress * ramp_s
    out = []
    for i in range(n):
        e = elapsed - i * step
        if e < 0:
            out.append((seq[0], 0.0))
            continue
        k = min(int(e // stage), 2)
        out.append((seq[k + 1], max(0.0, k * stage + fade - e)))
    return out


def switch_wave(phase: str, progress: float, n: int) -> list[bool]:
    """On/off lamps (light type 1): during the sunrise they come on one after another, during the sunset they go
    off one after another (in the order the wave runs), spread over the whole ramp."""
    if phase == OFF:
        return [False] * n
    if phase not in (SUNRISE, SUNSET):
        return [True] * n
    done = int(progress * n + 1e-9)  # lamps whose turn has come
    if phase == SUNRISE:
        return [i <= done for i in range(n)]
    return [i >= done for i in range(n)]
