"""Aquaterra Pilot - bundles tank automations for aquariums, paludariums and terrariums."""
from __future__ import annotations

import json
import logging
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
from homeassistant.helpers import restore_state
from homeassistant.helpers.typing import ConfigType

from .card_entities import card_devices, card_entities
from .dashboard import ICON, TITLE, URL_PATH, register_dashboard
from .maintenance import MAX_MIN, MIN_MIN
from .messages import alarm_text
from .permissions import check_call, may_control, may_read
from .summary import build_summary
from .const import DOMAIN
from .runtime import TankRuntime
from .tracking import KINDS, STRIP_SCALES, VALUE_UNITS, clean_input, kind_label, water_history

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [
    Platform.SWITCH, Platform.SENSOR, Platform.BINARY_SENSOR, Platform.NUMBER, Platform.TIME, Platform.BUTTON, Platform.LIGHT,
]

FRONTEND_URL = f"/{DOMAIN}"
CARD_FILE = "aquaterra-pilot-card.js"
DASHBOARD_FILE = "aquaterra-pilot-dashboard.js"
PANEL_FILE = "aquaterra-pilot-panel.js"


def _version() -> str:
    manifest = Path(__file__).parent / "manifest.json"
    return json.loads(manifest.read_text()).get("version", "0")


def _runtime(hass: HomeAssistant, entry_id: str):
    entry = hass.config_entries.async_get_entry(entry_id)
    return getattr(entry, "runtime_data", None) if entry and entry.domain == DOMAIN else None


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/overview", vol.Required("entry_id"): str})
@callback
def ws_overview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Everything the tank's own page shows next to the card: setup in words, warnings, latest logbook entries."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    if not may_read(hass, connection.user, msg["entry_id"]):
        connection.send_error(msg["id"], "unauthorized", "Not allowed for this user")
        return
    lang = hass.config.language
    c = rt.controller
    connection.send_result(msg["id"], {
        "name": rt.entry.title,
        "control": c.enabled,
        "summary": build_summary(dict(rt.entry.data), lang),
        "warnings": [alarm_text(k, p, lang) for k, p in c.book.active.items()],
        "entries": [{**e, "label": kind_label(e.get("kind", ""), lang)} for e in list(reversed(rt.log["entries"]))[:20]],
        "preview_log": list(reversed(c.preview))[:20] if not c.enabled else [],
    })


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/logbook", vol.Required("entry_id"): str})
@callback
def ws_logbook(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Logbook entries (newest first) plus what the logbook form needs to know about this tank."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    if not may_read(hass, connection.user, msg["entry_id"]):
        connection.send_error(msg["id"], "unauthorized", "Not allowed for this user")
        return
    d = dict(rt.entry.data)
    mods = d.get("modules", [])
    today = (d.get("feeding") or {}).get("plan") or {}
    connection.send_result(msg["id"], {
        "entries": list(reversed(rt.log["entries"]))[:100],
        "modules": mods,
        "additives": [a.get("additive_name") for a in d.get("additives") or [] if a.get("additive_name")],
        "filters": [f.get("filter_name") for f in d.get("filters") or [] if f.get("filter_name")] if "filters" in mods else [],
        "values": (d.get("water_values") or {}).get("values", []),
        "test_method": (d.get("water_values") or {}).get("test_method"),
        "strip_scales": {
            v: STRIP_SCALES[v] for v in (d.get("water_values") or {}).get("values", []) if v in STRIP_SCALES
        } if (d.get("water_values") or {}).get("test_method") in ("strips", "both") else {},
        "volume_l": (d.get("water_changes") or {}).get("volume_l"),
        "percent": (d.get("water_changes") or {}).get("percent"),
        "has_plan": bool(today),
        "preview": not rt.controller.enabled,
        "preview_log": list(reversed(rt.controller.preview))[:300] if not rt.controller.enabled else [],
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
    if not may_control(hass, connection.user, msg["entry_id"]):
        connection.send_error(msg["id"], "unauthorized", "Not allowed for this user")
        return
    text, name, data = clean_input(msg["kind"], msg.get("text", ""), msg.get("name"), msg.get("data"))
    if msg["kind"] == "water_values" and not data:
        connection.send_error(msg["id"], "invalid_format", "No usable water value")
        return
    entry = await rt.async_log(msg["kind"], text, name, data)
    connection.send_result(msg["id"], entry)


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/log_delete",
    vol.Required("entry_id"): str,
    vol.Required("log_id"): str,
})
@websocket_api.async_response
async def ws_log_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Delete a logbook entry that was entered by mistake."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    if not may_control(hass, connection.user, msg["entry_id"]):
        connection.send_error(msg["id"], "unauthorized", "Not allowed for this user")
        return
    removed = await rt.async_log_delete(msg["log_id"])
    if removed is None:
        connection.send_error(msg["id"], "not_found", "Unknown logbook entry")
        return
    connection.send_result(msg["id"], removed)


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/log_update",
    vol.Required("entry_id"): str,
    vol.Required("log_id"): str,
    vol.Required("data"): dict,
})
@websocket_api.async_response
async def ws_log_update(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Correct the values of a water value test."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    if not may_control(hass, connection.user, msg["entry_id"]):
        connection.send_error(msg["id"], "unauthorized", "Not allowed for this user")
        return
    entry = await rt.async_log_update(msg["log_id"], msg["data"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Unknown water value entry")
        return
    connection.send_result(msg["id"], entry)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/water_history", vol.Required("entry_id"): str})
@callback
def ws_water_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """All water value tests of a tank (oldest first), for the history chart on the card."""
    rt = _runtime(hass, msg["entry_id"])
    if rt is None:
        connection.send_error(msg["id"], "not_found", "Unknown tank")
        return
    if not may_read(hass, connection.user, msg["entry_id"]):
        connection.send_error(msg["id"], "unauthorized", "Not allowed for this user")
        return
    values = (rt.entry.data.get("water_values") or {}).get("values", [])
    connection.send_result(msg["id"], {
        "values": values,
        "units": {v: VALUE_UNITS.get(v) for v in values},
        "tests": water_history(rt.log["entries"]),
    })


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tanks"})
@callback
def ws_tanks(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Tell the dashboard card which entities each set-up tank uses, so nobody has to type them again."""
    registry = er.async_get(hass)
    tanks = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if not may_read(hass, connection.user, entry.entry_id):
            continue
        entities = card_entities(dict(entry.data))
        control = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_control")
        if control:
            entities["control"] = control
        maintenance = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_maintenance")
        if maintenance:
            entities["maintenance"] = maintenance
        phase = registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_light_phase")
        if phase:
            entities["light_phase"] = phase
        for key in (entry.data.get("water_values") or {}).get("values", []):
            eid = registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_wv_{key}")
            if eid:
                entities[f"wv_{key}"] = eid
        tanks.append(
            {
                "entry_id": entry.entry_id,
                "name": entry.data.get("name", entry.title),
                "tank_type": entry.data.get("tank_type", ""),
                "entities": entities,
                "devices": card_devices(dict(entry.data)),
            }
        )
    connection.send_result(msg["id"], tanks)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and load it in the frontend (no manual resource needed)."""
    frontend_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(frontend_dir), cache_headers=False)]
    )

    async def _tanks(call) -> list[TankRuntime]:
        """The tanks an action is meant for. Raises when the person behind it may not control one of them."""
        found = [rt for entry in hass.config_entries.async_entries(DOMAIN)
                 if (rt := getattr(entry, "runtime_data", None)) is not None
                 and call.data.get("entry_id") in (None, entry.entry_id)]
        await check_call(hass, call.context, [rt.entry.entry_id for rt in found])
        return found

    async def _self_test(call) -> dict:
        out = {}
        for rt in await _tanks(call):
            out[rt.entry.title] = await rt.async_self_test()
        return out

    hass.services.async_register(
        DOMAIN, "self_test", _self_test, schema=vol.Schema({vol.Optional("entry_id"): str}),
        supports_response=SupportsResponse.OPTIONAL)
    async def _feeding_mode(call) -> None:
        for rt in await _tanks(call):
            await rt.async_set_feeding(call.data.get("enabled", True), call.data.get("minutes"))

    hass.services.async_register(DOMAIN, "feeding_mode", _feeding_mode, schema=vol.Schema({
        vol.Optional("enabled"): bool, vol.Optional("minutes"): vol.Coerce(float), vol.Optional("entry_id"): str}))

    async def _maintenance(call) -> None:
        for rt in await _tanks(call):
            await rt.async_set_maintenance(call.data.get("enabled", True), call.data.get("minutes"))

    hass.services.async_register(DOMAIN, "maintenance", _maintenance, schema=vol.Schema({
        vol.Optional("enabled"): bool,
        vol.Optional("minutes"): vol.All(vol.Coerce(float), vol.Range(min=MIN_MIN, max=MAX_MIN)),
        vol.Optional("entry_id"): str}))

    def _light_service(method: str):
        async def _handler(call) -> None:
            for rt in await _tanks(call):
                await getattr(rt, method)()
        return _handler

    for name, method in (("light_toggle", "async_toggle_light"), ("light_resume", "async_resume_light")):
        hass.services.async_register(
            DOMAIN, name, _light_service(method), schema=vol.Schema({vol.Optional("entry_id"): str}))
    async def _light_preview(call) -> None:
        for rt in await _tanks(call):
            await rt.async_light_preview(call.data.get("seconds"))

    hass.services.async_register(DOMAIN, "light_preview", _light_preview, schema=vol.Schema({
        vol.Optional("seconds"): vol.All(vol.Coerce(float), vol.Range(min=20, max=600)), vol.Optional("entry_id"): str}))
    websocket_api.async_register_command(hass, ws_tanks)
    websocket_api.async_register_command(hass, ws_overview)
    websocket_api.async_register_command(hass, ws_logbook)
    websocket_api.async_register_command(hass, ws_log_add)
    websocket_api.async_register_command(hass, ws_log_delete)
    websocket_api.async_register_command(hass, ws_log_update)
    websocket_api.async_register_command(hass, ws_water_history)
    version = await hass.async_add_executor_job(_version)
    add_extra_js_url(hass, f"{FRONTEND_URL}/{CARD_FILE}?v={version}")
    add_extra_js_url(hass, f"{FRONTEND_URL}/{DASHBOARD_FILE}?v={version}")
    await _register_page(hass, version)
    return True


async def _register_page(hass: HomeAssistant, version: str) -> None:
    """Own page in the sidebar: every tank with its card, warnings and latest logbook entries, editable like any dashboard.
    If Home Assistant does not allow that (its internals changed), the fixed page is shown instead.
    A failure here must never stop the tanks: they work without the page."""
    try:
        register_dashboard(hass)
        return
    except Exception:  # noqa: BLE001 - fall back to the fixed page
        _LOGGER.warning("Could not add the editable Aquaterra page, showing the fixed one", exc_info=True)
    try:
        from homeassistant.components import panel_custom

        await panel_custom.async_register_panel(
            hass,
            webcomponent_name="aquaterra-pilot-panel",
            frontend_url_path=URL_PATH,
            sidebar_title=TITLE,
            sidebar_icon=ICON,
            module_url=f"{FRONTEND_URL}/{PANEL_FILE}?v={version}",
            require_admin=False,
            embed_iframe=False,
        )
    except Exception:  # noqa: BLE001 - the page is extra
        _LOGGER.warning("Could not add the Aquaterra page to the sidebar", exc_info=True)


async def _reload_on_change(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The options dialog saved new settings: restart the tank with them.

    Light on / light off / day brightness changed on the tank's own entities are already applied: no restart.
    """
    rt = getattr(entry, "runtime_data", None)
    if rt is not None and rt.expected_data is not None and dict(entry.data) == rt.expected_data:
        rt.expected_data = None
        return
    await hass.config_entries.async_reload(entry.entry_id)


def _remove_test_switch(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Versions before 0.3.3 had a test mode switch. Remove it; True if it was on (or its state is unknown).

    While test mode was on, nothing was switched even with Control on. So after the update Control starts off
    in that case, and nothing starts switching real devices by itself.
    """
    registry = er.async_get(hass)
    eid = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_test")
    if not eid:
        return False
    was_on = True
    try:
        stored = restore_state.async_get(hass).last_states.get(eid)
        if stored is not None:
            was_on = stored.state.state != "off"
    except Exception:  # unknown: stay on the safe side
        was_on = True
    registry.async_remove(eid)
    return was_on


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one tank: entities first (the control switch restores its state), then the controller."""
    runtime = TankRuntime(hass, entry)
    entry.runtime_data = runtime
    runtime.force_control_off = _remove_test_switch(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_reload_on_change))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await runtime.async_start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a tank."""
    entry.runtime_data.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
