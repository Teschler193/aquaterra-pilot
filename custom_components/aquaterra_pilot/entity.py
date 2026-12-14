"""Base class for the entities of one tank."""
from __future__ import annotations

from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .runtime import TankRuntime, signal


class AquaterraEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    # Entities with a category are never offered to Alexa / Google / Assist automatically.
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, runtime: TankRuntime, key: str) -> None:
        self.runtime = runtime
        self._attr_unique_id = f"{runtime.entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, runtime.entry.entry_id)},
            name=runtime.entry.title,
            manufacturer="Aquaterra Pilot",
            model=str(runtime.entry.data.get("tank_type", "")),
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal(self.runtime.entry.entry_id), self._refresh)
        )

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()
