"""Aquaterra Pilot - bundles tank automations for aquariums, paludariums and terrariums."""
from __future__ import annotations

import json
from pathlib import Path

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .card_entities import card_entities
from .const import DOMAIN
from .runtime import TankRuntime

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [Platform.SWITCH, Platform.SENSOR, Platform.BINARY_SENSOR]

FRONTEND_URL = f"/{DOMAIN}"
CARD_FILE = "aquaterra-pilot-card.js"


def _version() -> str:
    manifest = Path(__file__).parent / "manifest.json"
    return json.loads(manifest.read_text()).get("version", "0")


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tanks"})
@callback
def ws_tanks(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Tell the dashboard card which entities each set-up tank uses, so nobody has to type them again."""
    registry = er.async_get(hass)
    tanks = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        entities = card_entities(dict(entry.data))
        control = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_control")
        if control:
            entities["control"] = control
        tanks.append(
            {
                "entry_id": entry.entry_id,
                "name": entry.data.get("name", entry.title),
                "tank_type": entry.data.get("tank_type", ""),
                "entities": entities,
            }
        )
    connection.send_result(msg["id"], tanks)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and load it in the frontend (no manual resource needed)."""
    frontend_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(frontend_dir), cache_headers=False)]
    )
    websocket_api.async_register_command(hass, ws_tanks)
    version = await hass.async_add_executor_job(_version)
    add_extra_js_url(hass, f"{FRONTEND_URL}/{CARD_FILE}?v={version}")
    return True


async def _reload_on_change(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The options dialog saved new settings: restart the tank with them."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one tank: entities first (the control switch restores its state), then the controller."""
    runtime = TankRuntime(hass, entry)
    entry.runtime_data = runtime
    entry.async_on_unload(entry.add_update_listener(_reload_on_change))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await runtime.async_start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a tank."""
    entry.runtime_data.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
