"""Automatic feeder: feeds at the feeding times, at most once, never late, never twice, and reports failures."""
import asyncio
import importlib
import types
from datetime import datetime, timedelta, timezone

from tests._load import load
from tests.test_glue import Hass, State, _setup

fl = load("feeder_logic")
MON_0905 = datetime(2026, 12, 14, 9, 5, tzinfo=timezone.utc)  # a Monday


def _feeding(**kw):
    return {"feed_time_1": "09:00:00", "feed_time_2": "18:00:00", "feeder_entity": "button.feeder", **kw}


def test_due_only_inside_window_and_with_feeder():
    f = _feeding()
    assert fl.due_slot(f, ["feeding"], MON_0905, []) == ("feeder:2026-12-14:1", [])
    assert fl.due_slot(f, ["feeding"], MON_0905.replace(hour=8, minute=59), []) is None  # too early
    assert fl.due_slot(f, ["feeding"], MON_0905 + timedelta(minutes=11), []) is None  # 16 min late: never fed late
    assert fl.due_slot({**f, "feeder_entity": None}, ["feeding"], MON_0905, []) is None  # no feeder: nothing
    assert fl.due_slot(f, ["light"], MON_0905, []) is None  # feeding module off
    assert fl.due_slot(f, ["feeding"], MON_0905.replace(hour=18, minute=1), [])[0] == "feeder:2026-12-14:2"


def test_plan_and_hand_feeding():
    plan = {"mon": ["Flocken"], "tue": []}
    assert fl.due_slot(_feeding(plan=plan), ["feeding"], MON_0905, []) == ("feeder:2026-12-14:1", ["Flocken"])
    tue = MON_0905 + timedelta(days=1)
    assert fl.due_slot(_feeding(plan=plan), ["feeding"], tue, []) is None  # fasting day
    fed = [{"kind": "feeding", "ts": (MON_0905 - timedelta(minutes=40)).isoformat()}]
    assert fl.due_slot(_feeding(), ["feeding"], MON_0905, fed) is None  # already fed by hand
    old = [{"kind": "feeding", "ts": (MON_0905 - timedelta(hours=3)).isoformat()}]
    assert fl.due_slot(_feeding(), ["feeding"], MON_0905, old) is not None


def test_trigger_calls():
    assert fl.trigger_calls("button.x") == (("button", "press"), None)
    assert fl.trigger_calls("input_button.x") == (("input_button", "press"), None)
    assert fl.trigger_calls("script.x") == (("script", "turn_on"), None)
    assert fl.trigger_calls("switch.x") == (("switch", "turn_on"), ("switch", "turn_off"))


def _entry(feeder="switch.feeder", mods=("feeding", "pumps"), **extra):
    return types.SimpleNamespace(
        entry_id="ef", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": list(mods),
              "feeding": {"feed_time_1": "08:55:00", "feed_reminder": True, "feeder_entity": feeder, **extra},
              "pumps": [{"pump_name": "P", "pump_entity": "switch.p", "pump_mode": "always", "pause_when_feeding": True}],
              "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}},
    )


def _runtime(entry, states):
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    hass._states.update(states)
    later = []
    rt_mod.async_call_later = lambda h, d, cb: later.append((d, cb)) or (lambda: None)
    return rt_mod.TankRuntime(hass, entry), hass, later


def test_control_off_only_notes_it():
    rt, hass, _ = _runtime(_entry(), {"switch.feeder": State("off"), "switch.p": State("on")})
    asyncio.run(rt.async_start())  # now 09:00, feeding at 08:55
    assert not [c for c in hass.calls if c[2].get("entity_id") == "switch.feeder"]
    assert any("Futterautomat" in e["text"] for e in rt.controller.preview)
    assert not [e for e in rt.log["entries"] if e["kind"] == "feeding"]


def test_feeds_once_pauses_pumps_and_logs():
    rt, hass, later = _runtime(_entry(), {"switch.feeder": State("off"), "switch.p": State("on")})
    rt.controller.set_enabled(True)
    asyncio.run(rt.async_start())
    asyncio.run(rt.tick())
    presses = [c for c in hass.calls if c[2].get("entity_id") == "switch.feeder"]
    assert presses == [("switch", "turn_on", {"entity_id": "switch.feeder"})]  # once, also after a second tick
    assert rt.controller.feeding_until is not None  # feeding mode for the pumps
    assert ("homeassistant", "turn_off", {"entity_id": "switch.p"}) in hass.calls
    fed = [e for e in rt.log["entries"] if e["kind"] == "feeding"]
    assert len(fed) == 1 and fed[0]["data"] == {"auto": True}
    # the pulse ends: switch off again after 3 s
    assert later and later[-1][0] == 3
    asyncio.run(later[-1][1](None))
    assert ("switch", "turn_off", {"entity_id": "switch.feeder"}) in hass.calls
    # no reminder: the feeder fed
    assert not [c for c in hass.calls if c[0] == "notify"]


def test_unreachable_feeder_warns_and_reminder_follows():
    rt, hass, _ = _runtime(_entry(), {"switch.feeder": State("unavailable"), "switch.p": State("on")})
    rt.controller.set_enabled(True)
    asyncio.run(rt.async_start())
    assert not [c for c in hass.calls if c[0] == "notify" and "nicht ausgelöst" in c[2]["message"]]  # just started: it may still come
    rt.controller.starting = False
    asyncio.run(rt.tick())
    assert not [c for c in hass.calls if c[0] == "switch"]
    texts = [c[2]["message"] for c in hass.calls if c[0] == "notify"]
    assert any("nicht ausgelöst" in t for t in texts)  # the warning
    assert any("Fütterungszeit" in t for t in texts)  # and the normal reminder
    assert rt.controller.feeding_until is None  # pumps not paused for nothing


def test_failed_call_warns():
    rt, hass, _ = _runtime(_entry(feeder="button.feeder"), {"button.feeder": State("unknown"), "switch.p": State("on")})
    rt.controller.set_enabled(True)

    async def broken(domain, service, data, blocking=False, context=None):
        hass.calls.append((domain, service, dict(data)))
        if domain == "button":
            raise RuntimeError("boom")

    hass.services.async_call = broken
    asyncio.run(rt.async_start())
    assert ("button", "press", {"entity_id": "button.feeder"}) in hass.calls
    assert any("nicht ausgelöst" in c[2]["message"] for c in hass.calls if c[0] == "notify")
    assert not [e for e in rt.log["entries"] if e["kind"] == "feeding"]


def test_without_pumps_module_no_feeding_mode():
    rt, hass, _ = _runtime(_entry(feeder="button.feeder", mods=("feeding",)), {"button.feeder": State("2026-12-13T09:00:00")})
    rt.controller.set_enabled(True)
    asyncio.run(rt.async_start())
    assert ("button", "press", {"entity_id": "button.feeder"}) in hass.calls
    assert rt.controller.feeding_until is None
