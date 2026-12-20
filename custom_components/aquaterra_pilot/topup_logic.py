"""Water level, top-up pump, overflow and leak (pure Python, no Home Assistant imports).

Safety first:
- the pump only runs while the level sensor answers and says "low"; a missing or unreadable sensor = pump off,
- at most `max_run_s` per fill and `max_day_s` per day, with a pause between two fills,
- a fill that reaches its maximum without the level rising locks the top-up (pump broken, reservoir empty, hose off),
- overflow or a wet leak sensor switch the pump off at once and lock the top-up,
- a lock is only lifted by hand (button "Release top-up"), never by itself,
- these limits also apply when somebody switched the pump on by hand.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

LOW_CONFIRM_S = 60  # the level has to be low this long before a fill starts (waves, a fish against the float)


@dataclass
class TopUpDecision:
    action: str | None  # "on" | "off" | None
    alarms: dict[str, dict[str, Any]] = field(default_factory=dict)
    wake_at: datetime | None = None  # tick again at this time (end of the allowed run time)
    forced: bool = False  # a safety switch-off: ignores a hand override


class TopUp:
    def __init__(self, cfg: dict[str, Any]) -> None:
        self.max_run_s = max(1.0, float(cfg.get("topup_max_run_s") or 60))
        self.max_day_s = max(self.max_run_s, float(cfg.get("topup_max_day_s") or 300))
        self.min_pause = timedelta(minutes=float(cfg.get("topup_min_pause_min") or 0))
        self.lock: str | None = None  # "no_rise" | "overflow" | "leak"
        self.day: str | None = None
        self.day_s = 0.0
        self.on_since: datetime | None = None
        self.last_off: datetime | None = None
        self.low_since: datetime | None = None

    # ---------------------------------------------------------------- saved state
    def export(self) -> dict[str, Any]:
        return {"lock": self.lock, "day": self.day, "day_s": round(self.day_s, 1),
                "on_since": self.on_since.isoformat() if self.on_since else None}

    def restore(self, saved: Any) -> None:
        if isinstance(saved, dict):
            self.lock = saved.get("lock") if saved.get("lock") in ("no_rise", "overflow", "leak") else None
            self.day = saved.get("day")
            self.day_s = float(saved.get("day_s") or 0)
            try:  # a restart in the middle of a fill: the run time goes on counting from the real start
                self.on_since = datetime.fromisoformat(saved["on_since"]) if saved.get("on_since") else None
            except (TypeError, ValueError):
                self.on_since = None

    def reset(self) -> None:
        """Released by hand after the cause was checked."""
        self.lock = None

    # ---------------------------------------------------------------- decision
    def decide(self, now: datetime, *, pump_on: bool | None, low: bool | None, full: bool | None,
               overflow: bool, leak: bool, enabled: bool) -> TopUpDecision:
        """`low`/`full`: what the level sensor says (None = no reading). `pump_on`: None = no pump or unreachable."""
        today = now.date().isoformat()
        if self.day != today:
            self.day, self.day_s = today, 0.0
        # run time bookkeeping, also for a pump switched on by hand or by another automation
        if pump_on and self.on_since is None:
            self.on_since = now
        elif not pump_on and self.on_since is not None:
            # capped: after a restart or an outage the pump was not running all that time
            self.day_s += min((now - self.on_since).total_seconds(), self.max_run_s)
            self.on_since, self.last_off = None, now
        run_s = (now - self.on_since).total_seconds() if self.on_since else 0.0
        used = self.day_s + run_s

        alarms: dict[str, dict[str, Any]] = {}
        if leak:
            alarms["leak"] = {}
        if overflow:
            alarms["topup_overflow"] = {}
        if enabled and (leak or overflow):
            self.lock = "leak" if leak else "overflow"
        if self.lock == "no_rise":
            alarms["topup_no_rise"] = {"seconds": round(self.max_run_s)}
        elif self.lock and not leak and not overflow:
            alarms["topup_locked"] = {}
        if low is None:
            alarms["level_sensor_lost"] = {}

        if low:
            self.low_since = self.low_since or now
        else:
            self.low_since = None

        def off(forced: bool = True) -> TopUpDecision:
            if pump_on and enabled and self.on_since is not None:  # switched off now: the pause starts now
                self.day_s += min(run_s, self.max_run_s)
                self.on_since, self.last_off = None, now
            return TopUpDecision("off" if pump_on else None, alarms, None, forced)

        if leak or overflow or (self.lock and enabled):
            return off()
        if low is None:
            return off()
        if pump_on:
            if full:
                return off(forced=False)  # full: done
            if run_s >= self.max_run_s:
                if enabled:
                    self.lock = "no_rise"
                    alarms["topup_no_rise"] = {"seconds": round(self.max_run_s)}
                return off()
            if used >= self.max_day_s:
                alarms["topup_day_limit"] = {"seconds": round(self.max_day_s)}
                return off()
            left = min(self.max_run_s - run_s, self.max_day_s - used)
            return TopUpDecision(None, alarms, now + timedelta(seconds=left))
        if used >= self.max_day_s and low:
            alarms["topup_day_limit"] = {"seconds": round(self.max_day_s)}
            return TopUpDecision(None, alarms)
        if pump_on is None or not low or self.low_since is None:
            return TopUpDecision(None, alarms)
        if (now - self.low_since).total_seconds() < LOW_CONFIRM_S:
            return TopUpDecision(None, alarms, self.low_since + timedelta(seconds=LOW_CONFIRM_S))
        if self.last_off and now - self.last_off < self.min_pause:
            return TopUpDecision(None, alarms, self.last_off + self.min_pause)
        if enabled:
            self.on_since = now  # counted from our own switch-on (while Control is off it is only noted)
        return TopUpDecision("on", alarms, now + timedelta(seconds=min(self.max_run_s, self.max_day_s - used)))


def level_reading(state: str | None, available: bool, *, low_state: str = "on",
                  fill_below: float = 0, full_above: float = 0) -> tuple[bool | None, bool | None]:
    """(low, full) from the level sensor. Float switch: low when its state is `low_state`.
    Level sensor with a number: low below `fill_below`, full from `full_above`. No reading: (None, None)."""
    if not available or state in (None, "unknown", "unavailable", ""):
        return None, None
    if state in ("on", "off"):
        low = state == low_state
        return low, not low
    try:
        v = float(state)
    except (TypeError, ValueError):
        return None, None
    if not fill_below and not full_above:
        return None, None  # a number without limits cannot be judged
    full_at = full_above if full_above > fill_below else fill_below
    return v < fill_below, v >= full_at
