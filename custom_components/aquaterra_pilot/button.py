"""Light by hand: toggle it, or send it back to the schedule (also usable in dashboards and automations)."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    if rt.controller.light_ctl:
        async_add_entities([LightToggleButton(rt, "light_toggle"), LightResumeButton(rt, "light_resume")])


class LightToggleButton(AquaterraEntity, ButtonEntity):
    """On if the light is off, off if it is on. Lasts until the schedule moves on."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:lightbulb-on-outline"

    async def async_press(self) -> None:
        await self.runtime.async_toggle_light()


class LightResumeButton(AquaterraEntity, ButtonEntity):
    """Back to the schedule now, after a toggle or a change outside the integration."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:calendar-clock"

    async def async_press(self) -> None:
        await self.runtime.async_resume_light()
