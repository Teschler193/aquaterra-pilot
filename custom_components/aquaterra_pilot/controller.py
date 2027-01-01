"""Tank controller: reads the setup data, decides, acts and warns (no Home Assistant imports).

The Home Assistant glue (runtime.py) supplies an `Io` object with three async/sync methods:
    get(entity_id) -> Obs | None
    await call(domain, service, data)
    await notify(service, title, message)
Everything else is plain Python and covered by tests.

Safety: nothing is switched while `enabled` is False. Warnings are always evaluated. While it is off, what would have
been switched is written to `preview`, so the result can be compared with existing automations.
"""
from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from typing import Any, Protocol

from .alarms import AlarmBook, Timers
from .const import FEEDING_MODE_MAX
from .fan_logic import MIN_PAUSE_MIN, MIN_RUN_MIN, NO_EFFECT_MIN, FanEffect, FanPace, decide_fan
from .fixed_times import active_slot, parse_times
from .heater_logic import decide_heater
from .i18n import pick
from .light_control import MOON_FADE_S, Action, LightControl, Obs, _switch_action
from .light_logic import DAY, OFF, SUNRISE, SUNSET, LightState, evaluate
from .maintenance import DEFAULT_MIN as MAINTENANCE_MIN, Maintenance, keep_alarm
from .messages import maintenance_text, notification, restored
from .mister_logic import MisterEffect, decide_mister, is_day
from .moon_logic import moon_track, real_moon
from .pump_logic import pump_wanted
from .topup_logic import TopUp, level_reading
from .co2_logic import decide_co2, ph_value
from .water_sensors import SensorConflict
from .watchdog_logic import (
    DEFAULT_STALE_MIN, FAN_LEARN_MIN, FAN_MIN_POWER_W, SENSOR_DIFF_LIMIT, ReportGaps, land_temp_plausible, limit_breached,
    overheat_active,
    FLAT_HOURS, FlatReadings, pump_no_power, sensor_alarms, sensor_difference, sensor_stale, water_temp_plausible,
)

_LOGGER = logging.getLogger(__name__)

PART_ERROR_MIN = 2  # an error in one part of the check has to last this long before the phones hear of it
OVERRIDE_MIN = 30  # hand switching pauses the automatic control of that device (default of "restore_min")
RESTORE_NOTE_MIN = 10  # a device switched back on later than this after the pause ended gets no message
WARM_SIDE_AFTER_MIN = 60  # the warm side must have reached its temperature this long after the sunrise
OVERHEAT_DELAY_MIN = 2  # air above the overheat limit for this long switches the light off
OVERHEAT_HYSTERESIS = 1.0  # the light comes back once the air is this much below the limit
PREVIEW_DEFAULT_S = 60  # light preview in time-lapse: length of the whole day
PREVIEW_MIN_S = 20
PREVIEW_MAX_S = 600
PREVIEW_STEP_S = 1  # the lamps get a new value every second during the preview
PREVIEW_KEEP = 2000  # what Control would have switched: kept over restarts, see export_state()
# warnings that only say "does not answer": not reported while Home Assistant starts, see _startup_silent()
STARTUP_SILENT = {"sensor_unavailable", "device_unavailable", "pump_unavailable", "level_sensor_lost", "co2_ph_lost"}


class Io(Protocol):
    def get(self, entity_id: str) -> Obs | None: ...
    async def call(self, domain: str, service: str, data: dict[str, Any]) -> None: ...
    async def notify(self, service: str, title: str, message: str) -> None: ...


def _num(obs: Obs | None) -> float | None:
    if obs is None or not obs.available:
        return None
    try:
        return float(obs.state)
    except (TypeError, ValueError):
        return None


def _t(value: Any, default: str) -> time:
    return time.fromisoformat(str(value or default))


def _list(v: Any) -> list[str]:
    if not v:
        return []
    return list(v) if isinstance(v, (list, tuple)) else [v]


@dataclass
class Snapshot:
    enabled: bool = False
    light_phase: str | None = None
    light_progress: float = 0.0
    heater_state: str | None = None
    uvb_hours: float = 0.0
    heater_setback: float = 0.0  # degrees the heater is lowered right now (night setback)
    water_temp: float | None = None
    land_warm: float | None = None  # warm side and cool side on land
    land_cool: float | None = None
    alarms: list[str] = field(default_factory=list)
    feeding: bool = False
    overheat: bool = False
    light_manual: str | None = None  # "on" / "off" = switched by hand, "hand" = changed outside the integration


class TankController:
    def __init__(self, data: dict[str, Any], io: Io, tank_name: str = "", lang: str = "en",
                 location: tuple[float, float] | None = None) -> None:
        self.data = data
        self.location = location  # (latitude, longitude) of the home, for the real moon
        self.io = io
        self.name = tank_name or data.get("name", "")
        self.lang = lang
        self.enabled = False
        self.starting = False  # Home Assistant just started and not every device answers yet, set by the runtime
        self.snapshot = Snapshot()

        notify = data.get("notifications") or {}
        self.delay = float(notify.get("alarm_delay_min", 15))
        self.notify_services = _list(notify.get("notify_services"))
        self.stale_min = float(notify.get("stale_min", DEFAULT_STALE_MIN))
        self.flat_hours = float(notify.get("humidity_flat_hours", FLAT_HOURS) or 0)
        self.restore_min = float(notify.get("restore_min") or OVERRIDE_MIN)

        mods = set(data.get("modules") or [])
        self.mods = mods
        self.timers = Timers()
        self.book = AlarmBook()
        self._override_until: dict[str, datetime] = {}
        self._socket_off_at: datetime | None = None  # the light's socket was switched off by hand
        self._hand_off: dict[str, datetime] = {}  # devices switched off by hand, and since when
        self._heater_latched = False
        self._mister_on_since: datetime | None = None
        self._mister_off_since: datetime | None = None
        self._mister_was_on = False  # it ran when the state was saved before a restart, see import_state()
        self._mister_runtime_alarm = False
        self._restarted: set[str] = set()
        self._overheat = False
        self._now: datetime | None = None
        self.preview: deque[dict[str, str]] = deque(maxlen=PREVIEW_KEEP)
        self._preview_sig: dict[str, str] = {}
        self.gaps = ReportGaps()  # how often each sensor reports by itself
        self._fan_effect = FanEffect()
        self._fan_pace = FanPace()
        self._fan_slot_own = False  # the fixed time started the fan (it was not running already)
        self._flat = FlatReadings()
        self._fan_humidity: bool | None = None  # does the fan follow a humidity sensor? (known from its last reading)
        self._mister_effect = MisterEffect()
        self._mister_on = False
        self._conflict = SensorConflict()  # water sensors that contradict each other
        self._part_errors: set[str] = set()  # parts of the check that fail right now, see _part()
        self._alarm_part: dict[str, str] = {}  # which part raised a warning, see _tick_warnings()
        self._fan_power_seen = False  # the fan's socket has measured its power at least once
        self._fixed_done: dict[str, str] = {}  # "fan" / "mister": the fixed run that was started last
        self._fixed_on: set[str] = set()  # devices that run because of a fixed time right now
        self.state_dirty = False  # something worth saving changed, see export_state()
        self.feeding_until: datetime | None = None
        self.light_manual: str | None = None  # "on" / "off": the light toggle was used, see toggle_light()
        self._manual_phase: str | None = None
        self._light_direct = False
        self.channels: dict[str, Any] | None = None  # white light / plant light by hand, see set_channels()
        self._lp: dict[str, Any] | None = None  # light preview in time-lapse, see start_light_preview()
        self.preview_ended = False  # the runtime restores the lamps after a preview while Control was off

        # UVB lamp: operating hours (kept over restarts) and a replacement reminder
        uv = data.get("uvb") or {}
        self.uvb: str | None = uv.get("uvb_entity") if "uvb" in mods else None
        self.uvb_start = float(uv.get("uvb_hours_start") or 0)
        self.uvb_hours = self.uvb_start
        self._uvb_last: datetime | None = None
        # maintenance: no device except the light is switched on until it ends by itself, see start_maintenance()
        self.maint = Maintenance()
        self._pumps_back: list[str] = []  # Control off: pumps still to be switched back on, see _bring_pumps_back()
        self._alarm_grace_until: datetime | None = None
        self.log_notes: list[tuple[str, str]] = []  # (kind, text) the runtime writes to the logbook
        self.topup: TopUp | None = None
        tu = data.get("topup") or {}
        if "topup" in mods and tu.get("topup_level_sensor"):
            self.topup = TopUp(tu)
        self._co2_ph_low = False
        self.wake_at: datetime | None = None  # the runtime ticks again at this time (end of a top-up run)

        self.light_ctl: LightControl | None = None
        light = data.get("light") or {}
        if "light" in mods and light.get("entity"):
            self.light_ctl = LightControl(
                int(light.get("stage", 1)), light["entity"], light.get("socket"),
                int(light.get("brightness_pct", 100)),
            )
            self.light_ctl.set_day_colour(
                light.get("day_color_mode"), light.get("day_kelvin"), light.get("day_rgb"), light.get("day_white_pct"))
            self.light_ctl.set_wave(light.get("wave_lights"), light.get("wave_reverse_sunset", True))
            self.light_cfg = light
            moon = light.get("moon_entity")
            wander = bool(light.get("moon_wander")) and bool(self.light_ctl.wave)
            if moon or wander:
                lc = self.light_ctl
                lc.moon_on_main = moon == lc.light and not wander
                lc.moon_pct = max(1, min(100, int(light.get("moon_brightness_pct") or 5)))
                rgb = light.get("moon_rgb") or [60, 90, 255]
                lc.moon_rgb = tuple(max(0, min(255, int(v))) for v in list(rgb)[:3])
        self._moon_fresh = False  # the moonlight lamp just came back, maybe at full brightness: no slow fade from there
        self.moon: str | None = None  # a separate moonlight lamp (the main lamp is handled by LightControl)
        if self.light_ctl and light.get("moon_entity") and light.get("moon_entity") != self.light_ctl.light \
                and not (light.get("moon_wander") and self.light_ctl.wave):  # wandering: the wave shows the moon
            self.moon = light["moon_entity"]

    # ------------------------------------------------------------ plumbing
    @staticmethod
    def _water_values(ids: list[str], get: Any) -> list[float]:
        """Readings of the water temperature sensors that can be used: unavailable and faulty ones are left out."""
        return [v for v in (_num(get(i)) for i in ids) if water_temp_plausible(v)]

    def set_enabled(self, value: bool) -> None:
        if value != self.enabled:
            if self._lp is not None:
                self.stop_light_preview()
            if not value:
                self._preview_sig.clear()  # a new comparison run starts
            # start clean: no pauses from switching that happened while Control was off (or before it was off)
            self._override_until.clear()
            self._hand_off.clear()
            if self.light_ctl:
                self.light_ctl.paused = False
        self.enabled = value
        self.snapshot.enabled = value

    # ------------------------------------------------------------ saved state
    def export_state(self) -> dict[str, Any]:
        """What has to survive a restart: the "would have switched" list, the learned sensor rhythm, whether the
        fan's power was ever measurable and when the mister ran last."""
        self.state_dirty = False
        return {
            "preview": list(self.preview),
            "preview_sig": dict(self._preview_sig),
            "gaps": self.gaps.data,
            "fan_power_learned": self._fan_power_seen,
            "fan_stuck_since": self._fan_effect.stuck_since.isoformat() if self._fan_effect.stuck_since else None,
            "fan_pace": self._fan_pace.export(),
            "flat": self._flat.export(),
            "mister_stuck_since": (
                self._mister_effect.stuck_since.isoformat() if self._mister_effect.stuck_since else None),
            "sensor_conflict": self._conflict.export(),
            "topup": self.topup.export() if self.topup else None,
            "uvb_hours": round(self.uvb_hours, 3),
            "uvb_start": self.uvb_start,
            "maintenance": self.maint.export(),
            "pumps_back": list(self._pumps_back),
            "mister_on": self._mister_on_since is not None or self._mister_was_on,
            "mister_off_since": self._mister_off_since.isoformat() if self._mister_off_since else None,
        }

    def import_state(self, saved: Any) -> None:
        if not isinstance(saved, dict):
            return
        self.preview.clear()
        self.preview.extend(e for e in saved.get("preview") or [] if isinstance(e, dict) and "ts" in e)
        self._preview_sig = dict(saved.get("preview_sig") or {})
        self.gaps = ReportGaps(saved.get("gaps") or {})
        # "fan_power_seen" (up to 0.4.1) could be set by one short start spike, so it is not taken over: a fan
        # that really is measurable is learned again at its next steady run
        self._fan_power_seen = bool(saved.get("fan_power_learned"))
        try:
            self._fan_effect.stuck_since = datetime.fromisoformat(saved["fan_stuck_since"])
        except (KeyError, TypeError, ValueError):
            self._fan_effect.stuck_since = None
        try:
            self._mister_effect.stuck_since = datetime.fromisoformat(saved["mister_stuck_since"])
        except (KeyError, TypeError, ValueError):
            self._mister_effect.stuck_since = None
        self._fan_pace.restore(saved.get("fan_pace"))
        self._flat.restore(saved.get("flat"))
        self._conflict.restore(saved.get("sensor_conflict"))
        self.maint.restore(saved.get("maintenance"))  # a restart does not end it, and its end time stays
        self._pumps_back = [str(e) for e in saved.get("pumps_back") or []]
        # the fan's wait after the mister and the mister's own pause go on over a restart
        self._mister_was_on = bool(saved.get("mister_on"))
        try:
            self._mister_off_since = datetime.fromisoformat(saved["mister_off_since"])
        except (KeyError, TypeError, ValueError):
            self._mister_off_since = None
        if self.topup:
            self.topup.restore(saved.get("topup"))
        # the hours carry on, unless the start value in the setup was changed (a lamp with known hours)
        if self.uvb and saved.get("uvb_start") == self.uvb_start and isinstance(saved.get("uvb_hours"), (int, float)):
            self.uvb_hours = max(0.0, float(saved["uvb_hours"]))

    def _record(self, domain: str, service: str, data: dict[str, Any]) -> None:
        """Control is off: remember what would have been switched (once per change of the wish per device)."""
        eid = str(data.get("entity_id", ""))
        sig_keys = {k: v for k, v in data.items() if k not in ("entity_id", "brightness_pct", "transition")}
        sig = f"{domain}.{service} {sorted(sig_keys.items())}"
        if self._preview_sig.get(eid) == sig:
            return
        self._preview_sig[eid] = sig
        extra = {k: v for k, v in data.items() if k not in ("entity_id", "transition")}
        text = f"{domain}.{service} {eid}" + (f" {extra}" if extra else "")
        ts = (self._now or datetime.now()).isoformat()
        self.preview.append({"ts": ts, "text": text})
        self.state_dirty = True

    def preview_note(self, text: str, now: datetime) -> None:
        """Control is off: note an action that is not a plain switching (for example the feeder) in the list."""
        self.preview.append({"ts": now.isoformat(), "text": text})
        self.state_dirty = True

    def set_light_value(self, key: str, value: Any) -> None:
        """Change light on, light off or day brightness while running (from the integration's own entities)."""
        if not self.light_ctl:
            return
        if key in ("on_time", "off_time"):
            v = value.isoformat() if isinstance(value, time) else str(value)
            self.light_cfg = {**self.light_cfg, key: v}
            self.data = {**self.data, "light": self.light_cfg}
        elif key == "brightness_pct":
            self.light_ctl.set_day_pct(float(value))
            self.light_cfg = {**self.light_cfg, key: self.light_ctl.day_pct}
            self.data = {**self.data, "light": self.light_cfg}

    def light_is_on(self) -> bool:
        lc = self.light_ctl
        if not lc:
            return False
        lamp = self.io.get(lc.light)
        return lamp is not None and lamp.available and lamp.is_on

    def toggle_light(self) -> str | None:
        """Switch the light by hand: off if it is on. If it is off during the light period, it goes back to what the
        schedule wants now (for example the right point of the sunrise). Off outside the light period: on with the
        day colour and brightness.

        A hand "on" lasts until the next phase of the schedule (for example until the sunset begins). A hand "off"
        lasts until the next "light on" of the schedule. `resume_light()` goes back to the schedule at once.
        The toggle also works while Control is off, because somebody asked for it."""
        if not self.light_ctl:
            return None
        if self._lp is not None:
            self.stop_light_preview()
        self.channels = None
        self.light_ctl.set_hand_mix(0, 0)
        if self.light_is_on():
            self.light_manual = "off"
        elif self.snapshot.light_phase not in (None, OFF):
            # off by hand during the light period: back to where the schedule is now (mid-sunrise, day, ...)
            self.resume_light()
            self._light_direct = True  # asked for by hand: switch it now, even while Control is off
            return "schedule"
        else:
            self.light_manual = "on"
        self._manual_phase = self.snapshot.light_phase
        self.light_ctl.paused = False
        self.light_ctl._last_key = None
        return self.light_manual

    def has_channels(self) -> bool:
        """White light and plant light as two lights: colour lamps (stage 3+) with an own day mix."""
        lc = self.light_ctl
        return bool(lc and lc.stage >= 3 and lc.day_mode == "color")

    def _colour_lamps(self) -> list[str]:
        lc = self.light_ctl
        if not lc:
            return []
        return [e for e in lc.wave if e != lc.light] + [lc.light] if lc.wave else [lc.light]

    def channel_state(self) -> dict[str, Any]:
        """White and plant light as they are now: {"white": pct, "plant": pct, "rgb": (r, g, b)}.

        After a hand change the values set by hand; otherwise read from the lamps (the first one that is on)."""
        lc = self.light_ctl
        rgb_default = tuple(lc.day_rgb) if lc else (255, 255, 255)
        if self.light_manual == "mix" and self.channels:
            return dict(self.channels)
        if self.light_manual == "off":
            return {"white": 0, "plant": 0, "rgb": rgb_default}
        for eid in self._colour_lamps():
            o = self.io.get(eid)
            if o is None or not o.available or not o.is_on:
                continue
            a = o.attrs
            bri = (a.get("brightness") if a.get("brightness") is not None else 255) / 255
            rgbw = a.get("rgbw_color")
            rgb = a.get("rgb_color")
            if rgbw and len(rgbw) >= 4:
                col, w = list(rgbw[:3]), rgbw[3]
            elif rgb and a.get("color_mode") not in ("color_temp", "white"):
                col, w = list(rgb[:3]), 0
            else:
                col, w = [0, 0, 0], 255  # colour temperature or white mode: all white
            peak = max(col)
            if peak == 0 and w == 0:
                continue  # a master without colour (WLED main switch): look at the segments
            return {
                "white": round(w / 255 * bri * 100),
                "plant": round(peak / 255 * bri * 100),
                "rgb": tuple(round(v / peak * 255) for v in col) if peak else rgb_default,
            }
        return {"white": 0, "plant": 0, "rgb": rgb_default}

    def set_channels(self, white: float | None = None, plant: float | None = None, rgb: Any = None) -> None:
        """White light or plant light switched by hand. Lasts like a hand toggle: until the next phase of the
        schedule, or until "back to schedule". Both at 0 = light off by hand."""
        lc = self.light_ctl
        if not lc:
            return
        cur = self.channel_state()
        new = {
            "white": max(0, min(100, round(cur["white"] if white is None else white))),
            "plant": max(0, min(100, round(cur["plant"] if plant is None else plant))),
            "rgb": tuple(rgb) if rgb else tuple(cur["rgb"]),
        }
        lc.paused = False
        if not new["white"] and not new["plant"]:
            self.channels = None
            lc.set_hand_mix(0, 0)
            self.light_manual = "off"
        else:
            self.channels = new
            lc.set_hand_mix(new["white"], new["plant"], new["rgb"])
            self.light_manual = "mix"
        self._manual_phase = self.snapshot.light_phase
        lc._last_key = None

    # ------------------------------------------------------------ light preview
    def start_light_preview(self, now: datetime, seconds: float = PREVIEW_DEFAULT_S) -> bool:
        """Play the light day on the real lamps in `seconds`: dark, sunrise (with the wave), day, sunset, dark.

        Asked for by hand, so it also runs while Control is off. Not while the light is off for overheating.
        Afterwards the light goes back to the schedule (Control on) or to how it was before (Control off, the
        runtime restores a snapshot)."""
        if not self.light_ctl or self._overheat:
            return False
        seconds = max(PREVIEW_MIN_S, min(PREVIEW_MAX_S, float(seconds or PREVIEW_DEFAULT_S)))
        self._lp = {"start": now, "seconds": seconds}
        self.preview_ended = False
        lc = self.light_ctl
        lc.paused = False
        lc.last_phase = None
        lc._last_key = None
        return True

    def stop_light_preview(self) -> None:
        if self._lp is None:
            return
        self._lp = None
        self.preview_ended = True
        lc = self.light_ctl
        if lc:
            lc.tick_transition_s = None
            lc.moon_fade_s = MOON_FADE_S
            lc.moon_idx, lc.moon_active = None, False
        self.resume_light()

    def preview_state(self, now: datetime) -> tuple[LightState, float] | None:
        """Where the preview is: (light state, fraction of the preview done), or None when it is over."""
        lp = self._lp
        if lp is None:
            return None
        f = (now - lp["start"]).total_seconds() / lp["seconds"]
        if f >= 1 or f < 0:
            return None
        if self._preview_has_moon():
            # 5 % dark, 35 % sunrise, 10 % day, 35 % sunset, 15 % moon (see _preview_tick)
            if f < 0.05 or f >= 0.85:
                return LightState(OFF, 0.0), f
            if f < 0.40:
                return LightState(SUNRISE, (f - 0.05) / 0.35), f
            if f < 0.50:
                return LightState(DAY, 1.0), f
            return LightState(SUNSET, (f - 0.50) / 0.35), f
        # 5 % dark, 40 % sunrise, 10 % day, 40 % sunset, 5 % dark
        if f < 0.05 or f >= 0.95:
            return LightState(OFF, 0.0), f
        if f < 0.45:
            return LightState(SUNRISE, (f - 0.05) / 0.4), f
        if f < 0.55:
            return LightState(DAY, 1.0), f
        return LightState(SUNSET, (f - 0.55) / 0.4), f

    def _preview_has_moon(self) -> bool:
        """The preview ends with the moon when moonlight is set up and not switched off."""
        lc, cfg = self.light_ctl, self.light_cfg if self.light_ctl else {}
        if not lc or (cfg.get("moon_mode") or "schedule") == "off":
            return False
        return bool((cfg.get("moon_wander") and lc.wave) or lc.moon_on_main or self.moon)

    async def _preview_tick(self, now: datetime, lamp: Obs | None, sock: Obs | None, get: Any) -> bool:
        lc = self.light_ctl
        ps = self.preview_state(now)
        if ps is None or lc is None:
            self.stop_light_preview()
            return False
        st, f = ps
        self.snapshot.light_phase, self.snapshot.light_progress = st.phase, st.progress
        moon = self._preview_has_moon()
        lc.ramp_s = self._lp["seconds"] * (0.35 if moon else 0.4)  # wave fades fit the shortened sunrise
        lc.tick_transition_s = 1
        lc.moon_fade_s = 1
        lc.paused = False
        # the moon at the end: wandering over the wave once, or the moon lamp / the main lamp in moon colour
        in_moon = moon and f >= 0.85 and f < 0.995
        lc.moon_idx, lc.moon_active, lc.moon_level = None, False, lc.moon_pct
        if in_moon:
            if self.light_cfg.get("moon_wander") and lc.wave:
                lc.moon_idx = max(0, min(len(lc.wave) - 1, int((f - 0.85) / 0.145 * len(lc.wave))))
            elif lc.moon_on_main:
                lc.moon_active = True
        for a in lc.step(st, lamp, sock, get):  # asked for by hand: switched even while Control is off
            await self.io.call(a.domain, a.service, a.data)
        if self.moon and not (self.light_cfg.get("moon_wander") and lc.wave):
            o = get(self.moon)
            if o is not None and o.available and o.is_on != in_moon:
                if in_moon and self.moon.startswith("light."):
                    data: dict[str, Any] = {"entity_id": self.moon, "brightness_pct": lc.moon_pct, "transition": 1}
                    if any(m in (o.attrs.get("supported_color_modes") or []) for m in ("rgb", "rgbw", "rgbww", "hs", "xy")):
                        data["rgb_color"] = list(lc.moon_rgb)
                    await self.io.call("light", "turn_on", data)
                else:
                    a = _switch_action(self.moon, in_moon)
                    await self.io.call(a.domain, a.service, a.data)
        self.wake_at = now + timedelta(seconds=PREVIEW_STEP_S)
        return True

    def resume_light(self) -> None:
        """Back to the schedule now: ends a hand toggle and a pause after a change outside the integration."""
        self.light_manual = None
        self._manual_phase = None
        self.channels = None
        if self.light_ctl:
            self.light_ctl.set_hand_mix(0, 0)
            self.light_ctl.paused = False
            self.light_ctl.last_phase = None  # as if a new phase had begun: send the scheduled state again
            self.light_ctl._last_key = None

    def _manual_over(self, phase: str) -> bool:
        """Has the schedule moved on far enough to end the hand toggle?"""
        if self.light_manual in ("on", "mix"):
            return self._manual_phase is not None and phase != self._manual_phase
        if self.light_manual == "off":
            was_lit = self._manual_phase not in (None, OFF)
            if phase == OFF:
                self._manual_phase = OFF  # remember the dark period: the next "light on" ends it
                return False
            return not was_lit
        return False

    # ------------------------------------------------------------ maintenance
    @property
    def maintenance(self) -> bool:
        return self.maint.active

    def _pumps(self) -> list[str]:
        return [p["pump_entity"] for p in self.data.get("pumps") or [] if p.get("pump_entity")]

    def start_maintenance(self, now: datetime, minutes: float | None = None) -> None:
        """Work on the tank: until the end the integration switches no device on, so what somebody switches off stays
        off. Switching off by the own rules goes on (hard cut-off of the heater, limits of the mister). The light is
        not affected, it follows its schedule. It always ends by itself. Started again while it runs: the time counts from now.

        Asked for by hand, so it also works while Control is off."""
        if not self.maintenance:
            on = [e for e in self._pumps()
                  if e in self._pumps_back or ((o := self.io.get(e)) is not None and o.available and o.is_on)]
            self.maint.start(now, minutes or MAINTENANCE_MIN, on)
        else:
            self.maint.start(now, minutes or MAINTENANCE_MIN, None)
        self.log_notes.append(("maintenance", maintenance_text("start", self.lang, until=self.maint.until)))
        self.state_dirty = True

    def stop_maintenance(self) -> None:
        """End it now; the next tick puts everything back."""
        self.maint.stop()

    async def _tick_maintenance(self, now: datetime) -> None:
        event = self.maint.check(now)
        if event is None:
            return
        self.state_dirty = True
        if event == "soon":
            text = maintenance_text("soon" if self.enabled else "soon_control_off", self.lang, until=self.maint.until)
        else:  # "timeout" | "stopped"
            # everything starts clean and follows the setup again: pauses and hand changes are over (not the light's)
            light = self._light_entities()
            self._override_until = {e: t for e, t in self._override_until.items() if e in light}
            self._hand_off = {e: t for e, t in self._hand_off.items() if e in light}
            # devices that are off, unplugged or without a sensor were normal until now: give them time to come back
            self._alarm_grace_until = now + timedelta(minutes=self.delay)
            if not self.enabled:
                # nobody would switch the pumps back on, and the fish need them: those that ran before run again
                self._pumps_back = list(self.maint.pumps_on)
            text = maintenance_text("end" if self.enabled else "end_control_off", self.lang)
            self.log_notes.append(("maintenance", text))
            self.maint.clear()
        if event != "stopped":  # ended by hand: whoever did that knows
            title = maintenance_text("title", self.lang, tank=self.name)
            for svc in self.notify_services:
                await self.io.notify(svc, title, text)

    async def _bring_pumps_back(self) -> None:
        """After a maintenance with Control off: try until each pump was really seen running. One that does not answer
        yet (still unplugged, Home Assistant just started) comes back as soon as it does."""
        if self.enabled or self.maintenance:
            self._pumps_back = []  # Control takes care of them, or the new maintenance does
        for eid in list(self._pumps_back):
            o = self.io.get(eid)
            if o is None or not o.available:
                continue
            if not o.is_on:
                await self.io.call("homeassistant", "turn_on", {"entity_id": eid})
            else:
                self._pumps_back.remove(eid)
                self.state_dirty = True

    def _light_entities(self) -> set[str]:
        """The lamps, their socket and the moonlight: they are not part of a maintenance."""
        lc = self.light_ctl
        return {e for e in (lc.light, lc.socket, *lc.wave, self.moon) if e} if lc else set()

    def _maintenance_alarm(self, key: str) -> bool:
        """Reported also during a maintenance: dangers, what was reported before, and everything about the light."""
        return (keep_alarm(key) or key in self.book.active or key.startswith("light_")
                or key.partition(":")[2] in self._light_entities())

    def _startup_silent(self, key: str) -> bool:
        """Not reported yet while Home Assistant starts: whatever only says that something does not answer. How long it
        has been gone counts on, so a real failure is reported right after the start. Dangers are never held back."""
        kind = key.partition(":")[0]
        if kind == "heater_sensor_lost":  # it says that the heater was switched off: only if that was not possible
            o = self.io.get((self.data.get("heater") or {}).get("entity"))
            return o is None or not o.available
        return kind in STARTUP_SILENT

    def feeding_active(self, now: datetime) -> bool:
        if self.feeding_until and now >= self.feeding_until:
            self.feeding_until = None
        return self.feeding_until is not None

    def start_feeding(self, now: datetime, minutes: float) -> None:
        """Feeding mode: pumps marked for it pause for a while, then continue by themselves."""
        self.feeding_until = now + timedelta(minutes=max(1, min(FEEDING_MODE_MAX, minutes)))

    def stop_feeding(self) -> None:
        self.feeding_until = None

    def note_external(self, entity_id: str, now: datetime) -> None:
        """Somebody switched a controlled device by hand (or another automation did).

        The device is left alone for `restore_min` minutes; one that was switched off then comes back on with a
        message. A change to the lamp itself pauses the light until the next phase (or "back to schedule"). Its socket
        coming on does not: the lamp then follows the schedule again, see note_socket_on().

        While Control is off nothing is paused: then every switching comes from somewhere else (an existing automation
        or a hand), and the "would have switched" list has to keep following the own rules to be comparable."""
        if not self.enabled:
            return
        lc = self.light_ctl
        o = self.io.get(entity_id)
        off = o is not None and o.state == "off"
        if off:
            self._hand_off.setdefault(entity_id, now)
        else:
            self._hand_off.pop(entity_id, None)
        if lc and (entity_id == lc.light or entity_id in lc.wave):
            lc.paused = True
            lc.end_start()
            return
        if lc and entity_id == lc.socket:
            if not off:
                self._override_until.pop(entity_id, None)
                return
            self._socket_off_at = now
        self._override_until[entity_id] = now + timedelta(minutes=self.restore_min)

    def note_socket_on(self, entity_id: str, now: datetime, cut: bool = True) -> None:
        """The light's socket is on again: whoever switched it, the lamp gets its scheduled state once it has started.

        `cut`: it was off before (False: it only did not answer)."""
        lc = self.light_ctl
        if not self.enabled or not lc or entity_id != lc.socket or entity_id in (lc.light, *lc.wave):
            return
        lc.note_power_on(now, cut)
        off_at, self._socket_off_at = self._socket_off_at, None
        if not self.moon:
            return
        self._moon_fresh = True
        until = self._override_until.get(self.moon)
        if off_at and until and until - timedelta(minutes=self.restore_min) >= off_at:
            self._override_until.pop(self.moon)  # it went off with the socket, not by hand
            self._hand_off.pop(self.moon, None)

    def note_lamp_start(self, entity_id: str, now: datetime) -> bool:
        """A lamp changed without a known origin. True if that is no hand: its socket is off or has just come on."""
        lc = self.light_ctl
        if not self.enabled or not lc or not lc.socket:
            return False
        lamp = entity_id == lc.light or entity_id in lc.wave
        if lc.starting(now) and (lamp or entity_id == self.moon):
            lc.note_start_report()
            self._moon_fresh = self._moon_fresh or entity_id == self.moon
            return True
        return lamp and entity_id != lc.socket and lc._socket_off(self.io.get(lc.socket))

    def note_returned(self, entity_id: str) -> None:
        """An entity answers again after it was unavailable: a lamp gets its scheduled state sent again."""
        if self.light_ctl:
            self.light_ctl.note_returned(entity_id)
        if entity_id == self.moon:
            self._moon_fresh = True

    def watched_entities(self) -> list[str]:
        d = self.data
        ids: list[str] = []
        light = d.get("light") or {}
        ids += [light.get("entity"), light.get("socket"), light.get("power_sensor"), light.get("moon_entity")]
        ids += _list(light.get("wave_lights"))
        for p in d.get("pumps") or []:
            ids += [p.get("pump_entity"), p.get("pump_power_sensor")]
        for key in ("fan", "heater", "mister"):
            m = d.get(key) or {}
            ids += [m.get("entity"), m.get("power_sensor"), m.get("trigger_sensor"), m.get("humidity_sensor"), m.get("reservoir_sensor")]
            ids += _list(m.get("temp_sensors"))
        s = d.get("sensors") or {}
        ids += _list(s.get("water_temp_sensors")) + [s.get("air_temp_sensor"), s.get("air_humidity_sensor"),
                                                s.get("land_warm_sensor"), s.get("land_cool_sensor")]
        if "feeding" in self.mods:
            ids.append((d.get("feeding") or {}).get("feeder_entity"))  # checked by the self-test
        if self.uvb:
            ids.append(self.uvb)
        if self.topup:
            tu = d.get("topup") or {}
            ids += [tu.get("topup_level_sensor"), tu.get("topup_pump"), tu.get("topup_overflow_sensor")]
            ids += _list(tu.get("topup_leak_sensors"))
        if "co2" in self.mods:
            co = d.get("co2") or {}
            ids += [co.get("co2_valve"), co.get("co2_ph_sensor")]
        return sorted({i for i in ids if i})

    def controlled_entities(self) -> list[str]:
        d = self.data
        ids: list[str] = []
        if self.light_ctl:
            ids += [self.light_ctl.light, self.light_ctl.socket] + list(self.light_ctl.wave) + [self.moon]
        ids += [p.get("pump_entity") for p in d.get("pumps") or []]
        ids += [(d.get(k) or {}).get("entity") for k in ("fan", "heater", "mister")]
        if self.topup:
            ids.append((d.get("topup") or {}).get("topup_pump"))
        if "co2" in self.mods:
            ids.append((d.get("co2") or {}).get("co2_valve"))
        return [i for i in ids if i]

    def _free(self, entity_id: str, now: datetime) -> bool:
        until = self._override_until.get(entity_id)
        if until and now < until:
            return False
        self._override_until.pop(entity_id, None)
        return True

    async def _apply(self, actions: list[Action]) -> None:
        for a in actions:
            if self.enabled:
                await self.io.call(a.domain, a.service, a.data)
                if a.service == "turn_on":
                    await self._note_restored(str(a.data.get("entity_id", "")))
            else:
                self._record(a.domain, a.service, a.data)

    def _device_name(self, entity_id: str) -> str:
        for p in self.data.get("pumps") or []:
            if p.get("pump_entity") == entity_id and p.get("pump_name"):
                return str(p["pump_name"])
        lc = self.light_ctl
        if lc and entity_id == lc.socket:
            return pick(("Licht-Steckdose", "Light socket", "Prise de l'éclairage", "Stopcontact van het licht"), self.lang)
        o = self.io.get(entity_id)
        return str((o.attrs.get("friendly_name") if o else None) or entity_id)

    async def _note_restored(self, entity_id: str) -> None:
        """The integration switched on a device that somebody had switched off by hand: tell the phones."""
        since = self._hand_off.pop(entity_id, None)
        now = self._now or datetime.now()
        if since is None:
            return
        minutes = (now - since).total_seconds() / 60
        if minutes > self.restore_min + RESTORE_NOTE_MIN:
            return  # switched on much later by its own rule (humidity, temperature): no "back on" message
        title, text = restored(self._device_name(entity_id), round(minutes), self.name, self.lang)
        for svc in self.notify_services:
            await self.io.notify(svc, title, text)

    async def _switch(self, entity_id: str, on: bool) -> None:
        if on and self.maintenance and entity_id not in self._light_entities():
            return  # maintenance: the devices do not come on by themselves
        await self._apply([_switch_action(entity_id, on)])

    async def _tick_co2(self, now: datetime, co: dict[str, Any], alarms: dict[str, dict[str, Any]]) -> None:
        get = self.io.get
        eid = co["co2_valve"]
        light = self.data.get("light") or {}
        if self.light_ctl:  # the light's own times (also when changed on the dashboard)
            on_raw, off_raw = self.light_cfg.get("on_time"), self.light_cfg.get("off_time")
        else:
            on_raw, off_raw = co.get("co2_on_time"), co.get("co2_off_time")
        on_t = _t(on_raw, "") if on_raw else None
        off_t = _t(off_raw, "") if off_raw else None
        ph_id = co.get("co2_ph_sensor")
        po = get(ph_id) if ph_id else None
        ph = ph_value(po.state if po else None, bool(po and po.available)) if ph_id else None
        dec = decide_co2(now, light_on=on_t, light_off=off_t, lead_min=float(co.get("co2_lead_min") or 0),
                         early_off_min=float(co.get("co2_early_off_min") or 0), ph_configured=bool(ph_id), ph=ph,
                         ph_min=float(co.get("co2_ph_min") or 0), was_ph_low=self._co2_ph_low)
        self._co2_ph_low = dec.reason == "ph_low"
        lost_min = self.timers.minutes("co2_ph_lost", dec.reason == "ph_lost", now)
        if "co2_ph_lost" in dec.alarms:
            if lost_min >= self.delay:
                alarms["co2_ph_lost"] = {"entity": ph_id}
        alarms.update({k: v for k, v in dec.alarms.items() if k != "co2_ph_lost"})
        o = get(eid)
        is_on = o.is_on if o and o.available else None
        if is_on is None:
            return
        if dec.want and not is_on and self._free(eid, now):
            await self._switch(eid, True)
        elif not dec.want and is_on:
            # night, low pH or no pH reading: closed also against a hand override (fish safety); in the window a
            # hand override is respected for its pause
            if dec.reason in ("night", "ph_low", "ph_lost", "invalid") or self._free(eid, now):
                await self._switch(eid, False)

    def _moon_window(self, now: datetime, phase: str) -> int:
        """Moonlight brightness wanted now in percent, 0 = off. Only while the day light is off.

        moon_mode "schedule" (default): own times, set brightness.
        "real": while the real moon is above the horizon here, brightness by its phase.
        "off": never.
        """
        cfg = self.light_cfg if self.light_ctl else {}
        if not (cfg.get("moon_entity") or (cfg.get("moon_wander") and self.light_ctl.wave)) or phase != OFF:
            return 0
        full = self.light_ctl.moon_pct
        mode = cfg.get("moon_mode") or "schedule"
        if mode == "off":
            return 0
        if mode == "real":
            if not self.location:
                return 0
            return real_moon(now, self.location[0], self.location[1], full)
        on, off = cfg.get("moon_on_time"), cfg.get("moon_off_time")
        if not on or not off:
            return 0
        return full if evaluate(now, _t(on, "20:30:00"), _t(off, "23:00:00"), 0).phase != OFF else 0

    @staticmethod
    def _night_setback(h: dict[str, Any], now: datetime) -> float:
        """Degrees the heater targets are lowered right now: the setting inside its night window, else 0."""
        try:
            sb = float(h.get("night_setback") or 0)
        except (TypeError, ValueError):
            return 0.0
        sb = max(0.0, min(5.0, sb))
        if not sb:
            return 0.0
        a, b = _t(h.get("setback_from"), "22:00:00"), _t(h.get("setback_to"), "07:00:00")
        m, ma, mb = now.hour * 60 + now.minute, a.hour * 60 + a.minute, b.hour * 60 + b.minute
        if ma == mb:
            return 0.0
        inside = ma <= m < mb if ma < mb else (m >= ma or m < mb)
        return sb if inside else 0.0

    def _moon_index(self, now: datetime, n: int) -> int | None:
        """Which of n wave lamps shows the wandering moon now: from the first (moonrise) to the last (moonset)."""
        cfg = self.light_cfg
        if (cfg.get("moon_mode") or "schedule") == "real":
            if not self.location:
                return None
            pos = moon_track(now, self.location[0], self.location[1])
            if pos is None:
                return None
        else:
            on, off = _t(cfg.get("moon_on_time"), "20:30:00"), _t(cfg.get("moon_off_time"), "23:00:00")
            start = now.replace(hour=on.hour, minute=on.minute, second=on.second, microsecond=0)
            if start > now:
                start -= timedelta(days=1)
            length = (datetime.combine(start.date(), off) - datetime.combine(start.date(), on)).total_seconds()
            if length <= 0:
                length += 86400
            pos = (now - start).total_seconds() / length
        return max(0, min(n - 1, int(pos * n)))

    async def _tick_moon(self, now: datetime, phase: str) -> None:
        """A separate moonlight lamp: on (dim, coloured if it can) in its window, off outside, never while overheating."""
        eid = self.moon
        o = self.io.get(eid)
        if o is None or not o.available:
            return
        if self._lp is not None and not self._overheat:
            return  # the light preview drives the moon lamp
        level = self._moon_window(now, phase) if not self._overheat else 0
        is_light = eid.startswith("light.")
        fresh, self._moon_fresh = self._moon_fresh, False
        fade = 0 if fresh and o.is_on else MOON_FADE_S
        if level and self._free(eid, now):
            cur = o.attrs.get("brightness")
            cur_pct = round(float(cur) * 100 / 255) if is_light and cur is not None else None
            if not o.is_on or (is_light and fresh) or (is_light and cur_pct is not None and abs(cur_pct - level) >= 2):
                if is_light:
                    data: dict[str, Any] = {"entity_id": eid, "brightness_pct": level, "transition": fade}
                    modes = o.attrs.get("supported_color_modes") or []
                    if any(m in modes for m in ("rgb", "rgbw", "rgbww", "hs", "xy")):
                        data["rgb_color"] = list(self.light_ctl.moon_rgb)
                    await self._apply([Action("light", "turn_on", data)])
                else:
                    await self._switch(eid, True)
        elif not level and o.is_on and (self._overheat or self._free(eid, now)):
            if is_light and not self._overheat:
                await self._apply([Action("light", "turn_off", {"entity_id": eid, "transition": fade})])
            else:
                await self._switch(eid, False)

    def reset_uvb(self) -> None:
        """A new UVB lamp: the hours start again at 0."""
        self.uvb_hours = 0.0  # uvb_start stays: it only marks a change of the setup value
        self.state_dirty = True

    def _tick_uvb(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        o = self.io.get(self.uvb)
        last, self._uvb_last = self._uvb_last, now
        if o is not None and o.available and o.is_on and last is not None:
            # count at most 5 minutes per tick: a restart or a long gap does not add hours that were not seen
            add = max(0.0, min(300.0, (now - last).total_seconds())) / 3600
            before = self.uvb_hours
            self.uvb_hours += add
            if int(before * 4) != int(self.uvb_hours * 4):
                self.state_dirty = True  # saved every quarter of an hour
        self.snapshot.uvb_hours = round(self.uvb_hours, 1)
        limit = float((self.data.get("uvb") or {}).get("uvb_replace_hours") or 3000)
        if self.uvb_hours >= limit:
            alarms["uvb_replace"] = {"hours": int(self.uvb_hours), "limit": int(limit)}

    def reset_topup(self) -> None:
        """Release the top-up after a lock (no rise, overflow, leak), once the cause was checked."""
        if self.topup:
            self.topup.reset()
            self.state_dirty = True

    async def _tick_topup(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        tu = self.data.get("topup") or {}
        get = self.io.get

        def wet(eid: str | None) -> bool:
            o = get(eid) if eid else None
            return bool(o and o.available and o.state == "on")

        lvl = get(tu["topup_level_sensor"])
        low, full = level_reading(
            lvl.state if lvl else None, bool(lvl and lvl.available),
            low_state=str(tu.get("topup_low_state") or "on"),
            fill_below=float(tu.get("topup_fill_below") or 0), full_above=float(tu.get("topup_full_above") or 0))
        pump = tu.get("topup_pump")
        po = get(pump) if pump else None
        pump_on = (po.is_on if po and po.available else None) if pump else None
        if self.maintenance and low and not pump_on:
            low = False  # no fill is started (the level is low because somebody works on the tank)
        leaks = [e for e in _list(tu.get("topup_leak_sensors")) if wet(e)]
        tu_obj = self.topup
        lock_before, since_before = tu_obj.lock, tu_obj.on_since
        dec = tu_obj.decide(now, pump_on=pump_on, low=low, full=full,
                            overflow=wet(tu.get("topup_overflow_sensor")), leak=bool(leaks), enabled=self.enabled)
        if tu_obj.lock != lock_before or tu_obj.on_since != since_before:
            self.state_dirty = True  # a lock and the start of a fill must survive a restart
        for key, params in dec.alarms.items():
            if key == "level_sensor_lost":
                # the pump is off at once; the warning waits for the alarm delay like every sensor warning
                if self.timers.minutes("topup_level_lost", True, now) >= self.delay:
                    alarms[key] = {"entity": tu["topup_level_sensor"]}
                continue
            alarms[key] = params
        if "level_sensor_lost" not in dec.alarms:
            self.timers.minutes("topup_level_lost", False, now)
        if "leak" in alarms:
            alarms["leak"] = {"entity": ", ".join(leaks)}
        if pump and dec.action:
            if dec.forced or dec.action == "off" or self._free(pump, now):
                await self._switch(pump, dec.action == "on")
        if dec.wake_at and (self.wake_at is None or dec.wake_at < self.wake_at):
            self.wake_at = dec.wake_at
        if self.day_tick(now):
            self.state_dirty = True

    def day_tick(self, now: datetime) -> bool:
        """Save the top-up day counter now and then (every 5 minutes of run time is enough)."""
        tu = self.topup
        if not tu:
            return False
        mark = int(tu.day_s // 300)
        if mark != getattr(self, "_topup_mark", None):
            self._topup_mark = mark
            return True
        return False

    def _device_alarms(self, now: datetime) -> dict[str, dict[str, Any]]:
        """Switched devices that do not answer (unavailable) for longer than the alarm delay."""
        d = self.data
        get = self.io.get
        devices: list[tuple[str, str, str]] = []  # (alarm kind, entity, name)
        lc = self.light_ctl
        if lc:
            sock = get(lc.socket) if lc.socket else None
            if lc.socket:
                devices.append(("device_unavailable", lc.socket, ""))
            # a lamp behind a socket that is off cannot answer, that is fine
            if not lc.socket or (sock is not None and sock.is_on):
                devices.append(("device_unavailable", lc.light, ""))
            else:
                self.timers.minutes(f"device:{lc.light}", False, now)
        for p in d.get("pumps") or []:
            if p.get("pump_entity"):
                devices.append(("pump_unavailable", p["pump_entity"], p.get("pump_name") or ""))
        for key in ("heater", "mister", "fan"):
            m = d.get(key) or {}
            if key in self.mods and m.get("entity"):
                devices.append(("device_unavailable", m["entity"], m.get("name") or ""))
        if self.topup and (d.get("topup") or {}).get("topup_pump"):
            devices.append(("device_unavailable", d["topup"]["topup_pump"], ""))
        if self.moon:
            devices.append(("device_unavailable", self.moon, ""))
        if "co2" in self.mods and (d.get("co2") or {}).get("co2_valve"):
            devices.append(("device_unavailable", d["co2"]["co2_valve"], ""))
        out: dict[str, dict[str, Any]] = {}
        seen: set[str] = set()
        for kind, eid, name in devices:
            if eid in seen:
                continue
            seen.add(eid)
            o = get(eid)
            gone = o is None or not o.available
            minutes = self.timers.minutes(f"device:{eid}", gone, now)
            if gone and minutes >= self.delay:
                label = name or (o.attrs.get("friendly_name") if o else None) or eid
                out[f"{kind}:{eid}"] = {"name": label, "minutes": int(minutes)}
        return out

    def _lost_sensor(self, eid: str | None, value: float | None, now: datetime, alarms: dict[str, dict[str, Any]]) -> float:
        """Minutes the sensor of a rule has given no usable number. Warns also when it is not in the module Sensors."""
        if not eid:
            return 0.0
        minutes = self.timers.minutes(f"rule_sensor:{eid}", value is None, now)
        if value is None and minutes >= self.delay:
            alarms.setdefault(f"sensor_unavailable:{eid}", {"entity": eid, "minutes": int(minutes)})
        return minutes if value is None else -1.0

    def _humidity_ids(self) -> list[str]:
        """Every humidity sensor of the tank, whichever module it was chosen in."""
        d = self.data
        ids = []
        if "sensors" in self.mods:
            ids.append((d.get("sensors") or {}).get("air_humidity_sensor"))
        if "mister" in self.mods:
            ids.append((d.get("mister") or {}).get("humidity_sensor"))
        fan_id = (d.get("fan") or {}).get("trigger_sensor")
        if "fan" in self.mods and fan_id:
            o = self.io.get(fan_id)
            attrs = (o.attrs if o else None) or {}
            if attrs.get("device_class") == "humidity" or attrs.get("unit_of_measurement") == "%":
                ids.append(fan_id)
        return list(dict.fromkeys(x for x in ids if x))

    def _warm_side_due(self, now: datetime) -> bool:
        """Must the warm side be warm now? At night it may cool down, and in the morning it needs time to warm up.

        Taken from the schedule and not from a timer, so a restart changes nothing. Without the light module: always."""
        if not self.light_ctl:
            return True
        cfg, lc = self.light_cfg, self.light_ctl
        ramp = int(cfg.get("ramp_min", 60) or 0) if lc.stage >= 2 or lc.wave else 0
        on, off = _t(cfg.get("on_time"), "08:00:00"), _t(cfg.get("off_time"), "16:00:00")
        return all(evaluate(t, on, off, ramp).phase == DAY for t in (now, now - timedelta(minutes=WARM_SIDE_AFTER_MIN)))

    def _tick_gradient(self, now: datetime, s: dict[str, Any], alarms: dict[str, dict[str, Any]]) -> None:
        """Warm and cool side on land. The gradient is lost when the warm side is too cold (nowhere to warm up) or the
        cool side too warm (nowhere to cool down). Only warns, switches nothing; one sensor alone works, too."""
        snap = self.snapshot
        vals: dict[str, float | None] = {}
        for side in ("warm", "cool"):
            sid = s.get(f"land_{side}_sensor")
            raw = _num(self.io.get(sid)) if sid else None
            ok = land_temp_plausible(raw)
            vals[side] = raw if ok else None
            if sid:
                bad = raw is not None and not ok
                if self.timers.minutes(f"implausible_land:{sid}", bad, now) >= self.delay and bad:
                    alarms[f"land_sensor_implausible:{sid}"] = {"entity": sid, "value": raw}
        snap.land_warm, snap.land_cool = vals["warm"], vals["cool"]
        for key, value, limit, below, due in (
            ("land_warm_low", snap.land_warm, s.get("land_warm_alarm_below"), True, self._warm_side_due(now)),
            ("land_cool_high", snap.land_cool, s.get("land_cool_alarm_above"), False, True),
        ):
            active = self.book.active.get(key)
            if not due:
                self.timers.minutes(key, False, now)
                self.book.drop(key)  # evening: not "resolved", just not checked until tomorrow
                continue
            if value is None and active:
                alarms[key] = active  # the sensor failed (own warning): that does not resolve this one
                continue
            cond = limit_breached(value, limit, below, active is not None, 0.5)
            if self.timers.minutes(key, cond, now) >= self.delay and cond:
                alarms[key] = {"value": value, "limit": float(limit)}

    # ---------------------------------------------------------------- tick
    async def tick(self, now: datetime) -> None:
        alarms: dict[str, dict[str, Any]] = {}
        self._now = now
        self.wake_at = None
        self.snapshot.enabled = self.enabled
        mods, d, get = self.mods, self.data, self.io.get

        async def maintenance() -> None:
            await self._tick_maintenance(now)
            await self._bring_pumps_back()

        # each part on its own: an error in one of them must never keep the others from working
        await self._part("maintenance", maintenance(), now, alarms)
        if self.light_ctl:
            await self._part("light", self._tick_light(now, alarms), now, alarms)
        await self._part("sensors", self._tick_sensors(now, alarms), now, alarms)
        if "heater" in mods and (d.get("heater") or {}).get("entity"):
            await self._part("heater", self._tick_heater(now, alarms), now, alarms)
        feeding = self.feeding_active(now)
        self.snapshot.feeding = feeding
        for p in d.get("pumps") or []:
            await self._part(f"pump:{p.get('pump_entity')}", self._tick_pump(now, alarms, p, feeding), now, alarms)
        # the mister before the fan: it has priority, and the fan has to know what it does right now
        mo = get((d.get("mister") or {}).get("entity") or "") if "mister" in mods else None
        self._mister_on = bool(mo and mo.available and mo.is_on)
        if "mister" in mods and (d.get("mister") or {}).get("entity"):
            await self._part("mister", self._tick_mister(now, alarms), now, alarms)
        if "fan" in mods and (d.get("fan") or {}).get("entity"):
            await self._part("fan", self._tick_fan(now, alarms), now, alarms)
        if self.uvb:
            await self._part("uvb", self._call_sync(self._tick_uvb, now, alarms), now, alarms)
        if self.topup:
            await self._part("topup", self._tick_topup(now, alarms), now, alarms)
        co = d.get("co2") or {}
        if "co2" in mods and co.get("co2_valve"):
            await self._part("co2", self._tick_co2(now, co, alarms), now, alarms)
        await self._tick_warnings(now, alarms)

    @staticmethod
    async def _call_sync(fn: Any, *args: Any) -> None:
        fn(*args)

    async def _part(self, part: str, work: Any, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        """Run one part of the check. An unexpected error stays in this part: it is logged, reported to the phones
        when it lasts, and a device that could do harm without supervision is switched off."""
        failed, before = False, set(alarms)
        try:
            await work
        except Exception:  # noqa: BLE001 - whatever it is, the other devices have to go on
            failed = True
            if part not in self._part_errors:  # once, not every 30 seconds
                self._part_errors.add(part)
                _LOGGER.exception("Aquaterra Pilot: the part %s failed, everything else goes on", part)
        if not failed:
            self._part_errors.discard(part)
        self._alarm_part.update({key: part for key in alarms if key not in before})
        minutes = self.timers.minutes(f"part:{part}", failed, now)
        if not failed or minutes < PART_ERROR_MIN:
            return
        alarms[f"part_error:{part}"] = {"part": part}
        try:
            await self._part_fail_safe(part, minutes)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Fail-safe of %s failed", part, exc_info=True)

    async def _part_fail_safe(self, part: str, minutes: float) -> None:
        """Nobody watches this device any more. The heater gets the alarm delay, as if all its sensors had failed."""
        cfg = self.data.get(part) or {}
        eid = {"mister": cfg.get("entity"), "fan": cfg.get("entity"), "heater": cfg.get("entity"),
               "topup": cfg.get("topup_pump"), "co2": cfg.get("co2_valve")}.get(part)
        if part == "heater" and (int(cfg.get("stage", 1)) < 3 or minutes < self.delay):
            return  # types 1 and 2 are regulated by the heater's own thermostat
        if part == "fan" and self._fan_humidity is False:
            return  # it cools by temperature: better on than off
        o = self.io.get(eid) if eid else None
        if o is not None and o.available and o.is_on:
            await self._switch(eid, False)

    async def _tick_light(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        snap, d, get = self.snapshot, self.data, self.io.get
        s = d.get("sensors") or {}
        air_id = s.get("air_temp_sensor")
        air = _num(get(air_id)) if air_id else None
        if self.light_ctl:
            lc = self.light_ctl
            cfg = self.light_cfg
            ramp = int(cfg.get("ramp_min", 60) or 0) if lc.stage >= 2 or lc.wave else 0
            lc.ramp_s = ramp * 60
            st = evaluate(now, _t(cfg.get("on_time"), "08:00:00"), _t(cfg.get("off_time"), "16:00:00"), ramp)
            snap.light_phase, snap.light_progress = st.phase, st.progress
            # overheat protection: the light goes off while the air is too warm, also against a hand override
            limit = float(cfg.get("overheat_above") or 0)
            was = self._overheat
            hot_now = bool(limit) and bool(air_id) and overheat_active(air, limit, was, OVERHEAT_HYSTERESIS)
            hot_min = self.timers.minutes("overheat", hot_now, now)
            self._overheat = hot_now and (was or hot_min >= OVERHEAT_DELAY_MIN)
            snap.overheat = self._overheat
            if self._overheat:
                if self._lp is not None:
                    self.stop_light_preview()  # too warm: the light goes off, no preview
                alarms["light_overheat"] = {"value": air if air is not None else limit, "limit": limit}
                for eid in [lc.light] + [w for w in lc.wave if w != lc.light] + ([self.moon] if self.moon else []):
                    lamp = get(eid)
                    if lamp is not None and lamp.available and lamp.is_on:
                        await self._apply([_switch_action(eid, False)])
            else:
                if was:
                    lc.last_phase = None  # back to the schedule, as if a new phase had begun
                lc.now = now
                moon_now = self._moon_window(now, st.phase)
                lc.moon_level = moon_now
                # moonlight on the main lamp: not while it is off by hand, not during a preview
                lc.moon_active = bool(moon_now) and lc.moon_on_main and self.light_manual != "off" and self._lp is None
                # the moon wandering over the wave: one lamp/segment, by the real moon or through the own times
                lc.moon_idx = None
                if moon_now and lc.wave and cfg.get("moon_wander") and self.light_manual not in ("off", "on", "mix") \
                        and self._lp is None:
                    lc.moon_active = False
                    lc.moon_idx = self._moon_index(now, len(lc.wave))
                lamp = get(lc.light)
                sock = get(lc.socket) if lc.socket else None
                previewing = self._lp is not None and await self._preview_tick(now, lamp, sock, get)
                if not previewing and self.light_manual and self._manual_over(st.phase):
                    self.resume_light()
                if previewing:
                    pass  # the time-lapse drives the lamps, see start_light_preview()
                elif self.light_manual:
                    forced = LightState(DAY, 1.0) if self.light_manual in ("on", "mix") else LightState(OFF, 0.0)
                    acts = lc.step(forced, lamp, sock, get)
                    # asked for by hand: switched even while Control is off
                    for a in acts:
                        await self.io.call(a.domain, a.service, a.data)
                elif lc.socket and sock is not None and not sock.is_on and not self._free(lc.socket, now):
                    pass  # the socket was switched off by hand: it comes back after the pause, with a message
                elif self._light_direct:
                    self._light_direct = False
                    for a in lc.step(st, lamp, sock, get):
                        await self.io.call(a.domain, a.service, a.data)
                else:
                    await self._apply(lc.step(st, lamp, sock, get))

            snap.light_manual = self.light_manual or ("hand" if lc.paused else None)
            if self.moon:
                await self._tick_moon(now, st.phase)

    async def _tick_sensors(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        snap, d, get = self.snapshot, self.data, self.io.get
        s = d.get("sensors") or {}
        air_id = s.get("air_temp_sensor")
        air = _num(get(air_id)) if air_id else None
        water_ids = _list(s.get("water_temp_sensors")) or _list((d.get("heater") or {}).get("temp_sensors"))
        # each sensor on its own: a missing or faulty one is left out and the others carry on (with a warning)
        water_vals = self._water_values(water_ids, get)
        snap.water_temp = round(sum(water_vals) / len(water_vals), 2) if water_vals else None
        land_ids = [x for x in (s.get("land_warm_sensor"), s.get("land_cool_sensor")) if x]
        sensor_ids = list(dict.fromkeys(
            water_ids + [x for x in (s.get("air_temp_sensor"), s.get("air_humidity_sensor")) if x] + land_ids))
        unavailable = {}
        for sid in sensor_ids:
            o = get(sid)
            gone = o is None or not o.available
            minutes = self.timers.minutes(f"unavail:{sid}", gone, now)
            if gone:  # with an alarm delay of 0, "0 minutes" of a working sensor must not count
                unavailable[sid] = minutes
        alarms.update(sensor_alarms(unavailable, self.delay))
        # "no readings": each sensor against its own rhythm (slow sensors that only send on a change are fine),
        # reported only after the alarm delay like every other warning
        for sid in sensor_ids:
            o = get(sid)
            seen = getattr(o, "last_seen", None) if o and o.available else None
            if self.gaps.observe(sid, seen, now):
                self.state_dirty = True
            age = (now - seen).total_seconds() / 60.0 if seen else None
            limit = self.gaps.limit(sid, self.stale_min, now) if self.stale_min else 0
            stale = sensor_stale(age, limit)
            if stale and self.timers.minutes(f"stale:{sid}", True, now) >= self.delay:
                alarms[f"sensor_stale:{sid}"] = {"entity": sid, "minutes": int(age or 0)}
            elif not stale:
                self.timers.minutes(f"stale:{sid}", False, now)
        heater_ids = _list((d.get("heater") or {}).get("temp_sensors"))
        for sid in dict.fromkeys(water_ids + heater_ids):
            raw = _num(get(sid))
            bad = raw is not None and not water_temp_plausible(raw)
            if self.timers.minutes(f"implausible:{sid}", bad, now) >= self.delay and bad:
                alarms[f"sensor_implausible:{sid}"] = {"entity": sid, "value": raw}
        diff = sensor_difference(water_vals)
        if diff is not None and diff >= SENSOR_DIFF_LIMIT:
            alarms["sensor_diff"] = {"diff": diff}

        # ---- limits of the air (land part): only with a sensor and a limit (0 or empty = off)
        hum_id = s.get("air_humidity_sensor")
        hum = _num(get(hum_id)) if hum_id else None
        for key, value, limit, below, margin in (
            ("air_temp_low", air, s.get("air_temp_alarm_below"), True, 0.5),
            ("air_temp_high", air, s.get("air_temp_alarm_above"), False, 0.5),
            ("humidity_low", hum, s.get("humidity_alarm_below"), True, 2.0),
            ("water_temp_high", snap.water_temp, s.get("water_temp_alarm_above"), False, 0.3),
        ):
            cond = limit_breached(value, limit, below, key in self.book.active, margin)
            if self.timers.minutes(key, cond, now) >= self.delay and cond:
                alarms[key] = {"value": value, "limit": float(limit)}

        # ---- humidity that does not move for hours: a drop of water on the sensor, or it is stuck
        for sid in self._humidity_ids():
            if self._flat.observe(sid, _num(get(sid)), now):
                self.state_dirty = True
            hours = self._flat.hours(sid, now)
            if self.flat_hours and hours >= self.flat_hours and _num(get(sid)) is not None:
                alarms[f"humidity_flat:{sid}"] = {"entity": sid, "hours": int(hours), "value": self._flat.value(sid)}

        # ---- temperature gradient on land
        self._tick_gradient(now, s, alarms)

        # ---- switched devices that do not answer
        alarms.update(self._device_alarms(now))

    async def _tick_heater(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        snap, d, get = self.snapshot, self.data, self.io.get
        h = d.get("heater") or {}
        if "heater" in self.mods and h.get("entity"):
            eid = h["entity"]
            o = get(eid)
            is_on = o.is_on if o and o.available else None
            stage = int(h.get("stage", 1))
            temp = snap.water_temp if stage >= 3 else None
            temp_ids = _list(h.get("temp_sensors"))
            if stage >= 3 and temp_ids:
                tv = self._water_values(temp_ids, get)
                temp = round(sum(tv) / len(tv), 2) if tv else None
            high = temp
            if stage >= 3 and self.data.get("tank_type") != "terrarium":
                # sensors that contradict each other: no average. (In a terrarium warm and cool spots are normal.)
                tv = self._water_values(temp_ids or _list((d.get("sensors") or {}).get("water_temp_sensors")), get)
                before = self._conflict.export()
                rd = self._conflict.resolve(tv, float(h.get("hard_off_above", 26.0)))
                temp, high = rd.temp, rd.high
                if rd.conflict:
                    alarms["sensor_diff"] = {"diff": rd.diff, "heater": True}
                if self._conflict.export() != before:
                    self.state_dirty = True
            power = _num(get(h["power_sensor"])) if h.get("power_sensor") else None
            min_power = float(h.get("min_power_w", 5))
            no_power = self.timers.minutes("heater_power", bool(is_on) and power is not None and power < min_power, now)
            no_sensor = self.timers.minutes("heater_sensor", stage >= 3 and temp is None, now)
            # night setback only in a terrarium (air/ground heating); water stays constant
            sb = self._night_setback(h, now) if stage >= 3 and self.data.get("tank_type") == "terrarium" else 0.0
            snap.heater_setback = sb
            dec = decide_heater(
                stage, is_on=is_on, temp=temp, high=high, power=power,
                on_below=float(h.get("on_below", 22.0)) - sb, off_above=float(h.get("off_above", 23.0)) - sb,
                hard_off=float(h.get("hard_off_above", 26.0)), alarm_below=float(h.get("alarm_below", 19.0)) - sb,
                min_power=min_power, latched=self._heater_latched,
                no_sensor_min=no_sensor, no_power_min=no_power, delay_min=self.delay,
            )
            self._heater_latched = dec.latched
            snap.heater_state = dec.state
            if self.data.get("tank_type") == "terrarium":
                for p in dec.alarms.values():
                    p["land"] = True  # the texts say "temperature", not "water temperature"
            alarms.update(dec.alarms)
            if dec.action:
                # the hard cut-off and the sensor fail-safe ignore hand overrides
                forced = dec.state == "cutoff" or "heater_sensor_lost" in dec.alarms
                if forced or self._free(eid, now):
                    await self._switch(eid, dec.action == "on")

    async def _tick_pump(self, now: datetime, alarms: dict[str, dict[str, Any]], p: dict[str, Any], feeding: bool) -> None:
        """Run always or in a cycle, pause while feeding, watchdog with power measurement."""
        get = self.io.get
        eid = p.get("pump_entity")
        if not eid:
            return
        o = get(eid)
        is_on = o.is_on if o and o.available else None
        want = pump_wanted(p, now, feeding)
        if not want:
            self.timers.minutes(f"pump:{eid}", False, now)
            self.timers.minutes(f"pump_off:{eid}", False, now)
            self._restarted.discard(eid)
            if is_on and self._free(eid, now):
                await self._switch(eid, False)
            return
        power = _num(get(p["pump_power_sensor"])) if p.get("pump_power_sensor") else None
        weak = bool(is_on) and power is not None and power < 1.0
        low = self.timers.minutes(f"pump:{eid}", weak, now)
        if pump_no_power(is_on, power, low, self.delay):
            if eid not in self._restarted and self.enabled and not self.maintenance and self._free(eid, now):
                self._restarted.add(eid)
                await self.io.call("homeassistant", "turn_off", {"entity_id": eid})
                await self.io.call("homeassistant", "turn_on", {"entity_id": eid})
                self.timers.minutes(f"pump:{eid}", False, now)  # start the delay again
            else:
                alarms[f"pump_no_power:{eid}"] = {"name": p.get("pump_name", eid), "power": power or 0.0}
        else:
            if not weak:
                self._restarted.discard(eid)
            # it should run, was told so and still reports "off": nobody may count on it
            wanted = is_on is False and self.enabled and not self.maintenance and self._free(eid, now)
            off_min = self.timers.minutes(f"pump_off:{eid}", wanted, now)
            if wanted and off_min >= max(self.delay, 1):
                alarms[f"pump_stays_off:{eid}"] = {"name": p.get("pump_name") or eid, "minutes": int(off_min)}
            if is_on is False and self._free(eid, now):
                await self._switch(eid, True)

    async def _tick_mister(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        d, get = self.data, self.io.get
        s = d.get("sensors") or {}
        m = d.get("mister") or {}
        if self._mister_off_since and self._mister_off_since > now:
            self._mister_off_since = now  # the clock was set back: do not wait longer than set
        if "mister" in self.mods and m.get("entity"):
            eid = m["entity"]
            o = get(eid)
            is_on = o.is_on if o and o.available else None
            self._mister_on = bool(is_on)  # it runs, or has just been switched (on or off) in this check
            if is_on:
                self._mister_was_on = False
                if self._mister_on_since is None:
                    self._mister_on_since = now
                    self.state_dirty = True
            elif is_on is False:
                # just went off, or some time during a restart (when exactly is unknown: count from now)
                if self._mister_on_since is not None or self._mister_was_on:
                    self._mister_off_since = now
                    self._mister_on_since = None
                    self._mister_was_on = False
                    self.state_dirty = True
                elif self._mister_off_since is None:
                    self._mister_off_since = now - timedelta(days=1)  # unknown: assume long ago
            humidity_id = m.get("humidity_sensor") or s.get("air_humidity_sensor")
            running = (now - self._mister_on_since).total_seconds() / 60 if self._mister_on_since else 0.0
            paused = (now - self._mister_off_since).total_seconds() / 60 if self._mister_off_since else 9999.0
            action, reason = decide_mister(
                is_on=is_on, humidity=_num(get(humidity_id)) if humidity_id else None, now=now.time(),
                day_start=_t(m.get("day_start"), "07:00:00"), night_start=_t(m.get("night_start"), "21:00:00"),
                day_on_below=float(m.get("day_on_below", 70)), day_off_above=float(m.get("day_off_above", 85)),
                night_on_below=float(m.get("night_on_below", 80)), night_off_above=float(m.get("night_off_above", 95)),
                running_min=running, since_off_min=paused,
                max_runtime_min=float(m.get("max_runtime_min", 10)), min_pause_min=float(m.get("min_pause_min", 10)),
            )
            # the humidity does not rise although it sprays: no endless spraying (fixed times go on)
            hum = _num(get(humidity_id)) if humidity_id else None
            self._lost_sensor(humidity_id, hum, now, alarms)
            eff, before = self._mister_effect, self._mister_effect.stuck_since
            day = is_day(now.time(), _t(m.get("day_start"), "07:00:00"), _t(m.get("night_start"), "21:00:00"))
            eff.watch(is_on=is_on, humidity=hum,
                      on_below=float(m.get("day_on_below", 70) if day else m.get("night_on_below", 80)))
            if action == "on" and eff.locked(now):
                action = None
            # a fan run of a set length dries the sensor: spraying on that reading would cut the run short. Fixed
            # times of the mister do not wait.
            f = d.get("fan") or {}
            if "fan" in self.mods and f.get("entity"):
                fan = get(f["entity"])
                if self._fan_pace.update(now, fan.is_on if fan and fan.available else None):
                    self.state_dirty = True
                if action == "on" and self._fan_pace.holds_mister(now, float(f.get("run_min") or 0)):
                    action = None
            # fixed times: spray at set times for a few minutes, even when the humidity is fine (moss on land)
            slot = active_slot(now, parse_times(m.get("fixed_times")) or [], float(m.get("fixed_run_min") or 0))
            if slot and self._fixed_done.get("mister") != slot:
                if is_on is not None and self._free(eid, now) and not self.maintenance:
                    self._fixed_done["mister"] = slot
                    self._fixed_on.add("mister")
                    action, reason = (None if is_on else "on"), "fixed"
            elif "mister" in self._fixed_on:
                if slot:
                    action, reason = None, "fixed"  # not ended by the humidity or the run-time limit
                else:
                    self._fixed_on.discard("mister")
                    action, reason = ("off", "fixed_end") if is_on else (None, None)
            if reason == "runtime":
                self._mister_runtime_alarm = True
                if self.enabled:
                    eff.run_limit_reached(now, running)
            elif reason == "target":
                self._mister_runtime_alarm = False
            if eff.stuck_since != before:
                self.state_dirty = True
            if eff.stuck_since:
                alarms["mister_no_effect"] = {"entity": humidity_id, "value": hum if hum is not None else 0.0}
            elif self._mister_runtime_alarm:
                alarms["mister_runtime"] = {"minutes": int(m.get("max_runtime_min", 10))}
            # water reservoir: empty for a minute (not just a wave sloshing) -> warning, mister off and kept off
            if m.get("reservoir_sensor"):
                ro = get(m["reservoir_sensor"])
                low, _full = level_reading(
                    ro.state if ro else None, bool(ro and ro.available),
                    low_state=str(m.get("reservoir_empty_state") or "on"),
                    fill_below=float(m.get("reservoir_min") or 0), full_above=0)
                if self.timers.minutes("reservoir_empty", bool(low), now) >= 1 and low:
                    alarms["mister_reservoir_empty"] = {}
                    self._fixed_on.discard("mister")
                    action, reason = ("off", "reservoir") if is_on else (None, "reservoir")
            if action == "on" and self.maintenance:
                action = None
            if action and (reason in ("runtime", "no_reading", "fixed_end", "reservoir") or self._free(eid, now)):
                await self._switch(eid, action == "on")
                self._mister_on = self._mister_on or (self.enabled and action == "on")
                if self.enabled:  # with Control off nothing was switched: only what the device reports counts
                    self._mister_off_since = now if action == "off" else self._mister_off_since
                    self._mister_on_since = now if action == "on" else None
                    self.state_dirty = True

    async def _tick_fan(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        d, get = self.data, self.io.get
        m = d.get("mister") or {}
        mister_on = self._mister_on
        f = d.get("fan") or {}
        if "fan" in self.mods and f.get("entity"):
            o = get(f["entity"])
            is_on = o.is_on if o and o.available else None
            act = None
            value = _num(get(f["trigger_sensor"])) if f.get("trigger_sensor") else None
            if f.get("trigger_sensor"):
                act = decide_fan(
                    is_on=is_on, value=value,
                    on_above=float(f.get("on_above", 80)), off_below=float(f.get("off_below", 70)),
                )
            if self._fan_pace.update(now, is_on):
                self.state_dirty = True
            # runs of a set length: the sensor only starts them, the clock ends them. Without a sensor: in turn
            run_min = float(f.get("run_min") or 0)
            pause_min = float(f.get("min_pause_min", MIN_PAUSE_MIN) or 0)
            if run_min:
                wanted = not f.get("trigger_sensor") or (value is not None and value >= float(f.get("on_above", 80)))
                act = self._fan_pace.timed(now, is_on, wanted=wanted, run=run_min, pause=pause_min)
            else:
                act = self._fan_pace.allow(now, act, min_run=float(f.get("min_run_min", MIN_RUN_MIN) or 0),
                                           min_pause=pause_min)
            # fixed times: fresh air at set times, even when the sensor says all is fine
            slot = active_slot(now, parse_times(f.get("fixed_times")) or [], float(f.get("fixed_run_min") or 0))
            # the sensor rule waits for the set time after the mister, else the fan blows the fresh mist away (the
            # mister itself drives the humidity over "on above"); fixed times only wait until the mister is done
            wait_min = float(f.get("pause_after_mister_min") or 0)
            mister_lock = False
            if "mister" in self.mods and m.get("entity") and wait_min > 0:
                # still counted as running although it does not report "on" (not reachable): count from now
                ran = self._mister_on_since is not None or self._mister_was_on
                since = now if ran else self._mister_off_since
                mister_lock = mister_on or (since is not None and (now - since).total_seconds() / 60 < wait_min)
            # the humidity stays high although the fan runs: stop and warn. Only for humidity: a fan that cools by
            # temperature may need hours, and stopping it could overheat the animals.
            fan_lock = mister_lock
            limit_min = float(f.get("no_effect_min", NO_EFFECT_MIN) or 0)
            to = get(f["trigger_sensor"]) if f.get("trigger_sensor") else None
            attrs = (to.attrs if to else None) or {}
            humidity = (attrs.get("device_class") == "humidity" or attrs.get("unit_of_measurement") == "%")
            if f.get("trigger_sensor"):
                # without a reading nothing would ever stop a running fan, and it would dry out and cool the tank. A
                # fan that cools by temperature goes on: stopping it could overheat the animals.
                if (to and to.available) or attrs.get("device_class") or attrs.get("unit_of_measurement"):
                    self._fan_humidity = humidity  # an unavailable sensor may have lost its unit: keep what is known
                lost = self._lost_sensor(f["trigger_sensor"], value, now, alarms)
                if lost >= self.delay and is_on and self._fan_humidity is not False and not run_min:
                    act = "off"
            if to and not to.available:
                fan_lock = fan_lock or self._fan_effect.locked(now)  # no reading: nothing is known to be better
            elif limit_min and humidity:
                eff, before = self._fan_effect, self._fan_effect.stuck_since
                above = float(f.get("on_above", 80))
                if run_min and mister_on:
                    eff.forget_run()
                elif run_min:
                    eff.watch_runs(now, is_on=is_on, value=value, on_above=above, limit_min=limit_min)
                watched = is_on
                if is_on and (slot or not self._free(f["entity"], now)):
                    watched = None  # a fixed run and a fan switched on by hand end by themselves: not cut short
                if not run_min and eff.update(now, is_on=watched, value=value, on_above=above, limit_min=limit_min):
                    act = "off"
                fan_lock = fan_lock or eff.locked(now)
                if eff.stuck_since != before:
                    self.state_dirty = True
            else:
                self._fan_effect.stuck_since = None
            if self._fan_effect.stuck_since:
                alarms["fan_no_effect"] = {"name": f.get("name", f["entity"]), "entity": f["trigger_sensor"],
                                           "minutes": int(limit_min), "value": self._fan_effect.value}
            if act == "on" and fan_lock:
                act = None
            if mister_on:
                # the mister always has priority: whatever the sensor, a fixed time or a hand says, the fan is off. A
                # fan without any rule is not touched, nothing would switch it on again.
                has_rule = bool(f.get("trigger_sensor") or f.get("fixed_times") or run_min)
                act = "off" if is_on and has_rule else None
                if act:
                    self._override_until.pop(f["entity"], None)  # switched on by hand: goes off again at once
                if "fan" in self._fixed_on and (not slot or act):
                    self._fixed_on.discard("fan")
                    self._fixed_done.pop("fan", None)  # what is left of the fixed run follows after the mister
            elif slot and self._fixed_done.get("fan") != slot:
                if self.maintenance:
                    pass  # a run that is still due starts after the maintenance
                elif is_on is not None and self._free(f["entity"], now):
                    self._fixed_done["fan"] = slot
                    self._fixed_on.add("fan")
                    self._fan_slot_own = not is_on
                    act = None if is_on else "on"
            elif "fan" in self._fixed_on:
                if slot:
                    act = None  # a fixed run is not ended by the sensor
                else:
                    self._fixed_on.discard("fan")
                    wanted_by_sensor = (
                        value is not None and value >= float(f.get("on_above", 80)) and not fan_lock
                    )
                    if run_min:  # a run of a set length that was on before goes on to its own end
                        act = "off" if is_on and (self._fan_slot_own or act == "off") else None
                    else:
                        act = "off" if is_on and not wanted_by_sensor else None
            if act and self._free(f["entity"], now):
                await self._switch(f["entity"], act == "on")
            min_w = float(f.get("min_power_w", FAN_MIN_POWER_W) or 0)
            if f.get("power_sensor") and min_w:
                fpower = _num(get(f["power_sensor"]))
                # learn only from a steady reading: the short spike when the fan starts (a single 5 W reading on a
                # fan that runs on less than 1 W) must not make the check think the fan is measurable
                strong = bool(is_on) and fpower is not None and fpower >= min_w
                if self.timers.minutes("fan_power_learn", strong, now) >= FAN_LEARN_MIN and not self._fan_power_seen:
                    self._fan_power_seen = True
                    self.state_dirty = True
                fweak = bool(is_on) and fpower is not None and fpower < min_w
                low_min = self.timers.minutes("fan_power", fweak, now)
                # small fans draw less than many sockets can measure: only a fan whose power was seen before can
                # be said to have stopped
                if self._fan_power_seen and pump_no_power(is_on, fpower, low_min, self.delay, min_w):
                    alarms["fan_no_power"] = {"name": f.get("name", f["entity"]), "power": fpower or 0.0}

    async def _tick_warnings(self, now: datetime, alarms: dict[str, dict[str, Any]]) -> None:
        snap = self.snapshot
        if self.starting:
            alarms = {k: v for k, v in alarms.items() if not self._startup_silent(k)}
        if self.maintenance or (self._alarm_grace_until and now < self._alarm_grace_until):
            # pumps off, plugs pulled, sensors on the table: only what is a danger is reported
            alarms = {k: v for k, v in alarms.items() if self._maintenance_alarm(k)}
        if self.maintenance and (self.wake_at is None or self.maint.until < self.wake_at):
            self.wake_at = self.maint.until
        # a part that could not be checked has not "resolved" its warnings; those of the other parts come and go as usual
        kept = {k: v for k, v in self.book.active.items() if self._alarm_part.get(k) in self._part_errors}
        alarms = {**kept, **alarms}
        self._alarm_part = {k: p for k, p in self._alarm_part.items() if k in alarms}
        snap.alarms = sorted(alarms)
        for ev in self.book.update(alarms, now):
            try:
                title, text = notification(ev.kind, ev.key, ev.params, self.name, self.lang)
            except Exception:  # noqa: BLE001 - one broken text must not hold back the other warnings
                _LOGGER.exception("Text of the warning %s failed", ev.key)
                continue
            for svc in self.notify_services:
                await self.io.notify(svc, title, text)
