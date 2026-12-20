"""Buttons: light by hand (toggle, back to schedule) and releasing a locked top-up."""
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
        async_add_entities([LightToggleButton(rt, "light_toggle"), LightResumeButton(rt, "light_resume"),
                            LightPreviewButton(rt, "light_preview")])
    if rt.controller.topup:
        async_add_entities([TopUpResetButton(rt, "topup_reset")])
    if rt.controller.uvb:
        async_add_entities([UvbReplacedButton(rt, "uvb_replaced")])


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


class TopUpResetButton(AquaterraEntity, ButtonEntity):
    """Release the top-up after it was locked (level did not rise, overflow or leak). Check the cause first."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:water-check"

    async def async_press(self) -> None:
        await self.runtime.async_reset_topup()


class LightPreviewButton(AquaterraEntity, ButtonEntity):
    """The whole light day on the real lamps in one minute (sunrise, wave, day, sunset)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:play-speed"

    async def async_press(self) -> None:
        await self.runtime.async_light_preview()


class UvbReplacedButton(AquaterraEntity, ButtonEntity):
    """A new UVB lamp is in: its operating hours start again at 0."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:sun-wireless-outline"

    async def async_press(self) -> None:
        await self.runtime.async_reset_uvb()
