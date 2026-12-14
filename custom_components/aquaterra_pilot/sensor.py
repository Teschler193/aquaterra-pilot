"""Status sensors: light phase, heater state, mean water temperature."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    runtime = entry.runtime_data
    c = runtime.controller
    entities: list[AquaterraEntity] = []
    if c.light_ctl:
        entities.append(LightPhaseSensor(runtime, "light_phase"))
    if "heater" in c.mods and (c.data.get("heater") or {}).get("entity"):
        entities.append(HeaterStateSensor(runtime, "heater_state"))
    sensors = c.data.get("sensors") or {}
    if sensors.get("water_temp_sensors") or (c.data.get("heater") or {}).get("temp_sensors"):
        entities.append(WaterTempSensor(runtime, "water_temperature"))
    async_add_entities(entities)


class LightPhaseSensor(AquaterraEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["off", "sunrise", "day", "sunset"]
    _attr_icon = "mdi:weather-sunset"

    @property
    def native_value(self):
        return self.runtime.controller.snapshot.light_phase

    @property
    def extra_state_attributes(self) -> dict:
        return {"progress": round(self.runtime.controller.snapshot.light_progress * 100)}


class HeaterStateSensor(AquaterraEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["off", "on", "idle", "heating", "cutoff"]
    _attr_icon = "mdi:radiator"

    @property
    def native_value(self):
        return self.runtime.controller.snapshot.heater_state


class WaterTempSensor(AquaterraEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    @property
    def native_value(self):
        return self.runtime.controller.snapshot.water_temp
