"""Home Assistant side of the tank controller: reads states, calls services, keeps the timers."""
from __future__ import annotations

import asyncio
import logging
from collections import deque
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .controller import TankController
from .light_control import Obs

_LOGGER = logging.getLogger(__name__)

TICK = timedelta(seconds=30)
ONOFF_GRACE_S = 20  # devices report back a moment after our own command
BRIGHTNESS_GRACE_S = 90


def signal(entry_id: str) -> str:
    return f"{DOMAIN}_update_{entry_id}"


class HaIo:
    """The three things the controller needs from Home Assistant."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.own_contexts: deque[str] = deque(maxlen=300)
        self._last_cmd: dict[str, Any] = {}

    def get(self, entity_id: str) -> Obs | None:
        st = self.hass.states.get(entity_id)
        return None if st is None else Obs(st.state, dict(st.attributes))

    def recently_commanded(self, entity_id: str, seconds: float) -> bool:
        t = self._last_cmd.get(entity_id)
        return t is not None and (dt_util.utcnow() - t).total_seconds() < seconds

    async def call(self, domain: str, service: str, data: dict[str, Any]) -> None:
        ctx = Context()
        self.own_contexts.append(ctx.id)
        self._last_cmd[data.get("entity_id", "")] = dt_util.utcnow()
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True, context=ctx)
        except Exception:  # a device that does not answer must not stop the rest
            _LOGGER.warning("Service %s.%s for %s failed", domain, service, data.get("entity_id"), exc_info=True)

    async def notify(self, service: str, title: str, message: str) -> None:
        domain, _, name = service.partition(".")
        try:
            await self.hass.services.async_call(domain, name, {"title": title, "message": message}, blocking=True)
        except Exception:
            _LOGGER.warning("Notification via %s failed", service, exc_info=True)


class TankRuntime:
    """One set-up tank: controller, state listeners and the 30 second tick."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.io = HaIo(hass)
        self.controller = TankController(dict(entry.data), self.io, entry.title, hass.config.language)
        self._lock = asyncio.Lock()
        self._unsubs: list = []
        self._controlled = set(self.controller.controlled_entities())

    async def async_start(self) -> None:
        watched = self.controller.watched_entities()
        if watched:
            self._unsubs.append(async_track_state_change_event(self.hass, watched, self._state_changed))
        self._unsubs.append(async_track_time_interval(self.hass, self._interval, TICK))
        await self.tick()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    async def _interval(self, _now) -> None:
        await self.tick()

    @callback
    def _state_changed(self, event: Event) -> None:
        eid = event.data["entity_id"]
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if eid in self._controlled and old is not None and new is not None:
            onoff = old.state != new.state and old.state in ("on", "off") and new.state in ("on", "off")
            dimmed = (
                old.state == "on" and new.state == "on"
                and old.attributes.get("brightness") != new.attributes.get("brightness")
            )
            foreign = event.context.id not in self.io.own_contexts
            if foreign and (
                (onoff and not self.io.recently_commanded(eid, ONOFF_GRACE_S))
                or (dimmed and not self.io.recently_commanded(eid, BRIGHTNESS_GRACE_S))
            ):
                self.controller.note_external(eid, dt_util.now())
        self.hass.async_create_task(self.tick())

    async def tick(self) -> None:
        if self._lock.locked():
            return
        async with self._lock:
            try:
                await self.controller.tick(dt_util.now())
            except Exception:
                _LOGGER.exception("Aquaterra Pilot tick failed")
            async_dispatcher_send(self.hass, signal(self.entry.entry_id))
