"""Master switch: the tank is only controlled while it is on. It starts off after a first setup."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import AquaterraEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    entities = [ControlSwitch(rt, "control"), TestSwitch(rt, "test")]
    if entry.data.get("pumps"):
        entities.append(FeedingSwitch(rt, "feeding"))
    async_add_entities(entities)


class ControlSwitch(AquaterraEntity, SwitchEntity, RestoreEntity):
    _attr_icon = "mdi:robot"
    _attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        self.runtime.controller.set_enabled(last is not None and last.state == "on")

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


class TestSwitch(AquaterraEntity, SwitchEntity, RestoreEntity):
    """Test mode: the controller runs and logs what it would do, but nothing reaches real devices or phones."""

    _attr_icon = "mdi:flask-outline"
    _attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        # a new tank starts in test mode; afterwards the last choice is kept
        self.runtime.io.dry_run = last is None or last.state == "on"

    @property
    def is_on(self) -> bool:
        return self.runtime.io.dry_run

    @property
    def extra_state_attributes(self) -> dict:
        """What the simulation shows the card: simulated states of the devices and the simulated clock."""
        rt = self.runtime
        if not rt.io.dry_run:
            return {}
        sim = rt.sim
        return {
            "virtual": {e: rt.io.virtual[e].state for e in sim.devices() + sim.sensors() if e in rt.io.virtual},
            "sim_time": rt.sim_now().isoformat(),
            "speed": rt.speed,
        }

    async def async_turn_on(self, **kwargs) -> None:
        await self.runtime.async_set_test_mode(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.runtime.async_set_test_mode(False)
        self.async_write_ha_state()


class FeedingSwitch(AquaterraEntity, SwitchEntity):
    """Feeding mode: the pumps marked for it pause for a few minutes, then run on by themselves."""

    _attr_icon = "mdi:fish"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        c = self.runtime.controller
        return c.feeding_until is not None and self.runtime.sim_now() < c.feeding_until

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
