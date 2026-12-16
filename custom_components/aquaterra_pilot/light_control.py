"""Light control: turns the schedule into service calls (pure Python, no Home Assistant imports).

Light stages: 1 = plain on/off, 2 = dimmable, 3 = colour/white, 4 = segmented (handled like 3).
A power socket in front of the lamp is switched on before the lamp is addressed and
off after the lamp itself is off. With a lead/lag time the socket follows its own, slightly wider window.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .light_logic import OFF, SUNRISE, SUNSET, LightState, wave_stage

UNAVAILABLE = ("unavailable", "unknown", None)

# colours of the sunrise/sunset wave and of the day
WAVE_RGB = {0: (255, 40, 0), 1: (255, 140, 30), 2: (255, 214, 170)}
DAY_KELVIN = 4500
BRIGHTNESS_TOLERANCE = 2  # percent
TICK_TRANSITION_S = 30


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

    # ---------------------------------------------------------------- helpers
    def set_day_colour(self, mode: str | None, kelvin: Any = None, rgb: Any = None, white_pct: Any = None) -> None:
        self.day_mode = "color" if mode == "color" else "temperature"
        self.day_kelvin = int(kelvin or DAY_KELVIN)
        if rgb and len(rgb) >= 3:
            self.day_rgb = tuple(max(0, min(255, int(v))) for v in list(rgb)[:3])
        self.day_white_pct = max(0, min(100, int(white_pct or 0)))
        self._last_key = None  # send the colour again

    def set_day_pct(self, pct: float) -> None:
        self.day_pct = max(1, min(100, round(pct)))

    def day_colour_data(self, attrs: dict[str, Any] | None = None) -> dict[str, Any]:
        """What makes the day colour. RGBW lamps get the white channel, others plain RGB."""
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
        return max(1, round(self.day_pct * f))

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

    # ------------------------------------------------------------------- step
    def step(self, st: LightState, light: Obs | None, socket: Obs | None, socket_wanted: bool | None = None) -> list[Action]:
        if st.phase != self.last_phase:
            self.last_phase = st.phase
            self.paused = False
            self._last_key = None
        if self.paused:
            return []

        actions: list[Action] = []
        light_ok = light is not None and light.available
        if light_ok:
            self._light_attrs = light.attrs
        socket_on = socket is not None and socket.is_on

        if socket_wanted is None:
            socket_wanted = st.phase != OFF
        if st.phase == OFF:
            if light_ok and light.is_on:
                actions.append(_switch_action(self.light, False))
            elif self.socket and socket_on and not socket_wanted:
                actions.append(_switch_action(self.socket, False))
            elif self.socket and socket is not None and socket.available and not socket_on and socket_wanted:
                actions.append(_switch_action(self.socket, True))  # lead time: power up the lamp's controller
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
                data["transition"] = TICK_TRANSITION_S
            actions.append(Action("light", "turn_on", data))
            self._last_key = key
        return actions
