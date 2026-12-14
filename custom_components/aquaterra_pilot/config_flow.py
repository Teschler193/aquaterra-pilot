"""Config flow for Aquaterra Pilot: virtual tank -> modules -> per-module setup."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_LIGHT,
    CONF_LIGHT_ENTITY,
    CONF_LIGHT_OFF,
    CONF_LIGHT_ON,
    CONF_LIGHT_RAMP,
    CONF_LIGHT_SOCKET,
    CONF_LIGHT_POWER,
    CONF_ADD_ANOTHER,
    CONF_ALARM_DELAY,
    CONF_NOTIFY,
    CONF_NOTIFY_SERVICES,
    CONF_PUMPS,
    CONF_PUMP_ENTITY,
    CONF_PUMP_NAME,
    CONF_PUMP_POWER,
    CONF_PUMP_TYPE,
    PUMP_TYPES,
    CONF_LIGHT_STAGE,
    CONF_MODULES,
    CONF_NAME,
    CONF_TANK_TYPE,
    DOMAIN,
    LIGHT_STAGES,
    MODULES,
    TANK_TYPES,
)


def _select(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            translation_key=key,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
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
        if "light" in mods and CONF_LIGHT not in self._data:
            return await self.async_step_light()
        if "pumps" in mods and CONF_PUMPS not in self._data:
            self._pumps: list[dict[str, Any]] = []
            return await self.async_step_pumps()
        if CONF_NOTIFY not in self._data:
            return await self.async_step_notifications()
        return self.async_create_entry(title=self._data[CONF_NAME], data=self._data)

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
