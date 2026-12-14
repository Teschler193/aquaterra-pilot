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
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .card_entities import card_entities
from .const import DOMAIN
from .runtime import TankRuntime
from .tracking import KINDS, STRIP_SCALES

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [Platform.SWITCH, Platform.SENSOR, Platform.BINARY_SENSOR]

FRONTEND_URL = f"/{DOMAIN}"
CARD_FILE = "aquaterra-pilot-card.js"


def _version() -> str:
    manifest = Path(__file__).parent / "manifest.json"
    return json.loads(manifest.read_text()).get("version", "0")


def _test_runtimes(hass: HomeAssistant, entry_id: str | None):
    """Runtimes that are in test mode (virtual values only ever apply there)."""
    out = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        rt = getattr(entry, "runtime_data", None)
        if rt is not None and rt.io.dry_run and (entry_id is None or entry.entry_id == entry_id):
            out.append(rt)
    return out


def _runtime(hass: HomeAssistant, entry_id: str):
    entry = hass.config_entries.async_get_entry(entry_id)
    return getattr(entry, "runtime_data", None) if entry and entry.domain == DOMAIN else None


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/logbook", vol.Required("entry_id"): str})
@callback
def ws_logbook(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Logbook entries (newest first) plus what the logbook form needs to know about this tank."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    d = dict(rt.entry.data)
    mods = d.get("modules", [])
    today = (d.get("feeding") or {}).get("plan") or {}
    connection.send_result(msg["id"], {
        "entries": list(reversed(rt.log["entries"]))[:100],
        "modules": mods,
        "additives": [a.get("additive_name") for a in d.get("additives") or [] if a.get("additive_name")],
        "values": (d.get("water_values") or {}).get("values", []),
        "test_method": (d.get("water_values") or {}).get("test_method"),
        "strip_scales": {
            v: STRIP_SCALES[v] for v in (d.get("water_values") or {}).get("values", []) if v in STRIP_SCALES
        } if (d.get("water_values") or {}).get("test_method") in ("strips", "both") else {},
        "volume_l": (d.get("water_changes") or {}).get("volume_l"),
        "percent": (d.get("water_changes") or {}).get("percent"),
        "has_plan": bool(today),
        "test": rt.io.dry_run,
        "test_log": list(reversed(rt.io.sim_log))[:60] if rt.io.dry_run else [],
    })


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/log_add",
    vol.Required("entry_id"): str,
    vol.Required("kind"): vol.In(KINDS),
    vol.Optional("text"): str,
    vol.Optional("name"): str,
    vol.Optional("data"): dict,
})
@websocket_api.async_response
async def ws_log_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Add a logbook entry from the card (fed, water change, additive, water values, note)."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    entry = await rt.async_log(msg["kind"], msg.get("text", ""), msg.get("name"), msg.get("data"))
    connection.send_result(msg["id"], entry)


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
        test = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_test")
        if test:
            entities["test"] = test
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
    async def _set_virtual(call) -> None:
        for rt in _test_runtimes(hass, call.data.get("entry_id")):
            await rt.async_set_virtual(call.data["entity_id"], str(call.data["state"]), call.data.get("attributes"))

    async def _clear_virtual(call) -> None:
        for rt in _test_runtimes(hass, call.data.get("entry_id")):
            await rt.async_clear_virtual()

    async def _set_speed(call) -> None:
        for rt in _test_runtimes(hass, call.data.get("entry_id")):
            await rt.async_set_speed(call.data["speed"])

    async def _self_test(call) -> dict:
        out = {}
        for entry in hass.config_entries.async_entries(DOMAIN):
            rt = getattr(entry, "runtime_data", None)
            if rt is not None and call.data.get("entry_id") in (None, entry.entry_id):
                out[entry.title] = await rt.async_self_test()
        return out

    hass.services.async_register(
        DOMAIN, "self_test", _self_test, schema=vol.Schema({vol.Optional("entry_id"): str}),
        supports_response=SupportsResponse.OPTIONAL)
    async def _feeding_mode(call) -> None:
        for entry in hass.config_entries.async_entries(DOMAIN):
            rt = getattr(entry, "runtime_data", None)
            if rt is not None and call.data.get("entry_id") in (None, entry.entry_id):
                await rt.async_set_feeding(call.data.get("enabled", True), call.data.get("minutes"))

    hass.services.async_register(DOMAIN, "feeding_mode", _feeding_mode, schema=vol.Schema({
        vol.Optional("enabled"): bool, vol.Optional("minutes"): vol.Coerce(float), vol.Optional("entry_id"): str}))
    hass.services.async_register(DOMAIN, "set_speed", _set_speed, schema=vol.Schema({
        vol.Required("speed"): vol.Coerce(float), vol.Optional("entry_id"): str}))
    hass.services.async_register(DOMAIN, "set_virtual", _set_virtual, schema=vol.Schema({
        vol.Required("entity_id"): str, vol.Required("state"): vol.Coerce(str),
        vol.Optional("attributes"): dict, vol.Optional("entry_id"): str}))
    hass.services.async_register(DOMAIN, "clear_virtual", _clear_virtual, schema=vol.Schema({vol.Optional("entry_id"): str}))
    websocket_api.async_register_command(hass, ws_tanks)
    websocket_api.async_register_command(hass, ws_logbook)
    websocket_api.async_register_command(hass, ws_log_add)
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
