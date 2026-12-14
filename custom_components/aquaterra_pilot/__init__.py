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
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.typing import ConfigType

from .card_entities import card_entities
from .const import DOMAIN

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

FRONTEND_URL = f"/{DOMAIN}"
CARD_FILE = "aquaterra-pilot-card.js"


def _version() -> str:
    manifest = Path(__file__).parent / "manifest.json"
    return json.loads(manifest.read_text()).get("version", "0")


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tanks"})
@callback
def ws_tanks(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Tell the dashboard card which entities each set-up tank uses, so nobody has to type them again."""
    tanks = [
        {
            "entry_id": entry_id,
            "name": data.get("name", ""),
            "tank_type": data.get("tank_type", ""),
            "entities": card_entities(data),
        }
        for entry_id, data in hass.data.get(DOMAIN, {}).items()
    ]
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


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Aquaterra Pilot from a config entry."""
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = dict(entry.data)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True
