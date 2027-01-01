"""Home Assistant side of the tank controller: reads states, calls services, keeps the timers."""
from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .const import CONF_FEEDER, CONF_FEEDER_MODE, CONF_FEEDER_PULSE, DOMAIN, FEEDING_MODE_MIN
from . import feeder_logic
from .controller import TankController
from .light_control import Obs
from . import selftest
from .tracking import Tracker, add_entry, delete_entry, ensure_ids, update_values

_LOGGER = logging.getLogger(__name__)

TICK = timedelta(seconds=30)
ONOFF_GRACE_S = 20  # devices report back a moment after our own command
BRIGHTNESS_GRACE_S = 90
CALL_WAIT_S = 20  # a device that never answers must not hold up all the others
# After a start of Home Assistant other systems (such as Zigbee2MQTT) may need minutes until their devices answer.
STARTUP_SETTLE_S = 20  # the first look comes this long after our own setup
STARTUP_GRACE_S = 15 * 60  # counted from "Home Assistant started", ends earlier once every entity answers
STARTUP_LIMIT_S = 30 * 60  # should "started" never be reported: no longer than this after our own setup
RELOAD_GRACE_S = 120  # the tank was set up or reloaded while Home Assistant runs


def signal(entry_id: str) -> str:
    return f"{DOMAIN}_update_{entry_id}"


def _home(hass: HomeAssistant) -> tuple[float, float] | None:
    """Latitude/longitude of the home (for the real moon), None if not set."""
    lat, lon = getattr(hass.config, "latitude", None), getattr(hass.config, "longitude", None)
    return (float(lat), float(lon)) if lat is not None and lon is not None else None


class HaIo:
    """The three things the controller needs from Home Assistant."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.own_contexts: deque[str] = deque(maxlen=300)
        self._last_cmd: dict[str, Any] = {}
        self._pending: set[tuple] = set()  # calls that never came back, see _wait()

    def get(self, entity_id: str) -> Obs | None:
        st = self.hass.states.get(entity_id)
        if st is None:
            return None
        return Obs(st.state, dict(st.attributes), getattr(st, "last_reported", None) or getattr(st, "last_updated", None))

    def recently_commanded(self, entity_id: str, seconds: float) -> bool:
        t = self._last_cmd.get(entity_id)
        return t is not None and (dt_util.utcnow() - t).total_seconds() < seconds

    def note_command(self, entity_id: str) -> None:
        self._last_cmd[entity_id] = dt_util.utcnow()

    async def call(self, domain: str, service: str, data: dict[str, Any]) -> bool:
        """Call a service; False when it failed (the controller ignores the result, the feeder reports it)."""
        ctx = Context()
        self.own_contexts.append(ctx.id)
        self._last_cmd[data.get("entity_id", "")] = dt_util.utcnow()
        try:
            key = (domain, service, data.get("entity_id"))
            if key in self._pending:
                return False  # the same command is still waiting for an answer: do not pile up more
            if not await self._wait(self.hass.services.async_call(domain, service, data, blocking=True, context=ctx), key):
                _LOGGER.warning("Service %s.%s for %s does not answer", domain, service, data.get("entity_id"))
                return False
        except Exception:  # a device that does not answer must not stop the rest
            _LOGGER.warning("Service %s.%s for %s failed", domain, service, data.get("entity_id"), exc_info=True)
            return False
        return True

    async def _wait(self, call: Any, key: tuple | None = None) -> bool:
        """Wait for a service call, but not for ever. A slow device may still finish later."""
        task = asyncio.ensure_future(call)
        done, _ = await asyncio.wait({task}, timeout=CALL_WAIT_S)
        if not done:
            if key:
                self._pending.add(key)
            if not getattr(self.hass, "is_running", True):
                task.cancel()  # Home Assistant waits for every open call before it finishes its start; it is tried again

            def _late(t: asyncio.Future) -> None:
                self._pending.discard(key)
                if not t.cancelled():
                    t.exception()  # an error that comes later is not news
            task.add_done_callback(_late)
            return False
        task.result()
        return True

    async def notify(self, service: str, title: str, message: str) -> None:
        domain, _, name = service.partition(".")
        try:
            if not await self._wait(
                    self.hass.services.async_call(domain, name, {"title": title, "message": message}, blocking=True)):
                _LOGGER.warning("Notification via %s does not answer", service)
        except Exception:
            _LOGGER.warning("Notification via %s failed", service, exc_info=True)


class TankRuntime:
    """One set-up tank: controller, state listeners and the 30 second tick."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.io = HaIo(hass)
        self.controller = TankController(
            dict(entry.data), self.io, entry.title, hass.config.language,
            location=_home(hass))
        self._lock = asyncio.Lock()
        self._unsubs: list = []
        self._wake = None  # an extra tick at the end of a top-up run or during a light preview, see _schedule_wake()
        self._preview_scene: str | None = None
        self._startup_from = 0.0
        self._startup_until: float | None = None  # waiting for the devices after a start, see _check_startup()
        self._selftest_open = False  # the automatic self-test found a problem that is not solved yet
        self._again = False  # a lamp came back during a tick, see _state_changed()
        self._controlled = set(self.controller.controlled_entities())
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.log: dict[str, Any] = {"entries": [], "sent": {}, "started": None}
        self.tracker = Tracker(dict(entry.data), entry.title, hass.config.language)
        self.force_control_off = False  # set on the update from a version with test mode, see __init__.py
        self.expected_data: dict[str, Any] | None = None  # a change written by our own entities: no reload needed

    async def async_set_light_value(self, key: str, value: Any) -> None:
        """Light on / light off / day brightness changed on the integration's entities: apply now and save it
        in the setup, so the options dialog shows the same value. Saving does not restart the tank."""
        self.controller.set_light_value(key, value)
        new = dict(self.entry.data)
        new["light"] = dict(self.controller.light_cfg)
        self.expected_data = new
        self.hass.config_entries.async_update_entry(self.entry, data=new)
        await self.tick()

    async def async_toggle_light(self) -> str | None:
        """Light by hand: on if off, off if on. Lasts until the schedule moves on, or until async_resume_light."""
        result = self.controller.toggle_light()
        await self.tick()
        return result

    async def async_set_channels(self, white: float | None = None, plant: float | None = None, rgb=None) -> None:
        """White light or plant light changed on the integration's own light entities (by hand)."""
        self.controller.set_channels(white, plant, rgb)
        await self.tick()

    async def async_resume_light(self) -> None:
        """Light back to the schedule now (also ends a light preview)."""
        if self.controller._lp is not None:
            self.controller.stop_light_preview()
        else:
            self.controller.resume_light()
        await self.tick()

    async def async_light_preview(self, seconds: float | None = None) -> bool:
        """Play the light day on the real lamps in time-lapse. While Control is off, the lamps are saved first
        (a scene snapshot) and put back afterwards, so an existing automation finds them as it left them."""
        c = self.controller
        if not c.light_ctl or c._lp is not None:
            return False
        self._preview_scene = None
        if not c.enabled:
            lc = c.light_ctl
            ids = [i for i in dict.fromkeys([lc.light, *lc.wave, c.moon]) if i]
            scene_id = f"aquaterra_pilot_preview_{self.entry.entry_id}"
            if not await self.io.call("scene", "create", {"scene_id": scene_id, "snapshot_entities": ids}):
                _LOGGER.warning("Light preview not started: the lamps could not be saved first")
                return False
            self._preview_scene = f"scene.{scene_id}"
        if not c.start_light_preview(dt_util.now(), seconds or 60):
            self._preview_scene = None
            return False
        await self.tick()
        return True

    async def _after_preview(self) -> None:
        c = self.controller
        if not c.preview_ended:
            return
        c.preview_ended = False
        scene, self._preview_scene = getattr(self, "_preview_scene", None), None
        if scene and not c.enabled:  # Control off: back to how the lamps were before the preview
            await self.io.call("scene", "turn_on", {"entity_id": scene})

    async def async_set_feeding(self, on: bool, minutes: float | None = None) -> None:
        """Feeding mode: pumps marked for it pause for `minutes` (default 10), then continue by themselves."""
        if on:
            self.controller.start_feeding(dt_util.now(), minutes or FEEDING_MODE_MIN)
        else:
            self.controller.stop_feeding()
        await self.tick()

    async def async_set_maintenance(self, on: bool, minutes: float | None = None) -> None:
        """Maintenance: no device except the light is switched on until the time is over (default 60 minutes) or it is ended."""
        if on:
            self.controller.start_maintenance(dt_util.now(), minutes)
        else:
            self.controller.stop_maintenance()
        await self.tick()

    async def async_start(self) -> None:
        saved = await self.store.async_load()
        if isinstance(saved, dict):
            self.log.update(saved)
            self.controller.import_state(self.log.get("controller"))  # "would have switched" list, sensor rhythm
        changed = ensure_ids(self.log["entries"])  # entries from before 0.3.6 had no id
        if not self.log.get("started"):
            self.log["started"] = dt_util.now().isoformat()
            changed = True
        if changed:
            await self.store.async_save(self.log)
        watched = self.controller.watched_entities()
        if watched:
            self._unsubs.append(async_track_state_change_event(self.hass, watched, self._state_changed))
        self._unsubs.append(async_track_time_interval(self.hass, self._interval, TICK))
        self._begin_startup()
        await self.tick()

    def _begin_startup(self) -> None:
        """Wait for the devices: the automatic self-test and "does not answer" warnings come after that. Only messages
        wait, never the control. Measured with the monotonic clock: many small computers set theirs during the start."""
        self.controller.starting = True
        self._startup_from = time.monotonic() + STARTUP_SETTLE_S
        self._startup_until = time.monotonic() + STARTUP_LIMIT_S
        booting = False

        @callback
        def _started(_hass) -> None:
            if self._startup_until is not None:
                self._startup_until = time.monotonic() + (STARTUP_GRACE_S if booting else RELOAD_GRACE_S)

        unsub = async_at_started(self.hass, _started)  # calls back at once when Home Assistant already runs
        booting = True
        self._unsubs.append(unsub)

    async def _check_startup(self) -> None:
        """End the waiting as soon as every entity answers, or when the time is over, and run the self-test then.
        A problem it reported is looked at again until it is solved, so the message does not stay for nothing."""
        waiting = self._startup_until is not None
        if waiting and time.monotonic() < self._startup_from or not waiting and not self._selftest_open:
            return
        if not selftest.healthy(self._self_test_result()):
            if not waiting or time.monotonic() < self._startup_until:
                return
        self._startup_until = None
        self.controller.starting = False
        await self.async_self_test(auto=True)

    def _self_test_result(self) -> dict[str, list[str]]:
        ids = self.controller.watched_entities() + self.controller.controlled_entities()
        return selftest.check(ids, self.hass.states.get)

    async def async_self_test(self, auto: bool = False) -> dict[str, Any]:
        """Check that every entity of the setup exists and answers.

        Asked for by the user: the result always goes to the logbook. The automatic check after a start or reload
        writes only when the result differs from the last automatic check, so a healthy tank does not fill the logbook.
        """
        res = self._self_test_result()
        msg = selftest.text(res, self.hass.config.language, starting=self.controller.starting)
        self._selftest_open = not selftest.healthy(res)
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
        if self._wake is not None:
            self._wake()
            self._wake = None

    async def _interval(self, _now) -> None:
        await self.tick()

    @callback
    def _state_changed(self, event: Event) -> None:
        eid = event.data["entity_id"]
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if new is not None and new.state in ("on", "off") and (old is None or old.state in ("unavailable", "unknown")):
            self.controller.note_returned(eid)
            self.io.note_command(eid)  # what it reports while starting up is not somebody's hand
            self._again = self._lock.locked()  # a tick is running and may have missed it: look again right after it
        if new is not None and new.state == "on" and old is not None and old.state != "on":
            self.controller.note_socket_on(eid, dt_util.now(), cut=old.state == "off")
        if eid in self._controlled and old is not None and new is not None:
            onoff = old.state != new.state and old.state in ("on", "off") and new.state in ("on", "off")
            dimmed = (
                old.state == "on" and new.state == "on"
                and old.attributes.get("brightness") != new.attributes.get("brightness")
            )
            ctx = event.context
            foreign = ctx.id not in self.io.own_contexts
            # A device may report back late after our own command, so a change without a known origin is ignored for a
            # moment. One made by a person or an automation is never such an echo: it always counts, else somebody
            # who switches a device off right after we switched it on would be overruled at once, again and again.
            parent = getattr(ctx, "parent_id", None)  # an automation or script, unless it only passed our command on
            deliberate = bool(getattr(ctx, "user_id", None) or (parent and parent not in self.io.own_contexts))
            if foreign and not deliberate and (onoff or dimmed) and self.controller.note_lamp_start(eid, dt_util.now()):
                self._again = self._lock.locked()  # a lamp that has just got power, not somebody's hand
            elif foreign and (
                (onoff and (deliberate or not self.io.recently_commanded(eid, ONOFF_GRACE_S)))
                or (dimmed and not self.io.recently_commanded(eid, BRIGHTNESS_GRACE_S))
            ):
                self.controller.note_external(eid, dt_util.now())
        self.hass.async_create_task(self.tick())

    async def tick(self) -> None:
        if self._lock.locked():
            return
        await self._tick_once()
        while self._again:
            await self._tick_once()

    async def _tick_once(self) -> None:
        async with self._lock:
            self._again = False
            now = dt_util.now()
            try:
                await self._check_startup()
            except Exception:
                _LOGGER.exception("Aquaterra Pilot self-test failed")
            try:
                await self._feeder(now)  # before the controller: the feeding mode pauses the pumps in this tick
            except Exception:
                _LOGGER.exception("Aquaterra Pilot feeder failed")
            try:
                await self.controller.tick(now)
            except Exception:
                _LOGGER.exception("Aquaterra Pilot tick failed")
            try:
                await self._after_preview()
            except Exception:
                _LOGGER.exception("Aquaterra Pilot light preview restore failed")
            self._schedule_wake(now)
            notes, self.controller.log_notes = self.controller.log_notes, []
            for kind, text in notes:
                add_entry(self.log["entries"], kind, now, text)
            if self.controller.state_dirty:
                try:
                    self.log["controller"] = self.controller.export_state()
                    await self.store.async_save(self.log)
                except Exception:
                    _LOGGER.warning("Could not save the state of the tank", exc_info=True)
            try:
                await self._track(now)
            except Exception:
                _LOGGER.exception("Aquaterra Pilot tracking failed")
            async_dispatcher_send(self.hass, signal(self.entry.entry_id))

    def _schedule_wake(self, now) -> None:
        """The top-up pump has to stop exactly at its maximum run time, not up to 30 seconds later: tick then."""
        if self._wake is not None:
            self._wake()
            self._wake = None
        at = self.controller.wake_at
        if at is None:
            return
        delay = max(0.5, (at - now).total_seconds() + 0.5)

        async def _wake(_now) -> None:
            self._wake = None
            await self.tick()

        self._wake = async_call_later(self.hass, delay, _wake)

    async def async_reset_uvb(self) -> None:
        """A new UVB lamp (button): hours back to 0 and a logbook entry."""
        self.controller.reset_uvb()
        add_entry(self.log["entries"], "uvb", dt_util.now())
        await self.store.async_save(self.log)
        await self.tick()

    async def async_reset_topup(self) -> None:
        """Release the top-up after a lock (button)."""
        self.controller.reset_topup()
        await self.tick()

    async def _feeder(self, now) -> None:
        """Automatic feeder: trigger it at the feeding times of the plan, at most once per time (see feeder_logic)."""
        data = self.entry.data
        feeding = data.get("feeding") or {}
        due = feeder_logic.due_slot(feeding, data.get("modules") or [], now, self.log["entries"])
        if due is None:
            return
        if self.controller.maintenance:
            return  # hands in the tank: a feeding that is still due is made up for afterwards, else the reminder comes
        slot_id, foods = due
        sent: dict[str, str] = self.log["sent"]
        if slot_id in sent:
            return
        eid = str(feeding[CONF_FEEDER])
        st = self.hass.states.get(eid)
        pressed = eid.split(".", 1)[0] in ("button", "input_button", "script")  # their state "unknown" is normal
        gone = st is None or st.state == "unavailable" or (st.state == "unknown" and not pressed)
        if gone and self.controller.starting and self.controller.enabled:
            later = feeder_logic.due_slot(feeding, data.get("modules") or [], now + timedelta(minutes=1), self.log["entries"])
            if later is not None and later[0] == slot_id:
                return  # Home Assistant just started: give the feeder until the end of this feeding time to answer
        sent[slot_id] = now.isoformat()
        await self.store.async_save(self.log)  # remembered before triggering: never twice, also after a crash
        lang = self.hass.config.language
        ctl = self.controller
        if not ctl.enabled:
            ctl.preview_note(feeder_logic.text("preview", lang, entity=eid), now)
            return
        if gone:
            await self._feeder_failed(eid, feeder_logic.text("unavailable", lang))
            return
        if feeding.get(CONF_FEEDER_MODE, True) and "pumps" in (data.get("modules") or []):
            ctl.start_feeding(now, FEEDING_MODE_MIN)
        (domain, service), end = feeder_logic.trigger_calls(eid)
        if not await self.io.call(domain, service, {"entity_id": eid}):
            await self._feeder_failed(eid, feeder_logic.text("error", lang))
            return
        pulse = float(feeding.get(CONF_FEEDER_PULSE, 3) or 0)
        if end and pulse > 0:
            async def _end(_now) -> None:
                await self.io.call(end[0], end[1], {"entity_id": eid})
            async_call_later(self.hass, pulse, _end)  # not cancelled on a reload: the switch must go off again
        msg = (feeder_logic.text("log", lang, foods=", ".join(foods)) if foods
               else feeder_logic.text("log_plain", lang))
        add_entry(self.log["entries"], "feeding", now, msg, None, {"auto": True})
        await self.store.async_save(self.log)

    async def _feeder_failed(self, eid: str, why: str) -> None:
        """The feeder could not be triggered: tell the phones. The feeding reminder follows by itself."""
        msg = feeder_logic.text("failed", self.hass.config.language, entity=eid, why=why)
        _LOGGER.warning("%s", msg)
        for svc in self.controller.notify_services:
            await self.io.notify(svc, self.tracker.title("feeding"), msg)

    async def _track(self, now) -> None:
        """Send due feeding / water change / additive / water value reminders, each once per day."""
        started = dt_util.parse_datetime(self.log["started"]) or now
        sent: dict[str, str] = self.log["sent"]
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
        if changed:
            await self.store.async_save(self.log)

    async def async_log(self, kind: str, text: str = "", name: str | None = None, data: dict | None = None) -> dict:
        """Write one logbook entry (from the card)."""
        entry = add_entry(self.log["entries"], kind, dt_util.now(), text, name, data)
        await self.store.async_save(self.log)
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))
        return entry

    async def async_log_delete(self, entry_id: str) -> dict | None:
        """Remove a logbook entry that was entered by mistake."""
        removed = delete_entry(self.log["entries"], entry_id)
        if removed is None:
            return None
        await self._log_changed(removed)
        return removed

    async def async_log_update(self, entry_id: str, data: dict) -> dict | None:
        """Correct the values of a water value test (empty values are removed; nothing left = entry removed)."""
        entry = update_values(self.log["entries"], entry_id, data)
        if entry is None:
            return None
        await self._log_changed(entry)
        return entry

    async def _log_changed(self, entry: dict) -> None:
        await self.store.async_save(self.log)
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))
        if entry.get("kind") == "water_values":
            await self._purge_value_history()

    def water_value_entities(self) -> dict[str, str]:
        """Entity ids of the water value sensors of this tank: {"gh": "sensor.my_tank_gh", ...}."""
        from homeassistant.helpers import entity_registry as er

        reg = er.async_get(self.hass)
        out = {}
        for key in (self.entry.data.get("water_values") or {}).get("values", []):
            eid = reg.async_get_entity_id("sensor", DOMAIN, f"{self.entry.entry_id}_wv_{key}")
            if eid:
                out[key] = eid
        return out

    async def _purge_value_history(self) -> None:
        """A water value was corrected or deleted: drop the recorded state history of the water value sensors,
        so the wrong value no longer shows in Home Assistant's history. The sensors have no long-term statistics
        (no state class) on purpose; the logbook is the history, and the card draws it."""
        ids = list(self.water_value_entities().values())
        if not ids or not self.hass.services.has_service("recorder", "purge_entities"):
            return
        try:
            await self.hass.services.async_call(
                "recorder", "purge_entities", {"entity_id": ids, "keep_days": 0}, blocking=False)
        except Exception:
            _LOGGER.warning("Could not clear the history of the water value sensors", exc_info=True)
