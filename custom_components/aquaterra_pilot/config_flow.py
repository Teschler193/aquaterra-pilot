"""Config flow for Aquaterra Pilot: virtual tank -> modules -> per-module setup."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .messages import water_change_liters
from .const import (
    CONF_ADD_ANOTHER, CONF_AIR_HUMIDITY, CONF_AIR_TEMP, CONF_ALARM_DELAY, CONF_ALARM_LOW,
    CONF_DAY_OFF_ABOVE, CONF_DAY_ON_BELOW, CONF_DAY_START, CONF_ENTITY, CONF_FAN,
    CONF_HARD_OFF, CONF_HEATER, CONF_HEATER_STAGE, CONF_HUMIDITY_SENSOR, CONF_LIGHT,
    CONF_LIGHT_ENTITY, CONF_LIGHT_OFF, CONF_LIGHT_ON, CONF_LIGHT_POWER, CONF_LIGHT_RAMP,
    CONF_LIGHT_SOCKET, CONF_LIGHT_STAGE, CONF_MAX_RUNTIME, CONF_MIN_PAUSE, CONF_MIN_POWER,
    CONF_MISTER, CONF_MODULES, CONF_NAME, CONF_NIGHT_OFF_ABOVE, CONF_NIGHT_ON_BELOW,
    CONF_NIGHT_START, CONF_NOTIFY, CONF_NOTIFY_SERVICES, CONF_OFF_ABOVE, CONF_OFF_BELOW,
    CONF_ON_ABOVE, CONF_ON_BELOW, CONF_POWER_SENSOR, CONF_PUMP_ENTITY, CONF_PUMP_NAME,
    CONF_PUMP_POWER, CONF_PUMP_TYPE, CONF_PUMPS, CONF_SENSORS, CONF_TANK_TYPE,
    CONF_TEMP_SENSORS, CONF_TRIGGER_SENSOR, CONF_WATER_TEMP, DOMAIN, HEATER_STAGES,
    LIGHT_STAGES, MODULE_ORDER, MODULES, PUMP_TYPES, TANK_TYPES,
    CONF_LIGHT_BRIGHTNESS, CONF_ADDITIVE_DOSE, CONF_ADDITIVE_INTERVAL, CONF_ADDITIVE_NAME, CONF_ADDITIVES,
    CONF_FEED_FOODS, CONF_FEED_PLAN, FOOD_SUGGESTIONS, WEEKDAYS, CONF_FEED_REMINDER, CONF_FEED_TIME_1, CONF_FEED_TIME_2, CONF_FEED_TIME_3,
    CONF_FEEDING, CONF_WATER_CHANGES, CONF_WATER_VALUES, CONF_WC_INTERVAL, CONF_WC_PERCENT, CONF_WC_VOLUME,
    CONF_WC_REMINDER, CONF_WC_TIME, CONF_WV_INTERVAL, CONF_WV_METHOD, CONF_WV_REMINDER,
    CONF_WV_VALUES, TEST_METHODS, WATER_VALUES,
)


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


def _power_sensor() -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["sensor"], device_class=["power"])
    )


class AquaterraPilotConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up one virtual tank."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_modules()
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
        )

    async def async_step_modules(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return await self._next_module_step()
        return self.async_show_form(
            step_id="modules",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MODULES, default=[]): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=MODULES,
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
        if user_input is not None:
            self._data[CONF_LIGHT] = {**self._light, **user_input}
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
        if stage >= 2:
            schema[vol.Optional(CONF_LIGHT_BRIGHTNESS, default=100)] = _num(1, 100, 1, "%")
            schema[vol.Optional(CONF_LIGHT_RAMP, default=60)] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=180, step=5, unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            )
        return self.async_show_form(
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
                }
            ),
        )

    # ------------------------------------------------------------------ fan
    async def async_step_fan(self, user_input: dict[str, Any] | None = None):
        """Fan: a switch, optionally driven by a sensor (humidity or temperature)."""
        if user_input is not None:
            self._data[CONF_FAN] = user_input
            return await self._next_module_step()
        return self.async_show_form(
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
                    vol.Optional(CONF_ON_ABOVE, default=80): _num(0, 100, 1),
                    vol.Optional(CONF_OFF_BELOW, default=70): _num(0, 100, 1),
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
            schema[vol.Required(CONF_ON_BELOW, default=22.0)] = _num(5, 40, 0.1, "°C")
            schema[vol.Required(CONF_OFF_ABOVE, default=23.0)] = _num(5, 40, 0.1, "°C")
            schema[vol.Required(CONF_HARD_OFF, default=26.0)] = _num(5, 45, 0.1, "°C")
            schema[vol.Optional(CONF_ALARM_LOW, default=19.0)] = _num(0, 40, 0.1, "°C")
        return self.async_show_form(
            step_id="heater_setup",
            data_schema=vol.Schema(schema),
            description_placeholders={"stage": str(stage)},
        )

    # --------------------------------------------------------------- mister
    async def async_step_mister(self, user_input: dict[str, Any] | None = None):
        """Mister: switch, humidity sensor, day/night windows, protection against endless running."""
        if user_input is not None:
            self._data[CONF_MISTER] = user_input
            return await self._next_module_step()
        return self.async_show_form(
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
                    vol.Required(CONF_DAY_ON_BELOW, default=70): _num(0, 100, 1, "%"),
                    vol.Required(CONF_DAY_OFF_ABOVE, default=85): _num(0, 100, 1, "%"),
                    vol.Required(CONF_NIGHT_ON_BELOW, default=80): _num(0, 100, 1, "%"),
                    vol.Required(CONF_NIGHT_OFF_ABOVE, default=95): _num(0, 100, 1, "%"),
                    vol.Required(CONF_MAX_RUNTIME, default=10): _num(1, 240, 1, "min"),
                    vol.Required(CONF_MIN_PAUSE, default=10): _num(0, 240, 1, "min"),
                }
            ),
        )

    # -------------------------------------------------------------- sensors
    async def async_step_sensors(self, user_input: dict[str, Any] | None = None):
        """Sensors: several water temperature sensors are averaged; air values are optional."""
        if user_input is not None:
            self._data[CONF_SENSORS] = user_input
            return await self._next_module_step()
        return self.async_show_form(
            step_id="sensors",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_WATER_TEMP): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=["sensor"], device_class=["temperature"], multiple=True
                        )
                    ),
                    vol.Optional(CONF_AIR_TEMP): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["sensor"], device_class=["temperature"])
                    ),
                    vol.Optional(CONF_AIR_HUMIDITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=["sensor"], device_class=["humidity"])
                    ),
                }
            ),
        )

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
        lang = (self.hass.config.language or "en").lower()
        suggestions = FOOD_SUGGESTIONS["de" if lang.startswith("de") else "en"]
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
        d = self._data
        lines = [f"**{d.get(CONF_NAME, '')}** ({d.get(CONF_TANK_TYPE, '')})"]
        names = {
            "light": "light", "pumps": "pumps", "fan": "fan",
            "heater": "heater", "mister": "mister", "sensors": "sensors",
        }
        for mod in d.get(CONF_MODULES, []):
            value = d.get(mod)
            if mod == "pumps" and isinstance(value, list):
                detail = ", ".join(f"{p.get(CONF_PUMP_NAME)} ({p.get(CONF_PUMP_TYPE)})" for p in value)
            elif mod == "water_changes" and isinstance(value, dict):
                liters = water_change_liters(value.get(CONF_WC_VOLUME), value.get(CONF_WC_PERCENT))
                detail = ", ".join(
                    f"{k}: {v}" for k, v in value.items() if v not in (None, "", [])
                ) + (f", = {liters} l" if liters else "")
            elif mod == "additives" and isinstance(value, list):
                detail = ", ".join(str(a.get(CONF_ADDITIVE_NAME)) for a in value)
            elif isinstance(value, dict):
                detail = ", ".join(
                    f"{k}: {v}" for k, v in value.items() if v not in (None, "", [])
                )
            else:
                detail = "-"
            lines.append(f"- {names.get(mod, mod)}: {detail}")
        notify = d.get(CONF_NOTIFY, {}).get(CONF_NOTIFY_SERVICES) or []
        lines.append(f"- notifications: {', '.join(notify) if notify else '-'}")
        return "\n".join(lines)

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None):
        """Summary with menu: save, redo one module, or start over (HA has no back button)."""
        return self.async_show_menu(
            step_id="confirm",
            menu_options=["confirm_create", "confirm_redo", "confirm_restart"],
            description_placeholders={"summary": self._summary()},
        )

    async def async_step_confirm_create(self, user_input: dict[str, Any] | None = None):
        return self.async_create_entry(title=self._data[CONF_NAME], data=self._data)

    async def async_step_confirm_redo(self, user_input: dict[str, Any] | None = None):
        """Pick one module (or the warnings) and answer its questions again."""
        if user_input is not None:
            self._data.pop(user_input["module"], None)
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
