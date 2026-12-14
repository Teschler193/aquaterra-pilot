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
        """Run the setup step of the next enabled module, then finish."""
        if "light" in self._data.get(CONF_MODULES, []) and CONF_LIGHT not in self._data:
            return await self.async_step_light()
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
