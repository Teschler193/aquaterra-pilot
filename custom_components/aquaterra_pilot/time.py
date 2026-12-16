"""Light on and light off as time entities: change the light period without the options dialog."""
from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity

DEFAULTS = {"on_time": "08:00:00", "off_time": "16:00:00"}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    if rt.controller.light_ctl:
        async_add_entities([LightTime(rt, "light_on", "on_time"), LightTime(rt, "light_off", "off_time")])


class LightTime(AquaterraEntity, TimeEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, runtime, key: str, field: str) -> None:
        super().__init__(runtime, key)
        self._field = field
        self._attr_icon = "mdi:weather-sunset-up" if field == "on_time" else "mdi:weather-sunset-down"

    @property
    def native_value(self) -> time | None:
        raw = self.runtime.controller.light_cfg.get(self._field) or DEFAULTS[self._field]
        try:
            return time.fromisoformat(str(raw))
        except ValueError:
            return None

    async def async_set_value(self, value: time) -> None:
        await self.runtime.async_set_light_value(self._field, value.replace(microsecond=0))
        self.async_write_ha_state()
