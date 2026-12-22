"""The Aquaterra page in the sidebar: a normal Home Assistant dashboard that everybody can edit.

As long as nobody has changed it, the page builds itself from the tanks (dashboard strategy in
frontend/aquaterra-pilot-dashboard.js). After "Take control" Home Assistant stores the edited version in its own
storage, exactly like any dashboard made under Settings -> Dashboards. Updates never touch that version.
"""
from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

URL_PATH = "aquaterra-pilot"
STORAGE_ID = "aquaterra_pilot"
TITLE = "Aquaterra"
ICON = "mdi:fishbowl-outline"
DEFAULT_CONFIG: dict[str, Any] = {"strategy": {"type": "custom:aquaterra-pilot"}}


def register_dashboard(hass: HomeAssistant) -> None:
    """Add the page. Raises when this Home Assistant version does not offer what it needs; the caller falls back."""
    from homeassistant.components import frontend
    from homeassistant.components.lovelace.const import ConfigNotFound
    from homeassistant.components.lovelace.dashboard import LovelaceStorage
    from homeassistant.helpers.json import json_bytes, json_fragment

    class AquaterraDashboard(LovelaceStorage):
        """Stored dashboard that shows the automatic page until it is edited (and again after a reset)."""

        async def async_load(self, force: bool) -> dict[str, Any]:
            try:
                return await super().async_load(force)
            except ConfigNotFound:
                return DEFAULT_CONFIG

        async def async_json(self, force: bool) -> json_fragment:
            try:
                return await super().async_json(force)
            except ConfigNotFound:
                return json_fragment(json_bytes(DEFAULT_CONFIG))

    data = hass.data["lovelace"]
    # a plain dict before Home Assistant 2025.2
    dashboards = data["dashboards"] if isinstance(data, dict) else data.dashboards
    if URL_PATH in dashboards:
        raise ValueError(f"There already is a dashboard at /{URL_PATH}")
    page = AquaterraDashboard(hass, {
        "id": STORAGE_ID, "url_path": URL_PATH, "title": TITLE, "icon": ICON,
        "require_admin": False, "show_in_sidebar": True, "mode": "storage",
    })
    frontend.async_register_built_in_panel(
        hass, "lovelace", sidebar_title=TITLE, sidebar_icon=ICON, frontend_url_path=URL_PATH,
        config={"mode": "storage"}, require_admin=False,
    )
    dashboards[URL_PATH] = page
