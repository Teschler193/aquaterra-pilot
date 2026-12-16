"""Day brightness of the light as a number entity: change it without the options dialog."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lc = rt.controller.light_ctl
    if lc and lc.stage >= 2:  # a plain on/off light has no brightness
        async_add_entities([DayBrightness(rt, "light_brightness")])


class DayBrightness(AquaterraEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:brightness-6"
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    @property
    def native_value(self) -> float:
        return float(self.runtime.controller.light_ctl.day_pct)

    async def async_set_native_value(self, value: float) -> None:
        await self.runtime.async_set_light_value("brightness_pct", value)
        self.async_write_ha_state()
