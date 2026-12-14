"""Problem sensor: on while any warning is active."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity
from .messages import alarm_text


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([ProblemSensor(entry.runtime_data, "problem")])


class ProblemSensor(AquaterraEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        return bool(self.runtime.controller.snapshot.alarms)

    @property
    def extra_state_attributes(self) -> dict:
        c = self.runtime.controller
        lang = self.runtime.hass.config.language
        return {
            "alarms": list(c.snapshot.alarms),
            "messages": [alarm_text(k, p, lang) for k, p in c.book.active.items()],
        }
