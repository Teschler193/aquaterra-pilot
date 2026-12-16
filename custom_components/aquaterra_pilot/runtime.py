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
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN, FEEDING_MODE_MIN
from .controller import TankController
from .light_control import Obs
from . import selftest
from .simulator import Simulator
from .tracking import Tracker, add_entry

_LOGGER = logging.getLogger(__name__)

TICK = timedelta(seconds=30)
SIM_TICK = timedelta(seconds=5)  # the clock of the runtime; real mode acts only every 6th call (= 30 s)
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
        # Test mode: nothing is sent to devices or phones. Commands only change `virtual` states and are written to `sim_log`.
        # It starts on, so a fresh or failed start never switches real devices by accident.
        self.dry_run = True
        self.virtual: dict[str, Obs] = {}
        self.sim_log: deque[dict[str, Any]] = deque(maxlen=200)

    def _sim(self, text: str) -> None:
        self.sim_log.append({"ts": dt_util.now().isoformat(), "text": text})

    def get(self, entity_id: str) -> Obs | None:
        if self.dry_run and entity_id in self.virtual:
            return self.virtual[entity_id]
        st = self.hass.states.get(entity_id)
        if st is None:
            return None
        return Obs(st.state, dict(st.attributes), getattr(st, "last_reported", None) or getattr(st, "last_updated", None))

    def get_real(self, entity_id: str) -> Obs | None:
        st = self.hass.states.get(entity_id)
        return None if st is None else Obs(st.state, dict(st.attributes))

    def set_virtual(self, entity_id: str, state: str, attrs: dict[str, Any] | None = None) -> None:
        self.virtual[entity_id] = Obs(state, dict(attrs or {}))

    def _apply_virtual(self, service: str, data: dict[str, Any]) -> None:
        eid = data.get("entity_id")
        if not eid or service not in ("turn_on", "turn_off"):
            return
        old = self.get(eid)
        attrs = dict(old.attrs) if old else {}
        if service == "turn_on":
            if "brightness_pct" in data:
                attrs["brightness"] = round(float(data["brightness_pct"]) * 2.55)
            for k in ("rgb_color", "color_temp_kelvin"):
                if k in data:
                    attrs[k] = data[k]
        self.virtual[eid] = Obs("on" if service == "turn_on" else "off", attrs)

    def recently_commanded(self, entity_id: str, seconds: float) -> bool:
        t = self._last_cmd.get(entity_id)
        return t is not None and (dt_util.utcnow() - t).total_seconds() < seconds

    async def call(self, domain: str, service: str, data: dict[str, Any]) -> None:
        if self.dry_run:
            extra = {k: v for k, v in data.items() if k != "entity_id"}
            self._sim(f"{domain}.{service} {data.get('entity_id', '')}" + (f" {extra}" if extra else ""))
            self._apply_virtual(service, data)
            return
        ctx = Context()
        self.own_contexts.append(ctx.id)
        self._last_cmd[data.get("entity_id", "")] = dt_util.utcnow()
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True, context=ctx)
        except Exception:  # a device that does not answer must not stop the rest
            _LOGGER.warning("Service %s.%s for %s failed", domain, service, data.get("entity_id"), exc_info=True)

    async def notify(self, service: str, title: str, message: str) -> None:
        if self.dry_run:
            self._sim(f"{service}: {title} - {message}")
            return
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
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.log: dict[str, Any] = {"entries": [], "sent": {}, "started": None}
        self.tracker = Tracker(dict(entry.data), entry.title, hass.config.language)
        self.sim = Simulator(dict(entry.data))
        self.speed = 1.0  # test mode only: simulated seconds per real second
        self._seeded = False
        self._real0 = None
        self._virt0 = None
        self._last_sim_now = None
        self._calls = 0
        self._sim_sent: dict[str, str] = {}  # reminders "sent" in test mode: kept apart, never saved

    async def async_set_test_mode(self, on: bool) -> None:
        """Test mode on: nothing reaches real devices. Off: virtual values and the test log are dropped."""
        self.io.dry_run = on
        if not on:
            self.io.virtual.clear()
            self.io.sim_log.clear()
            self.speed = 1.0
            self._seeded = False
            self._last_sim_now = None
        self._sim_sent.clear()  # test mode reminders never count as sent for the real tank
        await self.tick()

    def sim_now(self):
        """The tank's clock: the real time, or the sped-up time in test mode."""
        real = dt_util.now()
        if not self.io.dry_run or self.speed == 1.0 or self._real0 is None:
            return real
        return self._virt0 + (real - self._real0) * self.speed

    async def async_set_speed(self, speed: float) -> None:
        """Test mode: run the simulated time faster (1 = real time)."""
        now = self.sim_now()
        self.speed = max(1.0, min(float(speed), 7200.0))
        self._virt0, self._real0 = now, dt_util.now()
        await self.tick()

    async def async_set_virtual(self, entity_id: str, state: str, attrs: dict[str, Any] | None = None) -> None:
        self.io.set_virtual(entity_id, state, attrs)
        self.io._sim(f"virtual {entity_id} = {state}")
        await self.tick()

    async def async_set_feeding(self, on: bool, minutes: float | None = None) -> None:
        """Feeding mode: pumps marked for it pause for `minutes` (default 10), then continue by themselves."""
        if on:
            self.controller.start_feeding(self.sim_now(), minutes or FEEDING_MODE_MIN)
            self.io._sim("feeding mode on")
        else:
            self.controller.stop_feeding()
        await self.tick()

    async def async_clear_virtual(self) -> None:
        self.io.virtual.clear()
        self._seeded = False  # the simulation starts again from the real values
        await self.tick()

    async def async_start(self) -> None:
        saved = await self.store.async_load()
        if isinstance(saved, dict):
            self.log.update(saved)
        if not self.log.get("started"):
            self.log["started"] = dt_util.now().isoformat()
            await self.store.async_save(self.log)
        watched = self.controller.watched_entities()
        if watched:
            self._unsubs.append(async_track_state_change_event(self.hass, watched, self._state_changed))
        self._unsubs.append(async_track_time_interval(self.hass, self._interval, SIM_TICK))
        # other integrations need a moment after a restart: look at the entities a little later
        self._unsubs.append(async_call_later(self.hass, 120, self._self_test_later))
        await self.tick()

    async def _self_test_later(self, _now) -> None:
        await self.async_self_test(auto=True)

    async def async_self_test(self, auto: bool = False) -> dict[str, Any]:
        """Check that every entity of the setup exists and answers.

        Asked for by the user: the result always goes to the logbook. The automatic check after a start or reload
        writes only when the result differs from the last automatic check, so a healthy tank does not fill the logbook.
        """
        ids = self.controller.watched_entities() + self.controller.controlled_entities()
        res = selftest.check(ids, self.hass.states.get)
        msg = selftest.text(res, self.hass.config.language)
        sig = selftest.signature(res)
        if not auto or self.log.get("selftest") != sig:
            self.log["selftest"] = sig
            await self.async_log("note", msg, None, {"selftest": res})
        notification_id = f"aquaterra_pilot_selftest_{self.entry.entry_id}"
        if not selftest.healthy(res):
            await self.hass.services.async_call(
                "persistent_notification", "create",
                {"title": f"Aquaterra Pilot: {self.entry.title}", "message": msg, "notification_id": notification_id},
            )
        else:  # a warning from an earlier check is no longer true
            await self.hass.services.async_call("persistent_notification", "dismiss", {"notification_id": notification_id})
        return {"ok": selftest.healthy(res), "message": msg, "found": res["ok"], "missing": res["missing"], "unavailable": res["unavailable"]}

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    async def _interval(self, _now) -> None:
        self._calls += 1
        if self.io.dry_run and self.speed > 1 or self._calls % 6 == 0:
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
            now = self.sim_now()
            try:
                if self.io.dry_run:
                    self._simulate(now)
                await self.controller.tick(now)
            except Exception:
                _LOGGER.exception("Aquaterra Pilot tick failed")
            try:
                await self._track(now)
            except Exception:
                _LOGGER.exception("Aquaterra Pilot tracking failed")
            async_dispatcher_send(self.hass, signal(self.entry.entry_id))

    def _simulate(self, now) -> None:
        """Test mode: keep the simulated tank (devices and sensors) running."""
        io = self.io
        if not self._seeded:
            self.sim.seed(io.get_real, io.set_virtual)
            self._seeded = True
            self._last_sim_now = now
            return
        dt = (now - self._last_sim_now).total_seconds() if self._last_sim_now else 0.0
        self._last_sim_now = now
        self.sim.step(io.get, io.set_virtual, dt)

    async def _track(self, now) -> None:
        """Send due feeding / water change / additive / water value reminders, each once per day.

        In test mode the reminders go to the test log only and are remembered apart from the real ones,
        so a reminder that came due during a test still reaches the phone once test mode is off.
        """
        started = dt_util.parse_datetime(self.log["started"]) or now
        test = self.io.dry_run
        sent: dict[str, str] = self._sim_sent if test else self.log["sent"]
        changed = False
        for r in self.tracker.due(now, self.log["entries"], started):
            if r.id in sent:
                continue
            sent[r.id] = now.isoformat()
            changed = True
            for svc in self.controller.notify_services:
                await self.io.notify(svc, self.tracker.title(r.kind), r.text)
        old = [k for k, v in sent.items() if (dt_util.parse_datetime(v) or now) < now - timedelta(days=3)]
        for k in old:
            del sent[k]
            changed = True
        if changed and not test:
            await self.store.async_save(self.log)

    async def async_log(self, kind: str, text: str = "", name: str | None = None, data: dict | None = None) -> dict:
        """Write one logbook entry (from the card)."""
        entry = add_entry(self.log["entries"], kind, dt_util.now(), text, name, data)
        await self.store.async_save(self.log)
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))
        return entry
