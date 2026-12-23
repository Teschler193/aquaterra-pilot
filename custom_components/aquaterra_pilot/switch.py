"""Master switch: the tank is only controlled while it is on. It starts off after a first setup."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .entity import AquaterraEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    entities = [ControlSwitch(rt, "control"), MaintenanceSwitch(rt, "maintenance")]
    if entry.data.get("pumps"):
        entities.append(FeedingSwitch(rt, "feeding"))
    async_add_entities(entities)


class ControlSwitch(AquaterraEntity, SwitchEntity, RestoreEntity):
    _attr_icon = "mdi:robot"
    _attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        on = last is not None and last.state == "on"
        if self.runtime.force_control_off:
            # update from a version with test mode, and test mode was on: nothing may start switching by itself
            on = False
        self.runtime.controller.set_enabled(on)

    @property
    def is_on(self) -> bool:
        return self.runtime.controller.enabled

    async def async_turn_on(self, **kwargs) -> None:
        self.runtime.controller.set_enabled(True)
        self.async_write_ha_state()
        await self.runtime.tick()

    async def async_turn_off(self, **kwargs) -> None:
        self.runtime.controller.set_enabled(False)
        self.async_write_ha_state()
        await self.runtime.tick()


class MaintenanceSwitch(AquaterraEntity, SwitchEntity):
    """Maintenance: for an hour no device except the light is switched on, so devices switched off by hand stay off. Ends by itself.
    Another length: action aquaterra_pilot.maintenance or the card."""

    _attr_icon = "mdi:wrench-clock"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        return self.runtime.controller.maintenance

    @property
    def extra_state_attributes(self) -> dict:
        return {"until": self.runtime.controller.maint.until.isoformat()} if self.is_on else {}

    async def async_turn_on(self, **kwargs) -> None:
        await self.runtime.async_set_maintenance(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.runtime.async_set_maintenance(False)
        self.async_write_ha_state()


class FeedingSwitch(AquaterraEntity, SwitchEntity):
    """Feeding mode: the pumps marked for it pause for a few minutes, then run on by themselves."""

    _attr_icon = "mdi:fish"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        c = self.runtime.controller
        return c.feeding_until is not None and dt_util.now() < c.feeding_until

    @property
    def extra_state_attributes(self) -> dict:
        until = self.runtime.controller.feeding_until
        return {"until": until.isoformat()} if until and self.is_on else {}

    async def async_turn_on(self, **kwargs) -> None:
        await self.runtime.async_set_feeding(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.runtime.async_set_feeding(False)
        self.async_write_ha_state()
