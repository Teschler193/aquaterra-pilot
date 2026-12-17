"""White light and plant light: the white channel and the colour channels of RGBW lamps as two lights.

Each can be switched and dimmed on its own, in Home Assistant, on dashboards and by voice. A change counts as
switching by hand: it lasts until the next phase of the schedule or until "Light: back to schedule"."""
from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_RGB_COLOR, ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    if rt.controller.has_channels():
        async_add_entities([ChannelLight(rt, "white_light", "white"), ChannelLight(rt, "plant_light", "plant")])


def _pct(brightness: int) -> float:
    return max(1.0, brightness / 255 * 100)


class ChannelLight(AquaterraEntity, LightEntity):
    _attr_entity_category = None  # a real light for dashboards and voice assistants

    def __init__(self, runtime, key: str, channel: str) -> None:
        super().__init__(runtime, key)
        self.channel = channel
        self._attr_icon = "mdi:lightbulb-outline" if channel == "white" else "mdi:sprout"
        mode = ColorMode.BRIGHTNESS if channel == "white" else ColorMode.RGB
        self._attr_supported_color_modes = {mode}
        self._attr_color_mode = mode
        self._last_pct = 100.0

    def _state(self) -> dict[str, Any]:
        return self.runtime.controller.channel_state()

    @property
    def is_on(self) -> bool:
        return self._state()[self.channel] > 0

    @property
    def brightness(self) -> int | None:
        pct = self._state()[self.channel]
        return round(pct / 100 * 255) if pct > 0 else None

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        if self.channel != "plant":
            return None
        return tuple(self._state()["rgb"])

    async def async_turn_on(self, **kwargs: Any) -> None:
        if ATTR_BRIGHTNESS in kwargs:
            pct = _pct(int(kwargs[ATTR_BRIGHTNESS]))
        else:
            cur = self._state()[self.channel]
            pct = cur if cur > 0 else self._last_pct
        self._last_pct = pct
        rgb = kwargs.get(ATTR_RGB_COLOR) if self.channel == "plant" else None
        if self.channel == "white":
            await self.runtime.async_set_channels(white=pct, rgb=rgb)
        else:
            await self.runtime.async_set_channels(plant=pct, rgb=rgb)

    async def async_turn_off(self, **kwargs: Any) -> None:
        cur = self._state()[self.channel]
        if cur > 0:
            self._last_pct = cur
        if self.channel == "white":
            await self.runtime.async_set_channels(white=0)
        else:
            await self.runtime.async_set_channels(plant=0)
