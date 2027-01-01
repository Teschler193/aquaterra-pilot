"""Who may do what. Home Assistant checks the rights of a user only for entities, so the integration's own actions and
websocket commands have to do it themselves. The measure is the tank's Control switch: whoever may not control it
(for example the group "read only") may not pause pumps, switch the light or change the logbook either."""
from __future__ import annotations

from typing import Any

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.exceptions import Unauthorized, UnknownUser
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN


def allowed(hass: Any, user: Any, entry_id: str, policy: str) -> bool:
    if user.is_admin:
        return True
    eid = er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{entry_id}_control")
    if not eid:
        return user.permissions.access_all_entities(policy)
    return user.permissions.check_entity(eid, policy)


def may_read(hass: Any, user: Any, entry_id: str) -> bool:
    return allowed(hass, user, entry_id, POLICY_READ)


def may_control(hass: Any, user: Any, entry_id: str) -> bool:
    return allowed(hass, user, entry_id, POLICY_CONTROL)


async def check_call(hass: Any, context: Any, entry_ids: list[str]) -> None:
    """Raise unless the person behind an action may control all these tanks. Automations have no person: allowed."""
    if context.user_id is None:
        return
    user = await hass.auth.async_get_user(context.user_id)
    if user is None:
        raise UnknownUser(context=context)
    for entry_id in entry_ids:
        if not may_control(hass, user, entry_id):
            raise Unauthorized(context=context, permission=POLICY_CONTROL)
