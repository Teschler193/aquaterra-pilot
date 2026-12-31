"""Light control: turns the schedule into service calls (pure Python, no Home Assistant imports).

Light stages: 1 = plain on/off, 2 = dimmable, 3 = colour/white, 4 = segmented. Any stage can have a light wave
over several lamps or segments (see wave_step).
A power socket in front of the lamp is never switched off: many lamps and controllers start at full brightness when
they get power, which would blind the animals in the dark. Night and moonlight are made with the lamp alone. A socket
that is off (power cut, switched by hand) is switched on again only while the light is on, never in the dark.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .light_logic import (
    OFF, SUNRISE, SUNSET, WAVE_DAY, WAVE_OFF, WAVE_RED, LightState, switch_wave, wave_levels, wave_stage,
)

UNAVAILABLE = ("unavailable", "unknown", None)

# colours of the sunrise/sunset wave and of the day
WAVE_RGB = {0: (255, 40, 0), 1: (255, 140, 30), 2: (255, 214, 170)}
DAY_KELVIN = 4500
BRIGHTNESS_TOLERANCE = 2  # percent
MOON_FADE_S = 20  # moonlight fades in and out over this many seconds
# light wave over several lamps or segments: red and warm colours (RGBW adds a little white to the warm one)
WAVE_SEG_RED = (255, 40, 0)
WAVE_SEG_WARM = (255, 120, 20)
WAVE_SEG_WARM_WHITE = 60
WAVE_RED_PCT = 2
TICK_TRANSITION_S = 30
START_WINDOW = timedelta(seconds=90)  # after its socket came on, a lamp or controller may still report its own start state
START_WAIT = timedelta(seconds=15)  # nothing is sent to it before that, unless it reports earlier
START_REPEAT = timedelta(seconds=25)  # until the window is over, the scheduled state is sent again this often
WAVE_WAIT = timedelta(minutes=2)  # by day the main light waits this long for lamps of the wave that do not answer


@dataclass
class Obs:
    """What we know about an entity right now."""

    state: str | None
    attrs: dict[str, Any] = field(default_factory=dict)
    last_seen: Any = None  # datetime of the last report (None = unknown)

    @property
    def available(self) -> bool:
        return self.state not in UNAVAILABLE

    @property
    def is_on(self) -> bool:
        return self.state == "on"


@dataclass(frozen=True)
class Action:
    domain: str
    service: str
    data: dict[str, Any]


def _switch_action(entity_id: str, on: bool) -> Action:
    return Action("homeassistant", "turn_on" if on else "turn_off", {"entity_id": entity_id})


def _pct(obs: Obs) -> int | None:
    b = obs.attrs.get("brightness")
    return None if b is None else round(int(b) / 255 * 100)


class LightControl:
    def __init__(self, stage: int, light_entity: str, socket_entity: str | None = None, day_pct: int = 100) -> None:
        self.stage = stage
        self.light = light_entity
        self.socket = socket_entity
        self.day_pct = max(1, min(100, day_pct))
        # day colour (stage 3+): a colour temperature, or an own mix (RGB plus optional white channel)
        self.day_mode = "temperature"
        self.day_kelvin = DAY_KELVIN
        self.day_rgb: tuple[int, int, int] = (255, 255, 255)
        self.day_white_pct = 0
        self._light_attrs: dict[str, Any] = {}
        self.last_phase: str | None = None
        self.paused = False  # somebody changed the light by hand: leave it alone until the next phase
        self._last_key: tuple | None = None
        # optional light wave: lamps or segments in the order the sunrise runs (left to right)
        self.wave: list[str] = []
        self.wave_reverse_sunset = True
        self.ramp_s = 0.0
        self._wave_sent: dict[str, Any] = {}
        self._main_returned = False  # the main light was away: check its brightness once, see note_returned()
        self._fresh: set[str] = set()  # lamps that just came back, maybe at full brightness: no slow fade from there
        self.now: datetime | None = None  # time of the current tick, set by the controller
        # the socket just came on, see note_power_on(): end of the start window, and when to send (again)
        self._start_until: datetime | None = None
        self._start_next: datetime | None = None
        self._start_sent = False
        self._start_unsure = False  # this tick is inside the start window: the known states may be out of date
        self._wave_wait_since: datetime | None = None
        # white light and plant light switched separately by hand (RGBW lamps): channel mix and brightness
        self.tick_transition_s: float | None = None  # shorter fades during the light preview
        # moonlight on the main lamp itself (no wave): a dim colour while the schedule says "off"
        self.moon_on_main = False
        self.moon_active = False
        self.moon_pct = 5  # the set moon brightness (full moon)
        self.moon_idx: int | None = None  # the moon wanders over the wave: index of the lamp/segment that shows it
        self._moon_wandered = False
        self.moon_fade_s: float = MOON_FADE_S  # shorter during the light preview
        self.moon_level = 0  # brightness wanted right now (the real moon may be thinner); 0 = use moon_pct
        self.moon_rgb: tuple[int, int, int] = (60, 90, 255)
        self.hand_mix: tuple[int, int, int, int] | None = None
        self.hand_pct: int | None = None

    # ---------------------------------------------------------------- helpers
    def set_day_colour(self, mode: str | None, kelvin: Any = None, rgb: Any = None, white_pct: Any = None) -> None:
        self.day_mode = "color" if mode == "color" else "temperature"
        self.day_kelvin = int(kelvin or DAY_KELVIN)
        if rgb and len(rgb) >= 3:
            self.day_rgb = tuple(max(0, min(255, int(v))) for v in list(rgb)[:3])
        self.day_white_pct = max(0, min(100, int(white_pct or 0)))
        self._last_key = None  # send the colour again

    def note_returned(self, entity_id: str) -> None:
        """A lamp or segment answers again after it was unreachable (power cut, restart or update of its controller).

        It may have come back with its own colour and brightness, so what was sent before no longer counts."""
        self._wave_sent.pop(entity_id, None)
        if entity_id != self.light and entity_id not in self.wave:
            return
        self._fresh.add(entity_id)
        self.note_start_report()
        if self.last_phase == OFF:
            self.paused = False  # what was set by hand is gone with the restart: no full light in the dark
        if entity_id == self.light:
            self._last_key = None
            self._main_returned = True

    def note_power_on(self, now: datetime, cut: bool = True) -> None:
        """The socket in front of the lamp is on again. The lamp starts with its own state, often without ever having
        been reported as unreachable (a controller such as WLED is back after a few seconds).

        `cut`: the socket was really off, so what was set by hand is gone. False: it only did not answer for a while."""
        if cut and self.last_phase == OFF:
            self.paused = False
        self._start_sent = False
        self._start_until = now + START_WINDOW
        self._start_next = now + START_WAIT

    def starting(self, now: datetime) -> bool:
        return self._start_until is not None and now < self._start_until

    def note_start_report(self) -> None:
        """A lamp reported its own state while it starts: send the scheduled one with the next tick."""
        if self._start_until is not None:
            self._start_next = None

    def end_start(self) -> None:
        self._start_until = self._start_next = None

    def _start_step(self) -> bool:
        """Follow a starting lamp; True = wait, send nothing yet."""
        self._start_unsure = False
        if self._start_until is None or self.now is None:
            return False
        over = self.now >= self._start_until
        if over or self._start_next is None or self.now >= self._start_next:
            for eid in {self.light, *self.wave}:
                self._wave_sent.pop(eid, None)
                self._fresh.add(eid)
            self._last_key = None
            self._main_returned = True
            self._start_unsure = True
            self._start_next = self.now + START_REPEAT
            self._start_sent = True
            if over:
                self.end_start()  # sent one last time
            return False
        return not self._start_sent

    def set_day_pct(self, pct: float) -> None:
        self.day_pct = max(1, min(100, round(pct)))

    def set_hand_mix(self, white_pct: float, plant_pct: float, rgb: Any = None) -> None:
        """White light and plant light by hand: white channel and colour channels with their own brightness.

        The brighter of the two sets the lamp's brightness; the other is scaled down in its channels."""
        top = max(white_pct, plant_pct)
        if top <= 0:
            self.hand_mix = None
            self.hand_pct = None
        else:
            rgb = list(rgb or self.day_rgb)[:3]
            peak = max(rgb) or 1
            f = plant_pct / top
            r, g, b = (max(0, min(255, round(v / peak * 255 * f))) for v in rgb)
            self.hand_mix = (r, g, b, max(0, min(255, round(255 * white_pct / top))))
            self.hand_pct = max(1, min(100, round(top)))
        self._last_key = None
        self._wave_sent = {}

    def eff_day_pct(self) -> int:
        return self.hand_pct if self.hand_mix is not None and self.hand_pct else self.day_pct

    def day_colour_data(self, attrs: dict[str, Any] | None = None) -> dict[str, Any]:
        """What makes the day colour. RGBW lamps get the white channel, others plain RGB."""
        if self.hand_mix is not None:
            modes = (attrs or {}).get("supported_color_modes") or []
            r, g, b, w = self.hand_mix
            if "rgbw" in modes:
                return {"rgbw_color": [r, g, b, w]}
            if not (r or g or b):
                return {"color_temp_kelvin": self.day_kelvin}
            return {"rgb_color": [r, g, b]}
        if self.day_mode != "color":
            return {"color_temp_kelvin": self.day_kelvin}
        modes = (attrs or {}).get("supported_color_modes") or []
        r, g, b = self.day_rgb
        if "rgbw" in modes:
            return {"rgbw_color": [r, g, b, round(self.day_white_pct * 2.55)]}
        return {"rgb_color": [r, g, b]}

    def target_pct(self, st: LightState) -> int:
        if st.phase == SUNRISE:
            f = st.progress
        elif st.phase == SUNSET:
            f = 1 - st.progress
        else:
            f = 1.0
        return max(1, round(self.eff_day_pct() * f))

    def _colour_key(self, st: LightState) -> tuple:
        if st.phase == SUNRISE:
            return ("wave", wave_stage(st.progress))
        if st.phase == SUNSET:
            return ("wave", wave_stage(1 - st.progress))
        return ("day",)

    def _colour_data(self, key: tuple) -> dict[str, Any]:
        if key[0] == "wave":
            return {"rgb_color": list(WAVE_RGB[key[1]])}
        return self.day_colour_data(self._light_attrs)

    # ------------------------------------------------------------------- wave
    def set_wave(self, lights: list[str] | None, reverse_sunset: bool = True) -> None:
        self.wave = [e for e in (lights or []) if e]
        self.wave_reverse_sunset = bool(reverse_sunset)
        self._wave_sent = {}

    def _wave_data(self, level: int, attrs: dict[str, Any]) -> dict[str, Any]:
        """Brightness (and colour for colour lamps) of one wave level."""
        if level == WAVE_DAY:
            data: dict[str, Any] = {"brightness_pct": self.eff_day_pct()}
            if self.stage >= 3:
                data.update(self.day_colour_data(attrs))
            return data
        if level == WAVE_RED:
            data = {"brightness_pct": WAVE_RED_PCT}
            if self.stage >= 3:
                data["rgb_color"] = list(WAVE_SEG_RED)
            return data
        data = {"brightness_pct": max(1, round(self.day_pct * 0.5))}
        if self.stage >= 3:
            modes = attrs.get("supported_color_modes") or []
            if "rgbw" in modes:
                data["rgbw_color"] = [*WAVE_SEG_WARM, WAVE_SEG_WARM_WHITE]
            else:
                data["rgb_color"] = list(WAVE_SEG_WARM)
        return data

    def _hard(self, eid: str, o: Obs, master_off: bool) -> bool:
        """Set this lamp without a fade? One that just came back may be at full brightness, and segments behind a
        main light that is off can still hold any brightness: they have to be right before the light is seen."""
        fresh = eid in self._fresh
        self._fresh.discard(eid)
        return self._start_unsure or (o.is_on and (fresh or master_off))

    def _wave_missing(self, get: Any) -> bool:
        """Does a lamp or segment of the wave not answer (yet)? Its brightness is unknown then."""
        return any((o := get(e)) is not None and not o.available for e in self.wave)

    def wave_step(self, st: LightState, get: Any, master_off: bool = False) -> list[Action]:
        """Actions for the lamps or segments of the light wave. `get(entity_id)` returns an Obs."""
        order = list(self.wave)
        if st.phase == SUNSET and self.wave_reverse_sunset:
            order.reverse()
        actions: list[Action] = []
        if self.stage == 1:
            for eid, on in zip(order, switch_wave(st.phase, st.progress, len(order))):
                o = get(eid)
                if o is None or not o.available:
                    continue
                if o.is_on != on and self._wave_sent.get(eid) != on:
                    actions.append(_switch_action(eid, on))
                    self._wave_sent[eid] = on
                elif o.is_on == on:
                    self._wave_sent[eid] = on
            return actions
        for eid, (level, fade_left) in zip(order, wave_levels(st.phase, st.progress, self.ramp_s, len(order))):
            o = get(eid)
            if o is None or not o.available:
                continue
            hard = self._hard(eid, o, master_off) and level in (WAVE_OFF, WAVE_RED)
            if level == WAVE_OFF:
                if (o.is_on or self._start_unsure) and self._wave_sent.get(eid) != WAVE_OFF:
                    data: dict[str, Any] = {"entity_id": eid}
                    if hard:
                        data["transition"] = 0
                    elif fade_left >= 1:
                        data["transition"] = round(fade_left)
                    actions.append(Action("light", "turn_off", data))
                self._wave_sent[eid] = WAVE_OFF
                continue
            if self._wave_sent.get(eid) == level and o.is_on:
                continue
            data = {"entity_id": eid, **self._wave_data(level, o.attrs)}
            if hard:
                data["transition"] = 0
            elif fade_left >= 1:
                data["transition"] = round(fade_left)
            actions.append(Action("light", "turn_on", data))
            self._wave_sent[eid] = level
        return actions

    def _wave_step_all(self, st: LightState, light: Obs | None, socket: Obs | None, get: Any) -> list[Action]:
        """The whole light with a wave: socket, the main light (a master such as WLED's main switch, if it is not one
        of the wave lamps) and the lamps or segments of the wave."""
        actions: list[Action] = []
        master = self.light not in self.wave
        light_ok = light is not None and light.available
        socket_on = socket is not None and socket.is_on
        if st.phase == OFF and self.moon_idx is not None:
            return self._moon_wander_step(light, socket, get)
        wandered, self._moon_wandered = self._moon_wandered, False
        if st.phase == OFF:
            if master:
                if light_ok and light.is_on:
                    if wandered and self.stage >= 2:
                        actions.append(Action("light", "turn_off", {"entity_id": self.light, "transition": self.moon_fade_s}))
                    else:
                        actions.append(_switch_action(self.light, False))
            else:
                actions += self.wave_step(st, get)
            return actions
        if self.socket and not socket_on:
            actions.append(_switch_action(self.socket, True))
        if master:
            if not light_ok:
                return actions  # wait until the controller answers
            actions += self.wave_step(st, get, master_off=not light.is_on)
            if not light.is_on and self._wave_missing(get):
                # the controller has just started and not every segment has answered: they may be at full brightness
                self._wave_wait_since = self._wave_wait_since or self.now
                if self.now is not None and self.now - self._wave_wait_since < WAVE_WAIT:
                    return actions
            else:
                self._wave_wait_since = None
            returned, self._main_returned = self._main_returned, False
            dimmed = returned and self.stage >= 2 and (_pct(light) or 0) < 100 - BRIGHTNESS_TOLERANCE
            if not light.is_on or dimmed:
                data: dict[str, Any] = {"entity_id": self.light}
                if self.stage >= 2:
                    data["brightness_pct"] = 100  # the segments carry the brightness
                actions.append(Action("light" if self.stage >= 2 else "homeassistant", "turn_on", data))
            return actions
        return actions + self.wave_step(st, get)

    def _moon_wander_step(self, light: Obs | None, socket: Obs | None, get: Any) -> list[Action]:
        """Night: the moon is one lamp/segment of the wave, at the moon brightness and colour; the others are off.

        A main light that is off (a controller that has just started) comes on last: before that, every segment is
        dark or at the moon brightness."""
        actions: list[Action] = []
        self._moon_wandered = True
        if self._socket_off(socket):
            return actions  # no power in the dark: no moon tonight, the socket comes on with the light
        master = self.light not in self.wave  # such as WLED's main switch: must be on for any segment to shine
        if master and (light is None or not light.available):
            return actions
        master_off = master and not light.is_on
        pct = self.moon_level or self.moon_pct
        idx = max(0, min(len(self.wave) - 1, self.moon_idx or 0))
        for i, eid in enumerate(self.wave):
            o = get(eid)
            if o is None or not o.available:
                continue
            fade = 0 if self._hard(eid, o, master_off) else self.moon_fade_s
            if i == idx:
                key = ("moon", pct)
                if o.is_on and self._wave_sent.get(eid) == key:
                    continue
                if self.stage == 1 or not eid.startswith("light."):
                    if not o.is_on:
                        actions.append(_switch_action(eid, True))
                else:
                    data: dict[str, Any] = {"entity_id": eid, "brightness_pct": pct, "transition": fade}
                    if self.stage >= 3:
                        data["rgb_color"] = list(self.moon_rgb)
                    actions.append(Action("light", "turn_on", data))
                self._wave_sent[eid] = key
            elif o.is_on or self._start_unsure:
                if self.stage >= 2 and eid.startswith("light."):
                    actions.append(Action("light", "turn_off", {"entity_id": eid, "transition": fade}))
                else:
                    actions.append(_switch_action(eid, False))
                self._wave_sent[eid] = "moon_off"
            else:
                self._wave_sent[eid] = "moon_off"
        if master_off and self._wave_missing(get):
            return actions  # a segment that has not answered may be at full brightness: stay dark until it does
        if master and (master_off or (self.stage >= 2 and (_pct(light) or 0) < 100 - BRIGHTNESS_TOLERANCE)):
            data = {"entity_id": self.light}
            if self.stage >= 2:
                data["brightness_pct"] = 100  # the segment carries the brightness
            actions.append(Action("light" if self.stage >= 2 else "homeassistant", "turn_on", data))
        return actions

    def _socket_off(self, socket: Obs | None) -> bool:
        return bool(self.socket) and socket is not None and socket.available and not socket.is_on

    # ------------------------------------------------------------------- step
    def step(self, st: LightState, light: Obs | None, socket: Obs | None, get: Any = None) -> list[Action]:
        if st.phase != self.last_phase:
            if self.last_phase is None:
                self._wave_sent = {}  # start or back to the schedule: send every lamp of the wave again
            self.last_phase = st.phase
            self.paused = False
            self._last_key = None
            self.note_start_report()  # a new phase or a wish by hand does not wait for a starting lamp
        if self.paused or self._start_step():
            return []

        actions: list[Action] = []
        light_ok = light is not None and light.available
        if light_ok:
            self._light_attrs = light.attrs
        socket_on = socket is not None and socket.is_on

        if self.wave and get is not None:
            return self._wave_step_all(st, light, socket, get)
        hard = False  # just came back, maybe at full brightness: no slow fade from there
        if light_ok:
            hard = light.is_on and self.light in self._fresh
            self._fresh.discard(self.light)
        if st.phase == OFF and self.moon_on_main and self.moon_active and self.stage >= 2:
            if self._socket_off(socket) or not light_ok:
                return actions  # no power in the dark: no moon tonight, the socket comes on with the light
            cur = _pct(light) if light.is_on else None
            pct = self.moon_level or self.moon_pct
            if not light.is_on or self._last_key != ("moon",) or cur is None or abs(cur - pct) >= BRIGHTNESS_TOLERANCE:
                data: dict[str, Any] = {"entity_id": self.light, "brightness_pct": pct,
                                        "transition": 0 if hard else self.moon_fade_s}
                if self.stage >= 3:
                    data["rgb_color"] = list(self.moon_rgb)
                actions.append(Action("light", "turn_on", data))
                self._last_key = ("moon",)
            return actions
        moon_ended = self._last_key == ("moon",)
        if moon_ended:
            self._last_key = None  # moon over: the next state is sent again
        if st.phase == OFF:
            if light_ok and light.is_on:
                if moon_ended and self.stage >= 2 and not hard:
                    actions.append(Action("light", "turn_off", {"entity_id": self.light, "transition": self.moon_fade_s}))
                else:
                    actions.append(_switch_action(self.light, False))
            return actions

        # light should be on
        if self.socket and not socket_on:
            actions.append(_switch_action(self.socket, True))
        if not light_ok:
            return actions  # wait until the lamp answers

        if self.stage == 1:
            if not light.is_on:
                actions.append(_switch_action(self.light, True))
            return actions

        target = self.target_pct(st)
        cur = _pct(light) if light.is_on else None
        key = self._colour_key(st) if self.stage >= 3 else None
        ramping = st.phase in (SUNRISE, SUNSET)
        need = (
            not light.is_on
            or cur is None
            or abs(cur - target) >= BRIGHTNESS_TOLERANCE
            or (key is not None and key != self._last_key)
        )
        if need:
            data: dict[str, Any] = {"entity_id": self.light, "brightness_pct": target}
            if key is not None and key != self._last_key:
                data.update(self._colour_data(key))
            if ramping:
                data["transition"] = 0 if hard else self.tick_transition_s or TICK_TRANSITION_S
            actions.append(Action("light", "turn_on", data))
            self._last_key = key
        return actions
