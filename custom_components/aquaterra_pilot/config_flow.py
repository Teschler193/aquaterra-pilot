"""Config flow for Aquaterra Pilot (skeleton: tank name and type)."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries

from .const import DOMAIN, TANK_TYPES


class AquaterraPilotConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the initial setup of a virtual tank."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=user_input["name"], data=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("name"): str,
                    vol.Required("tank_type", default="paludarium"): vol.In(TANK_TYPES),
                }
            ),
        )
