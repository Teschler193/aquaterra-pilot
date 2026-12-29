"""Status sensors: light phase, heater state, mean water temperature, last water values."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import AquaterraEntity
from .tracking import VALUE_UNITS, latest_values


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
    if sensors.get("land_warm_sensor") and sensors.get("land_cool_sensor"):
        entities.append(GradientSensor(runtime, "temperature_gradient"))
    if c.uvb:
        entities.append(UvbHoursSensor(runtime, "uvb_hours"))
    if "water_values" in c.mods:
        for key in (c.data.get("water_values") or {}).get("values", []):
            if key in VALUE_UNITS:
                entities.append(WaterValueSensor(runtime, f"wv_{key}", key))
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
        snap = self.runtime.controller.snapshot
        # manual: "on" / "off" = light toggled by hand, "hand" = changed outside the integration; none = schedule
        return {"progress": round(snap.light_progress * 100), "manual": snap.light_manual,
                "preview": self.runtime.controller._lp is not None}


class HeaterStateSensor(AquaterraEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["off", "on", "idle", "heating", "cutoff"]
    _attr_icon = "mdi:radiator"

    @property
    def native_value(self):
        return self.runtime.controller.snapshot.heater_state

    @property
    def extra_state_attributes(self):
        return {"night_setback": self.runtime.controller.snapshot.heater_setback}


class WaterTempSensor(AquaterraEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    @property
    def native_value(self):
        return self.runtime.controller.snapshot.water_temp


class GradientSensor(AquaterraEntity, SensorEntity):
    """How much warmer the warm side is than the cool side.

    No device class on purpose: as a temperature, Home Assistant would convert the difference to °F like a reading."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:thermometer-lines"

    @property
    def native_value(self):
        snap = self.runtime.controller.snapshot
        if snap.land_warm is None or snap.land_cool is None:
            return None
        return round(snap.land_warm - snap.land_cool, 2)

    @property
    def extra_state_attributes(self) -> dict:
        snap = self.runtime.controller.snapshot
        return {"warm_side": snap.land_warm, "cool_side": snap.land_cool}


class WaterValueSensor(AquaterraEntity, SensorEntity):
    """Last measured water value from the logbook (GH, KH, pH, nitrite, nitrate, ...).

    No state class on purpose: Home Assistant's long-term statistics cannot be corrected afterwards, but a wrong
    entry must disappear completely when it is deleted in the logbook. The logbook keeps the full history and the
    card draws it."""

    _attr_entity_category = None
    _attr_icon = "mdi:test-tube"

    def __init__(self, runtime, key: str, value: str) -> None:
        super().__init__(runtime, key)
        self._value = value
        self._attr_native_unit_of_measurement = VALUE_UNITS.get(value)

    def _latest(self):
        return latest_values(self.runtime.log["entries"]).get(self._value)

    @property
    def native_value(self):
        v = self._latest()
        return v[0] if v else None

    @property
    def extra_state_attributes(self) -> dict:
        v = self._latest()
        return {"measured_at": v[1]} if v else {}


class UvbHoursSensor(AquaterraEntity, SensorEntity):
    """Hours the UVB lamp has been on since it was replaced."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:sun-clock-outline"

    @property
    def native_value(self):
        return self.runtime.controller.snapshot.uvb_hours

    @property
    def extra_state_attributes(self):
        uv = self.runtime.controller.data.get("uvb") or {}
        return {"replace_after_h": float(uv.get("uvb_replace_hours") or 3000)}
