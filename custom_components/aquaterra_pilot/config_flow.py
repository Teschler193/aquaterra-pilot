"""Config flow for Aquaterra Pilot: virtual tank -> modules -> per-module setup."""
from __future__ import annotations

import copy

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .fixed_times import format_times, parse_times
from .i18n import LANGS, lang_index
from .summary import build_summary
from .const import (
    CONF_UVB, CONF_UVB_ENTITY, CONF_UVB_HOURS, CONF_UVB_START,
    CONF_RESERVOIR, CONF_RESERVOIR_EMPTY_STATE, CONF_RESERVOIR_MIN,
    CONF_NIGHT_SETBACK, CONF_SETBACK_FROM, CONF_SETBACK_TO, NIGHT_SETBACK_MAX,
    CONF_ADD_ANOTHER, CONF_AIR_ALARM_HIGH, CONF_AIR_ALARM_LOW, CONF_AIR_HUMIDITY, CONF_AIR_TEMP, CONF_HUM_ALARM_LOW,
    CONF_LAND_WARM, CONF_LAND_COOL, CONF_LAND_WARM_MIN, CONF_LAND_COOL_MAX,
    CONF_DAY_COLOR_MODE, CONF_DAY_KELVIN, CONF_DAY_RGB, CONF_DAY_WHITE, CONF_LIGHT_OVERHEAT, 
    DAY_COLOR_MODES, CONF_ALARM_DELAY, CONF_STALE_MIN, CONF_RESTORE_MIN, CONF_WAVE_LIGHTS, CONF_WAVE_REVERSE, CONF_FIXED_TIMES, CONF_FIXED_RUN, CONF_FAN_AFTER_MISTER, CONF_FAN_NO_EFFECT, CONF_WATER_ALARM_HIGH, CONF_FILTERS, CONF_FILTER_NAME, CONF_FILTER_INTERVAL, CONF_ALARM_LOW,
    CONF_DAY_OFF_ABOVE, CONF_DAY_ON_BELOW, CONF_DAY_START, CONF_ENTITY, CONF_FAN,
    CONF_HARD_OFF, CONF_HEATER, CONF_HEATER_STAGE, CONF_HUMIDITY_SENSOR, CONF_LIGHT,
    CONF_LIGHT_ENTITY, CONF_LIGHT_OFF, CONF_LIGHT_ON, CONF_LIGHT_POWER, CONF_LIGHT_RAMP,
    CONF_LIGHT_SOCKET, CONF_LIGHT_STAGE, OLD_SOCKET_KEYS, CONF_MAX_RUNTIME, CONF_MIN_PAUSE, CONF_MIN_RUN, CONF_RUN_MIN, CONF_FLAT_HOURS, CONF_MIN_POWER,
    CONF_MISTER, CONF_MODULES, CONF_NAME, CONF_NIGHT_OFF_ABOVE, CONF_NIGHT_ON_BELOW,
    CONF_NIGHT_START, CONF_NOTIFY, CONF_NOTIFY_SERVICES, CONF_OFF_ABOVE, CONF_OFF_BELOW,
    CONF_ON_ABOVE, CONF_ON_BELOW, CONF_POWER_SENSOR, CONF_PUMP_ENTITY, CONF_PUMP_NAME,
    CONF_PUMP_POWER, CONF_PUMP_TYPE, CONF_PUMP_MODE, CONF_PUMP_ON_MIN, CONF_PUMP_OFF_MIN, CONF_PUMP_PAUSE_FEEDING, PUMP_MODES, CONF_PUMPS, CONF_SENSORS, CONF_TANK_TYPE,
    CONF_TEMP_SENSORS, CONF_TRIGGER_SENSOR, CONF_WATER_TEMP, DOMAIN, HEATER_STAGES,
    LIGHT_STAGES, MODULE_ORDER, MODULES, PUMP_TYPES, TANK_TYPES, TANK_DEFAULT_MODULES, TANK_HIDDEN_MODULES,
    CONF_LIGHT_BRIGHTNESS, CONF_ADDITIVE_DOSE, CONF_ADDITIVE_INTERVAL, CONF_ADDITIVE_NAME, CONF_ADDITIVES,
    CONF_FEED_FOODS, CONF_FEED_PLAN, FOOD_SUGGESTIONS, WEEKDAYS, CONF_FEED_REMINDER, CONF_FEED_TIME_1, CONF_FEED_TIME_2, CONF_FEED_TIME_3,
    CONF_FEEDER, CONF_FEEDER_MODE, CONF_FEEDER_PULSE,
    CONF_TOPUP, CONF_TOPUP_LEVEL, CONF_TOPUP_LOW_STATE, CONF_TOPUP_FILL_BELOW, CONF_TOPUP_FULL_ABOVE, CONF_TOPUP_PUMP,
    CONF_CO2, CONF_CO2_VALVE, CONF_CO2_LEAD, CONF_CO2_EARLY, CONF_CO2_ON, CONF_CO2_OFF, CONF_CO2_PH, CONF_CO2_PH_MIN,
    CONF_MOON, CONF_MOON_ON, CONF_MOON_OFF, CONF_MOON_PCT, CONF_MOON_RGB, MOON_RGB_DEFAULT, CONF_MOON_MODE, MOON_MODES, CONF_MOON_WANDER,
    CONF_TOPUP_MAX_RUN, CONF_TOPUP_MAX_DAY, CONF_TOPUP_PAUSE, CONF_TOPUP_OVERFLOW, CONF_TOPUP_LEAK,
    CONF_FEEDING, CONF_WATER_CHANGES, CONF_WATER_VALUES, CONF_WC_INTERVAL, CONF_WC_PERCENT, CONF_WC_VOLUME,
    CONF_WC_REMINDER, CONF_WC_TIME, CONF_WV_INTERVAL, CONF_WV_METHOD, CONF_WV_REMINDER,
    CONF_WV_VALUES, TEST_METHODS, WATER_VALUES,
)


def tank_unique_id(name: str) -> str:
    """Unique id of a tank: its name, ignoring case and extra spaces."""
    return " ".join(str(name).split()).casefold()


def _select(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            translation_key=key,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _num(lo: float, hi: float, step: float, unit: str | None = None) -> selector.NumberSelector:
    cfg: dict[str, Any] = {"min": lo, "max": hi, "step": step, "mode": selector.NumberSelectorMode.BOX}
    if unit:
        cfg["unit_of_measurement"] = unit
    return selector.NumberSelector(selector.NumberSelectorConfig(**cfg))


def tank_modules(tank_type: str | None, keep: list[str] | None = None) -> list[str]:
    """Modules offered for this tank type. Modules in `keep` (already set up) are always offered."""
    hidden = set(TANK_HIDDEN_MODULES.get(tank_type or "", []))
    keep = set(keep or [])
    return [m for m in MODULES if m not in hidden or m in keep]


def tank_default_modules(tank_type: str | None) -> list[str]:
    """Modules ticked in advance for a new tank of this type (all known types; unknown: none)."""
    return list(TANK_DEFAULT_MODULES.get(tank_type or "", []))


# sensor fields that only fit some tank types; shown anyway when they already hold a value
_SENSOR_FIELDS_FOR = {
    CONF_WATER_TEMP: ("aquarium", "paludarium"),
    CONF_WATER_ALARM_HIGH: ("aquarium", "paludarium"),
    CONF_AIR_HUMIDITY: ("paludarium", "terrarium"),
    CONF_HUM_ALARM_LOW: ("paludarium", "terrarium"),
    CONF_LAND_WARM: ("paludarium", "terrarium"),
    CONF_LAND_COOL: ("paludarium", "terrarium"),
    CONF_LAND_WARM_MIN: ("paludarium", "terrarium"),
    CONF_LAND_COOL_MAX: ("paludarium", "terrarium"),
}

# heater defaults: water (aquarium, paludarium) or air / ground (terrarium)
_HEATER_DEFAULTS = {
    "water": {CONF_ON_BELOW: 23.5, CONF_OFF_ABOVE: 24.0, CONF_HARD_OFF: 26.0, CONF_ALARM_LOW: 19.0},
    "terrarium": {CONF_ON_BELOW: 25.0, CONF_OFF_ABOVE: 27.0, CONF_HARD_OFF: 32.0, CONF_ALARM_LOW: 18.0},
}


def _power_sensor() -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["sensor"], device_class=["power"])
    )


class _SetupSteps:
    """All questions of the setup. Used by the first setup and by the options dialog."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._saved: dict[str, Any] = {}  # earlier answers: shown as the starting values of the forms

    _STEP_KEY = {
        "light": CONF_LIGHT, "light_setup": CONF_LIGHT, "fan": CONF_FAN, "heater": CONF_HEATER,
        "heater_setup": CONF_HEATER, "mister": CONF_MISTER, "sensors": CONF_SENSORS,
        "notifications": CONF_NOTIFY, "feeding": CONF_FEEDING, "water_changes": CONF_WATER_CHANGES,
        "water_values": CONF_WATER_VALUES, "topup": CONF_TOPUP, "co2": CONF_CO2, "uvb": CONF_UVB, "modules": None, "user": None,
    }

    def _suggested(self, step_id: str | None) -> dict[str, Any]:
        """Earlier answers for this form (empty for a brand new setup)."""
        sv = self._saved
        if not sv or not step_id:
            return {}
        if step_id in ("user", "modules"):
            return {k: sv[k] for k in (CONF_NAME, CONF_TANK_TYPE, CONF_MODULES) if k in sv}
        if step_id in ("pumps", "additives", "filters"):
            key, done = {"pumps": (CONF_PUMPS, getattr(self, "_pumps", [])),
                         "additives": (CONF_ADDITIVES, getattr(self, "_additives", [])),
                         "filters": (CONF_FILTERS, getattr(self, "_filters", []))}[step_id]
            old = sv.get(key) or []
            return dict(old[len(done)]) if len(done) < len(old) else {}
        if step_id == "feeding_foods":
            return {CONF_FEED_FOODS: (sv.get(CONF_FEEDING) or {}).get(CONF_FEED_FOODS, [])}
        if step_id == "feeding_plan":
            return dict((sv.get(CONF_FEEDING) or {}).get(CONF_FEED_PLAN) or {})
        key = self._STEP_KEY.get(step_id)
        val = sv.get(key) if key else None
        return dict(val) if isinstance(val, dict) else {}

    def async_show_form(self, *, step_id=None, data_schema=None, **kwargs):
        """Show a form; when the module was set up before, its old answers are the starting values."""
        sug = self._suggested(step_id)
        if sug and data_schema is not None:
            data_schema = self.add_suggested_values_to_schema(data_schema, sug)
        return super().async_show_form(step_id=step_id, data_schema=data_schema, **kwargs)

    async def _name_error(self, user_input: dict[str, Any]) -> str | None:
        """Reason why this tank name cannot be used, or None. Only the first setup checks it."""
        return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            err = await self._name_error(user_input)
            if err is None:
                self._data.update(user_input)
                return await self.async_step_modules()
            errors[CONF_NAME] = err
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME): str,
                    vol.Required(CONF_TANK_TYPE, default="paludarium"): _select(
                        TANK_TYPES, "tank_type"
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_modules(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            for mod in MODULE_ORDER:  # a module that was switched off loses its settings
                if mod not in self._data.get(CONF_MODULES, []):
                    self._data.pop(mod, None)
            return await self._next_module_step()
        tank = self._data.get(CONF_TANK_TYPE)
        keep = list(self._data.get(CONF_MODULES) or []) + list(self._saved.get(CONF_MODULES) or [])
        return self.async_show_form(
            step_id="modules",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MODULES, default=tank_default_modules(tank)): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=tank_modules(tank, keep),
                            multiple=True,
                            translation_key="modules",
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
        )

    async def _next_module_step(self):
        """Run the setup step of the next enabled module, then notifications, then finish."""
        mods = self._data.get(CONF_MODULES, [])
        for mod in MODULE_ORDER:
            if mod in mods and mod not in self._data:
                if mod == "pumps":
                    self._pumps: list[dict[str, Any]] = []
                if mod == "additives":
                    self._additives: list[dict[str, Any]] = []
                if mod == "filters":
                    self._filters: list[dict[str, Any]] = []
                return await getattr(self, f"async_step_{mod}")()
        if CONF_NOTIFY not in self._data:
            return await self.async_step_notifications()
        return await self.async_step_confirm()

    async def async_step_light(self, user_input: dict[str, Any] | None = None):
        """Light module, part 1: what kind of light is it? Decides which fields come next."""
        if user_input is not None:
            self._light: dict[str, Any] = {CONF_LIGHT_STAGE: user_input[CONF_LIGHT_STAGE]}
            return await self.async_step_light_setup()
        return self.async_show_form(
            step_id="light",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_LIGHT_STAGE, default=str(LIGHT_STAGES[0])): _select(
                        [str(s) for s in LIGHT_STAGES], "light_stage"
                    ),
                }
            ),
        )

    async def async_step_light_setup(self, user_input: dict[str, Any] | None = None):
        """Light module, part 2: fields depend on the stage.

        Stage 1 (switch only): one switch/light, schedule. No sunrise (nothing to dim).
        Stage 2-4 (lamp HA can dim/colour): a light entity, optional power socket,
        schedule and sunrise/sunset duration.
        """
        stage = int(self._light[CONF_LIGHT_STAGE])
        errors: dict[str, str] = {}
        if user_input is not None:
            moon = user_input.get(CONF_MOON)
            wave = list(user_input.get(CONF_WAVE_LIGHTS) or [])
            wander = bool(user_input.get(CONF_MOON_WANDER))
            if wander and not wave:
                errors[CONF_MOON_WANDER] = "moon_wander_no_wave"  # nothing to wander over
            elif not wander and moon and (moon in wave or (moon == user_input.get(CONF_LIGHT_ENTITY) and (wave or stage == 1))):
                errors[CONF_MOON] = "moon_conflict"  # the wave or a plain switch cannot also be the moonlight
            else:
                old = {k: v for k, v in self._light.items() if k not in OLD_SOCKET_KEYS}
                self._data[CONF_LIGHT] = {**old, **user_input}
                return await self._next_module_step()

        schema: dict[Any, Any] = {}
        if stage == 1:
            schema[vol.Required(CONF_LIGHT_ENTITY)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["switch", "light"])
            )
        else:
            schema[vol.Required(CONF_LIGHT_ENTITY)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["light"])
            )
            schema[vol.Optional(CONF_LIGHT_SOCKET)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["switch"])
            )
        schema[vol.Optional(CONF_LIGHT_POWER)] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["sensor"], device_class=["power"])
        )
        schema[vol.Required(CONF_LIGHT_ON, default="08:00:00")] = selector.TimeSelector()
        schema[vol.Required(CONF_LIGHT_OFF, default="16:00:00")] = selector.TimeSelector()
        schema[vol.Optional(CONF_LIGHT_OVERHEAT, default=0)] = _num(0, 50, 0.5, "°C")
        if stage >= 2:
            schema[vol.Optional(CONF_LIGHT_BRIGHTNESS, default=100)] = _num(1, 100, 1, "%")
        # duration of sunrise/sunset: dimmable lamps, and on/off lamps with a light wave
        schema[vol.Optional(CONF_LIGHT_RAMP, default=60)] = selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0, max=180, step=5, unit_of_measurement="min",
                mode=selector.NumberSelectorMode.BOX,
            )
        )
        # optional light wave: several lamps or segments, one after another, in this order (left to right)
        schema[vol.Optional(CONF_WAVE_LIGHTS)] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["switch", "light"] if stage == 1 else ["light"], multiple=True, reorder=True)
        )
        schema[vol.Optional(CONF_WAVE_REVERSE, default=True)] = bool
        if stage >= 3:
            schema[vol.Optional(CONF_DAY_COLOR_MODE, default=DAY_COLOR_MODES[0])] = _select(DAY_COLOR_MODES, "day_color_mode")
            schema[vol.Optional(CONF_DAY_KELVIN, default=4500)] = _num(2000, 6500, 100, "K")
            schema[vol.Optional(CONF_DAY_RGB, default=[255, 255, 255])] = selector.ColorRGBSelector()
            schema[vol.Optional(CONF_DAY_WHITE, default=0)] = _num(0, 100, 1, "%")
        # optional moonlight: a separate lamp, or the main lamp itself (dimmable, without a wave)
        schema[vol.Optional(CONF_MOON)] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["light", "switch"])
        )
        schema[vol.Optional(CONF_MOON_MODE, default=MOON_MODES[0])] = _select(MOON_MODES, "moon_mode")
        schema[vol.Optional(CONF_MOON_WANDER, default=False)] = bool
        schema[vol.Optional(CONF_MOON_ON, default="20:30:00")] = selector.TimeSelector()
        schema[vol.Optional(CONF_MOON_OFF, default="23:00:00")] = selector.TimeSelector()
        schema[vol.Optional(CONF_MOON_PCT, default=5)] = _num(1, 30, 1, "%")
        schema[vol.Optional(CONF_MOON_RGB, default=MOON_RGB_DEFAULT)] = selector.ColorRGBSelector()
        return self.async_show_form(
            errors=errors,
            step_id="light_setup",
            data_schema=vol.Schema(schema),
            description_placeholders={"stage": str(stage)},
        )

    async def async_step_pumps(self, user_input: dict[str, Any] | None = None):
        """Pumps: any number, each with a type (water, air, internal/external filter)."""
        if user_input is not None:
            again = user_input.pop(CONF_ADD_ANOTHER, False)
            self._pumps.append(user_input)
            if again:
                return await self.async_step_pumps()
            self._data[CONF_PUMPS] = self._pumps
            return await self._next_module_step()
        return self.async_show_form(
            step_id="pumps",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PUMP_NAME): str,
                    vol.Required(CONF_PUMP_TYPE, default=PUMP_TYPES[0]): _select(
                        PUMP_TYPES, "pump_type"
                    ),
                    vol.Required(CONF_PUMP_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["switch"])
                    ),
                    vol.Optional(CONF_PUMP_POWER): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["sensor"], device_class=["power"])
                    ),
                    vol.Required(CONF_PUMP_MODE, default=PUMP_MODES[0]): _select(PUMP_MODES, "pump_mode"),
                    vol.Optional(CONF_PUMP_ON_MIN, default=15): _num(1, 1440, 1, "min"),
                    vol.Optional(CONF_PUMP_OFF_MIN, default=45): _num(1, 1440, 1, "min"),
                    vol.Required(CONF_PUMP_PAUSE_FEEDING, default=True): bool,
                    vol.Required(CONF_ADD_ANOTHER, default=False): bool,
                }
            ),
            description_placeholders={"count": str(len(self._pumps))},
        )

    async def async_step_notifications(self, user_input: dict[str, Any] | None = None):
        """Warnings: which phone(s) get notifications, and after how long an alarm fires."""
        if user_input is not None:
            self._data[CONF_NOTIFY] = user_input
            return await self._next_module_step()
        services = self.hass.services.async_services().get("notify", {})
        options = sorted(f"notify.{name}" for name in services if name != "send_message")
        return self.async_show_form(
            step_id="notifications",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_NOTIFY_SERVICES, default=[]): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            custom_value=True,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Required(CONF_ALARM_DELAY, default=15): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0, max=120, step=1, unit_of_measurement="min",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(CONF_STALE_MIN, default=360): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0, max=1440, step=10, unit_of_measurement="min",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Optional(CONF_FLAT_HOURS, default=4): _num(0, 48, 1, "h"),
                    vol.Required(CONF_RESTORE_MIN, default=30): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=1, max=240, step=1, unit_of_measurement="min",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                }
            ),
        )

    # ------------------------------------------------------------------ fan
    async def async_step_fan(self, user_input: dict[str, Any] | None = None):
        """Fan: a switch, optionally driven by a sensor (humidity or temperature)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            times = parse_times(user_input.get(CONF_FIXED_TIMES))
            if times is None:
                errors[CONF_FIXED_TIMES] = "bad_times"
            else:
                user_input[CONF_FIXED_TIMES] = format_times(times)
                self._data[CONF_FAN] = user_input
                return await self._next_module_step()
        return self.async_show_form(
            errors=errors,
            step_id="fan",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["switch", "fan"])
                    ),
                    vol.Optional(CONF_POWER_SENSOR): _power_sensor(),
                    vol.Optional(CONF_TRIGGER_SENSOR): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=["sensor"], device_class=["humidity", "temperature"]
                        )
                    ),
                    vol.Optional(CONF_MIN_POWER, default=1): _num(0, 500, 0.5, "W"),
                    vol.Optional(CONF_ON_ABOVE, default=80): _num(0, 100, 1),
                    vol.Optional(CONF_OFF_BELOW, default=70): _num(0, 100, 1),
                    vol.Optional(CONF_RUN_MIN, default=0): _num(0, 240, 1, "min"),
                    vol.Optional(CONF_MIN_RUN, default=5): _num(0, 60, 1, "min"),
                    vol.Optional(CONF_MIN_PAUSE, default=10): _num(0, 240, 1, "min"),
                    vol.Optional(CONF_FAN_AFTER_MISTER, default=0): _num(0, 240, 5, "min"),
                    vol.Optional(CONF_FAN_NO_EFFECT, default=30): _num(0, 240, 5, "min"),
                    vol.Optional(CONF_FIXED_TIMES): selector.TextSelector(),
                    vol.Optional(CONF_FIXED_RUN, default=10): _num(1, 120, 1, "min"),
                }
            ),
        )

    # --------------------------------------------------------------- heater
    async def async_step_heater(self, user_input: dict[str, Any] | None = None):
        """Heater, part 1: stage 1 on/off, 2 with power measurement, 3 with sensor + hard cut-off."""
        if user_input is not None:
            self._heater: dict[str, Any] = {CONF_HEATER_STAGE: user_input[CONF_HEATER_STAGE]}
            return await self.async_step_heater_setup()
        return self.async_show_form(
            step_id="heater",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HEATER_STAGE, default=str(HEATER_STAGES[0])): _select(
                        [str(s) for s in HEATER_STAGES], "heater_stage"
                    )
                }
            ),
        )

    def _saved_heater_setback(self) -> bool:
        return bool(((self._saved or {}).get(CONF_HEATER) or {}).get(CONF_NIGHT_SETBACK))

    async def async_step_heater_setup(self, user_input: dict[str, Any] | None = None):
        """Heater, part 2: fields depend on the stage."""
        stage = int(self._heater[CONF_HEATER_STAGE])
        if user_input is not None:
            self._data[CONF_HEATER] = {**self._heater, **user_input}
            return await self._next_module_step()
        schema: dict[Any, Any] = {
            vol.Required(CONF_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["switch"])
            )
        }
        if stage >= 2:
            key = vol.Required if stage == 2 else vol.Optional
            schema[key(CONF_POWER_SENSOR)] = _power_sensor()
            schema[vol.Optional(CONF_MIN_POWER, default=5)] = _num(0, 2000, 1, "W")
        if stage >= 3:
            schema[vol.Required(CONF_TEMP_SENSORS)] = selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["sensor"], device_class=["temperature"], multiple=True
                )
            )
            dflt = _HEATER_DEFAULTS["terrarium" if self._data.get(CONF_TANK_TYPE) == "terrarium" else "water"]
            schema[vol.Required(CONF_ON_BELOW, default=dflt[CONF_ON_BELOW])] = _num(5, 40, 0.1, "°C")
            schema[vol.Required(CONF_OFF_ABOVE, default=dflt[CONF_OFF_ABOVE])] = _num(5, 40, 0.1, "°C")
            schema[vol.Required(CONF_HARD_OFF, default=dflt[CONF_HARD_OFF])] = _num(5, 45, 0.1, "°C")
            schema[vol.Optional(CONF_ALARM_LOW, default=dflt[CONF_ALARM_LOW])] = _num(0, 40, 0.1, "°C")
        # night setback: only for terrariums (heating the air/ground); water should stay constant. Kept visible
        # where it was already set, so it can be switched off again.
        if stage >= 3 and (self._data.get(CONF_TANK_TYPE) == "terrarium" or self._saved_heater_setback()):
            schema[vol.Optional(CONF_NIGHT_SETBACK, default=0)] = _num(0, NIGHT_SETBACK_MAX, 0.5, "°C")
            schema[vol.Optional(CONF_SETBACK_FROM, default="22:00:00")] = selector.TimeSelector()
            schema[vol.Optional(CONF_SETBACK_TO, default="07:00:00")] = selector.TimeSelector()
        return self.async_show_form(
            step_id="heater_setup",
            data_schema=vol.Schema(schema),
            description_placeholders={"stage": str(stage)},
        )

    # --------------------------------------------------------------- mister
    async def async_step_mister(self, user_input: dict[str, Any] | None = None):
        """Mister: switch, humidity sensor, day/night windows, protection against endless running."""
        errors: dict[str, str] = {}
        if user_input is not None:
            times = parse_times(user_input.get(CONF_FIXED_TIMES))
            if times is None:
                errors[CONF_FIXED_TIMES] = "bad_times"
            else:
                user_input[CONF_FIXED_TIMES] = format_times(times)
                self._data[CONF_MISTER] = user_input
                return await self._next_module_step()
        return self.async_show_form(
            errors=errors,
            step_id="mister",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["switch"])
                    ),
                    vol.Optional(CONF_HUMIDITY_SENSOR): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["sensor"], device_class=["humidity"])
                    ),
                    vol.Required(CONF_DAY_START, default="07:00:00"): selector.TimeSelector(),
                    vol.Required(CONF_NIGHT_START, default="21:00:00"): selector.TimeSelector(),
                    vol.Required(CONF_DAY_ON_BELOW, default=60): _num(0, 100, 1, "%"),
                    vol.Required(CONF_DAY_OFF_ABOVE, default=75): _num(0, 100, 1, "%"),
                    vol.Required(CONF_NIGHT_ON_BELOW, default=75): _num(0, 100, 1, "%"),
                    vol.Required(CONF_NIGHT_OFF_ABOVE, default=85): _num(0, 100, 1, "%"),
                    vol.Required(CONF_MAX_RUNTIME, default=10): _num(1, 240, 1, "min"),
                    vol.Required(CONF_MIN_PAUSE, default=10): _num(0, 240, 1, "min"),
                    vol.Optional(CONF_FIXED_TIMES): selector.TextSelector(),
                    vol.Optional(CONF_FIXED_RUN, default=3): _num(1, 60, 1, "min"),
                    # optional water reservoir: warning and no misting while it is empty
                    vol.Optional(CONF_RESERVOIR): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["binary_sensor", "sensor", "input_boolean"])
                    ),
                    vol.Optional(CONF_RESERVOIR_EMPTY_STATE, default="on"): _select(["on", "off"], "topup_low_state"),
                    vol.Optional(CONF_RESERVOIR_MIN, default=0): _num(0, 10000, 0.1),
                }
            ),
        )

    # -------------------------------------------------------------- sensors
    async def async_step_sensors(self, user_input: dict[str, Any] | None = None):
        """Sensors: several water temperature sensors are averaged; air values are optional."""
        errors: dict[str, str] = {}
        if user_input is not None:
            warm = user_input.get(CONF_LAND_WARM)
            if warm and warm == user_input.get(CONF_LAND_COOL):
                errors[CONF_LAND_COOL] = "same_land_sensor"  # one sensor cannot show a difference
            else:
                self._data[CONF_SENSORS] = user_input
                return await self._next_module_step()
        fields: list[tuple[Any, Any]] = [
            (vol.Optional(CONF_WATER_TEMP), selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor"], device_class=["temperature"], multiple=True))),
            (vol.Optional(CONF_AIR_TEMP), selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor"], device_class=["temperature"]))),
            (vol.Optional(CONF_AIR_HUMIDITY), selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor"], device_class=["humidity"]))),
            (vol.Optional(CONF_AIR_ALARM_LOW, default=16.0), _num(0, 40, 0.5, "°C")),
            (vol.Optional(CONF_AIR_ALARM_HIGH, default=30.0), _num(0, 50, 0.5, "°C")),
            (vol.Optional(CONF_HUM_ALARM_LOW, default=0), _num(0, 100, 1, "%")),
            (vol.Optional(CONF_WATER_ALARM_HIGH, default=0), _num(0, 45, 0.5, "°C")),
            # temperature gradient on land: only warnings, nothing is switched
            (vol.Optional(CONF_LAND_WARM), selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor"], device_class=["temperature"]))),
            (vol.Optional(CONF_LAND_COOL), selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor"], device_class=["temperature"]))),
            (vol.Optional(CONF_LAND_WARM_MIN, default=0), _num(0, 60, 0.5, "°C")),
            (vol.Optional(CONF_LAND_COOL_MAX, default=0), _num(0, 60, 0.5, "°C")),
        ]
        tank = self._data.get(CONF_TANK_TYPE)
        old = self._saved.get(CONF_SENSORS) or {}
        schema = {
            key: sel for key, sel in fields
            if self._sensor_field_shown(str(getattr(key, "schema", key)), tank, old)
        }
        return self.async_show_form(step_id="sensors", errors=errors, data_schema=vol.Schema(schema))

    @staticmethod
    def _sensor_field_shown(field: str, tank: str | None, old: dict[str, Any]) -> bool:
        """A field is asked when it fits the tank type, or when it already holds a value (never lose a setting)."""
        fits = _SENSOR_FIELDS_FOR.get(field)
        if fits is None or tank not in TANK_TYPES or tank in fits:
            return True
        return old.get(field) not in (None, "", [], 0, 0.0)

    # -------------------------------------------------------------- feeding
    async def async_step_feeding(self, user_input: dict[str, Any] | None = None):
        """Feeding plan, part 1: up to three feeding times a day and the reminder."""
        if user_input is not None:
            self._feeding: dict[str, Any] = dict(user_input)
            return await self.async_step_feeding_foods()
        return self.async_show_form(
            step_id="feeding",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_FEED_TIME_1, default="09:00:00"): selector.TimeSelector(),
                    vol.Optional(CONF_FEED_TIME_2): selector.TimeSelector(),
                    vol.Optional(CONF_FEED_TIME_3): selector.TimeSelector(),
                    vol.Required(CONF_FEED_REMINDER, default=True): bool,
                    vol.Optional(CONF_FEEDER): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["switch", "button", "input_button", "script"])
                    ),
                    vol.Optional(CONF_FEEDER_PULSE, default=3): _num(0, 60, 1, "s"),
                    vol.Optional(CONF_FEEDER_MODE, default=True): bool,
                }
            ),
        )

    async def async_step_feeding_foods(self, user_input: dict[str, Any] | None = None):
        """Feeding plan, part 2: which foods do you use? Pick suggestions or type your own."""
        if user_input is not None:
            foods = list(user_input.get(CONF_FEED_FOODS) or [])
            self._feeding[CONF_FEED_FOODS] = foods
            if not foods:
                self._feeding[CONF_FEED_PLAN] = {}
                self._data[CONF_FEEDING] = self._feeding
                return await self._next_module_step()
            return await self.async_step_feeding_plan()
        suggestions = FOOD_SUGGESTIONS[LANGS[lang_index(self.hass.config.language)]]
        return self.async_show_form(
            step_id="feeding_foods",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_FEED_FOODS, default=[]): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=suggestions,
                            multiple=True,
                            custom_value=True,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_feeding_plan(self, user_input: dict[str, Any] | None = None):
        """Feeding plan, part 3: the weekly calendar. For every weekday tick what is fed."""
        foods = self._feeding[CONF_FEED_FOODS]
        if user_input is not None:
            self._feeding[CONF_FEED_PLAN] = {d: list(user_input.get(d) or []) for d in WEEKDAYS}
            self._data[CONF_FEEDING] = self._feeding
            return await self._next_module_step()
        return self.async_show_form(
            step_id="feeding_plan",
            data_schema=vol.Schema(
                {
                    vol.Optional(day, default=[]): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=foods,
                            multiple=True,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                    for day in WEEKDAYS
                }
            ),
        )

    # -------------------------------------------------------- water changes
    async def async_step_water_changes(self, user_input: dict[str, Any] | None = None):
        """Water changes: how often, how much, reminder."""
        if user_input is not None:
            self._data[CONF_WATER_CHANGES] = user_input
            return await self._next_module_step()
        return self.async_show_form(
            step_id="water_changes",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_WC_INTERVAL, default=7): _num(1, 90, 1, "d"),
                    vol.Optional(CONF_WC_VOLUME): _num(1, 5000, 1, "l"),
                    vol.Required(CONF_WC_PERCENT, default=30): _num(5, 90, 5, "%"),
                    vol.Required(CONF_WC_REMINDER, default=True): bool,
                    vol.Required(CONF_WC_TIME, default="18:00:00"): selector.TimeSelector(),
                }
            ),
        )

    # ------------------------------------------------------------ additives
    async def async_step_additives(self, user_input: dict[str, Any] | None = None):
        """Additives (fertiliser, conditioner, ...): any number, each with a dose and an interval."""
        if user_input is not None:
            again = user_input.pop(CONF_ADD_ANOTHER, False)
            self._additives.append(user_input)
            if again:
                return await self.async_step_additives()
            self._data[CONF_ADDITIVES] = self._additives
            return await self._next_module_step()
        return self.async_show_form(
            step_id="additives",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDITIVE_NAME): str,
                    vol.Optional(CONF_ADDITIVE_DOSE): str,
                    vol.Required(CONF_ADDITIVE_INTERVAL, default=7): _num(1, 90, 1, "d"),
                    vol.Required(CONF_ADD_ANOTHER, default=False): bool,
                }
            ),
            description_placeholders={"count": str(len(self._additives))},
        )

    # -------------------------------------------------------------- filters
    async def async_step_filters(self, user_input: dict[str, Any] | None = None):
        """Filter maintenance: any number of filters, each cleaned every so many days (reminder + logbook)."""
        if user_input is not None:
            again = user_input.pop(CONF_ADD_ANOTHER, False)
            self._filters.append(user_input)
            if again:
                return await self.async_step_filters()
            self._data[CONF_FILTERS] = self._filters
            return await self._next_module_step()
        return self.async_show_form(
            step_id="filters",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_FILTER_NAME): str,
                    vol.Required(CONF_FILTER_INTERVAL, default=28): _num(1, 365, 1, "d"),
                    vol.Required(CONF_ADD_ANOTHER, default=False): bool,
                }
            ),
            description_placeholders={"count": str(len(self._filters))},
        )

    # ---------------------------------------------------------------- top-up
    async def async_step_topup(self, user_input: dict[str, Any] | None = None):
        """Water level: float switch or level sensor, optional top-up pump with hard limits, overflow and leak sensors."""
        errors: dict[str, str] = {}
        if user_input is not None:
            lvl = str(user_input.get(CONF_TOPUP_LEVEL) or "")
            fill = float(user_input.get(CONF_TOPUP_FILL_BELOW) or 0)
            full = float(user_input.get(CONF_TOPUP_FULL_ABOVE) or 0)
            if lvl.startswith("sensor.") and not fill:
                errors[CONF_TOPUP_FILL_BELOW] = "level_limits"  # a number needs a limit, else the pump never runs
            elif lvl.startswith("sensor.") and full and full < fill:
                errors[CONF_TOPUP_FULL_ABOVE] = "level_limits"
            elif float(user_input.get(CONF_TOPUP_MAX_DAY) or 0) < float(user_input.get(CONF_TOPUP_MAX_RUN) or 0):
                errors[CONF_TOPUP_MAX_DAY] = "day_below_run"
            else:
                self._data[CONF_TOPUP] = user_input
                return await self._next_module_step()
        return self.async_show_form(
            errors=errors,
            step_id="topup",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TOPUP_LEVEL): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["binary_sensor", "sensor"])
                    ),
                    vol.Required(CONF_TOPUP_LOW_STATE, default="on"): _select(["on", "off"], "topup_low_state"),
                    vol.Optional(CONF_TOPUP_FILL_BELOW, default=0): _num(0, 10000, 0.1),
                    vol.Optional(CONF_TOPUP_FULL_ABOVE, default=0): _num(0, 10000, 0.1),
                    vol.Optional(CONF_TOPUP_PUMP): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["switch"])
                    ),
                    vol.Required(CONF_TOPUP_MAX_RUN, default=60): _num(5, 900, 5, "s"),
                    vol.Required(CONF_TOPUP_MAX_DAY, default=300): _num(5, 7200, 5, "s"),
                    vol.Required(CONF_TOPUP_PAUSE, default=30): _num(0, 1440, 1, "min"),
                    vol.Optional(CONF_TOPUP_OVERFLOW): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["binary_sensor"])
                    ),
                    vol.Optional(CONF_TOPUP_LEAK): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["binary_sensor"], multiple=True)
                    ),
                }
            ),
        )

    # ------------------------------------------------------------------ UVB
    async def async_step_uvb(self, user_input: dict[str, Any] | None = None):
        """UVB lamp: count its hours and remind when it should be replaced (it loses UVB long before it goes dark)."""
        if user_input is not None:
            self._data[CONF_UVB] = user_input
            return await self._next_module_step()
        return self.async_show_form(
            step_id="uvb",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_UVB_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["switch", "light"])
                    ),
                    vol.Required(CONF_UVB_HOURS, default=3000): _num(100, 20000, 50, "h"),
                    vol.Optional(CONF_UVB_START, default=0): _num(0, 20000, 1, "h"),
                }
            ),
        )

    # ------------------------------------------------------------------ CO2
    async def async_step_co2(self, user_input: dict[str, Any] | None = None):
        """CO2 valve: open from `lead` before light on until `early off` before light off; optional pH limit."""
        errors: dict[str, str] = {}
        with_light = "light" in (self._data.get(CONF_MODULES) or [])
        if user_input is not None:
            if not with_light and not (user_input.get(CONF_CO2_ON) and user_input.get(CONF_CO2_OFF)):
                errors["base"] = "co2_times"
            else:
                self._data[CONF_CO2] = user_input
                return await self._next_module_step()
        schema: dict[Any, Any] = {
            vol.Required(CONF_CO2_VALVE): selector.EntitySelector(selector.EntitySelectorConfig(domain=["switch"])),
            vol.Required(CONF_CO2_LEAD, default=60): _num(0, 240, 5, "min"),
            vol.Required(CONF_CO2_EARLY, default=60): _num(0, 240, 5, "min"),
        }
        if not with_light:
            schema[vol.Required(CONF_CO2_ON, default="08:00:00")] = selector.TimeSelector()
            schema[vol.Required(CONF_CO2_OFF, default="16:00:00")] = selector.TimeSelector()
        schema[vol.Optional(CONF_CO2_PH)] = selector.EntitySelector(selector.EntitySelectorConfig(domain=["sensor"]))
        schema[vol.Optional(CONF_CO2_PH_MIN, default=6.6)] = _num(5.0, 8.5, 0.05)
        return self.async_show_form(step_id="co2", data_schema=vol.Schema(schema), errors=errors)

    # --------------------------------------------------------- water values
    async def async_step_water_values(self, user_input: dict[str, Any] | None = None):
        """Water values: which ones you measure, drop or strip test (converted internally), reminder."""
        if user_input is not None:
            self._data[CONF_WATER_VALUES] = user_input
            return await self._next_module_step()
        return self.async_show_form(
            step_id="water_values",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_WV_VALUES, default=["gh", "kh", "ph", "no2", "no3"]): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=WATER_VALUES,
                            multiple=True,
                            translation_key="water_value",
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    ),
                    vol.Required(CONF_WV_METHOD, default=TEST_METHODS[0]): _select(
                        TEST_METHODS, "test_method"
                    ),
                    vol.Required(CONF_WV_INTERVAL, default=7): _num(1, 90, 1, "d"),
                    vol.Required(CONF_WV_REMINDER, default=True): bool,
                }
            ),
        )

    # ------------------------------------------------- summary / go back
    def _summary(self) -> str:
        """Readable overview of what was entered, shown before anything is saved."""
        return build_summary(self._data, self.hass.config.language)

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None):
        """Summary with menu: save, redo one module, or start over (HA has no back button)."""
        return self.async_show_menu(
            step_id="confirm",
            menu_options=["confirm_create", "schedule", "tank_type", "confirm_redo", "confirm_restart"],
            description_placeholders={"summary": self._summary()},
        )

    # ------------------------------------------------------------ schedule
    def _schedule_fields(self) -> list[tuple[str, str, str, str, Any]]:
        """All times and intervals of the tank in one list: (form field, module key, pump index or "", setting, kind)."""
        d = self._data
        mods = set(d.get(CONF_MODULES) or [])
        out: list[tuple[str, str, str, str, Any]] = []
        if CONF_LIGHT in d and "light" in mods:
            out += [("light_on", CONF_LIGHT, "", CONF_LIGHT_ON, "time"), ("light_off", CONF_LIGHT, "", CONF_LIGHT_OFF, "time")]
            if int((d[CONF_LIGHT] or {}).get(CONF_LIGHT_STAGE, 1)) >= 2 or (d[CONF_LIGHT] or {}).get(CONF_WAVE_LIGHTS):
                out.append(("light_ramp", CONF_LIGHT, "", CONF_LIGHT_RAMP, "ramp"))
        if CONF_MISTER in d and "mister" in mods:
            out += [("mister_day", CONF_MISTER, "", CONF_DAY_START, "time"), ("mister_night", CONF_MISTER, "", CONF_NIGHT_START, "time")]
        n = 0
        for i, p in enumerate(d.get(CONF_PUMPS) or []):
            if p.get(CONF_PUMP_MODE) == "interval" and n < 4:
                n += 1
                out += [(f"pump{n}_on", CONF_PUMPS, str(i), CONF_PUMP_ON_MIN, "min"),
                        (f"pump{n}_off", CONF_PUMPS, str(i), CONF_PUMP_OFF_MIN, "min")]
        if CONF_FEEDING in d and "feeding" in mods:
            out += [(f"feed_{k}", CONF_FEEDING, "", key, "time")
                    for k, key in ((1, CONF_FEED_TIME_1), (2, CONF_FEED_TIME_2), (3, CONF_FEED_TIME_3))]
        if CONF_WATER_CHANGES in d and "water_changes" in mods:
            out.append(("water_change", CONF_WATER_CHANGES, "", CONF_WC_TIME, "time"))
        return out

    def _schedule_get(self, module: str, idx: str, key: str) -> Any:
        if module == CONF_PUMPS:
            return (self._data.get(CONF_PUMPS) or [])[int(idx)].get(key)
        return (self._data.get(module) or {}).get(key)

    async def async_step_schedule(self, user_input: dict[str, Any] | None = None):
        """All on and off times in one place: light, mister day/night, pump intervals, feeding, water change."""
        fields = self._schedule_fields()
        if user_input is not None:
            for field, module, idx, key, kind in fields:
                value = user_input.get(field)
                if module == CONF_PUMPS:
                    pumps = [dict(p) for p in self._data.get(CONF_PUMPS) or []]
                    if value is not None:
                        pumps[int(idx)][key] = value
                    self._data[CONF_PUMPS] = pumps
                    continue
                part = dict(self._data.get(module) or {})
                if value in (None, ""):
                    if kind == "time" and module == CONF_FEEDING and key != CONF_FEED_TIME_1:
                        part.pop(key, None)  # the 2nd and 3rd feeding time may be empty
                else:
                    part[key] = value
                self._data[module] = part
            return await self.async_step_confirm()
        schema: dict[Any, Any] = {}
        pump_names = []
        for field, module, idx, key, kind in fields:
            cur = self._schedule_get(module, idx, key)
            if module == CONF_PUMPS and field.endswith("_on"):
                pump_names.append(f"{field[:-3].replace('pump', '')}: {(self._data[CONF_PUMPS][int(idx)].get(CONF_PUMP_NAME) or '')}")
            if kind == "time":
                key_ = vol.Required(field, default=cur) if cur and field not in ("feed_2", "feed_3") else vol.Optional(
                    field, description={"suggested_value": cur} if cur else None)
                schema[key_] = selector.TimeSelector()
            elif kind == "ramp":
                schema[vol.Required(field, default=cur if cur is not None else 60)] = _num(0, 180, 5, "min")
            else:
                schema[vol.Required(field, default=cur if cur is not None else 15)] = _num(1, 1440, 1, "min")
        if not schema:
            return await self.async_step_confirm()  # nothing with times set up yet
        return super().async_show_form(
            step_id="schedule",
            data_schema=vol.Schema(schema),
            description_placeholders={"pumps": ", ".join(pump_names) or "-"},
        )

    async def async_step_tank_type(self, user_input: dict[str, Any] | None = None):
        """Change the tank type. Only decides what the setup offers next; nothing set up is removed."""
        if user_input is not None:
            self._data[CONF_TANK_TYPE] = user_input[CONF_TANK_TYPE]
            return await self.async_step_confirm()
        return super().async_show_form(
            step_id="tank_type",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TANK_TYPE, default=self._data.get(CONF_TANK_TYPE) or "paludarium"): _select(
                        TANK_TYPES, "tank_type"
                    ),
                }
            ),
        )

    async def async_step_confirm_redo(self, user_input: dict[str, Any] | None = None):
        """Pick one module (or the warnings) and answer its questions again."""
        if user_input is not None:
            old = self._data.pop(user_input["module"], None)
            if old is not None:
                self._saved[user_input["module"]] = old
            return await self._next_module_step()
        options = [m for m in MODULE_ORDER if m in self._data.get(CONF_MODULES, [])]
        options.append(CONF_NOTIFY)
        return self.async_show_form(
            step_id="confirm_redo",
            data_schema=vol.Schema(
                {vol.Required("module"): _select(options, "redo_module")}
            ),
        )

    async def async_step_confirm_restart(self, user_input: dict[str, Any] | None = None):
        """Throw everything away and begin again at the first question."""
        self._data = {}
        return await self.async_step_user()


class AquaterraPilotConfigFlow(_SetupSteps, config_entries.ConfigFlow, domain=DOMAIN):
    """Set up one virtual tank."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(config_entry):
        return AquaterraPilotOptionsFlow()

    async def _name_error(self, user_input: dict[str, Any]) -> str | None:
        """Each tank name only once: the name is the tank's unique id."""
        uid = tank_unique_id(user_input[CONF_NAME])
        if not uid:
            return "name_empty"
        for entry in self._async_current_entries(include_ignore=False):
            if uid in (entry.unique_id, tank_unique_id(entry.data.get(CONF_NAME) or entry.title or "")):
                return "name_exists"
        await self.async_set_unique_id(uid)
        return None

    async def async_step_confirm_create(self, user_input: dict[str, Any] | None = None):
        self._abort_if_unique_id_configured()  # another setup with the same name finished in the meantime
        return self.async_create_entry(title=self._data[CONF_NAME], data=self._data)


class AquaterraPilotOptionsFlow(_SetupSteps, config_entries.OptionsFlow):
    """Change a tank later: start from the saved settings, redo only what changed."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        self._data = dict(self.config_entry.data)
        self._saved = copy.deepcopy(self._data)
        return await self.async_step_confirm()

    async def async_step_confirm_create(self, user_input: dict[str, Any] | None = None):
        self.hass.config_entries.async_update_entry(self.config_entry, data=self._data)
        return self.async_create_entry(title="", data={})

    async def async_step_confirm_restart(self, user_input: dict[str, Any] | None = None):
        """Keep name and tank type, ask everything else again."""
        keep = {k: self._data[k] for k in (CONF_NAME, CONF_TANK_TYPE) if k in self._data}
        self._data = keep
        return await self.async_step_modules()
