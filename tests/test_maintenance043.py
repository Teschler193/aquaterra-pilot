"""Maintenance: what is switched off stays off, and everything always comes back by itself."""
import asyncio
import importlib
import types
from datetime import datetime, timedelta, timezone

from tests import test_glue as glue
from tests._load import load
from tests.test_controller import FULL, D, FakeIo, make, run


def at(start, *minutes):
    return [start + timedelta(minutes=m) for m in minutes]


def on_calls(io):
    return [c[2]["entity_id"] for c in io.calls if c[1] == "turn_on"]


ALL = ("switch.pump", "switch.fan", "switch.heat", "switch.mist")


def test_every_device_stays_off_and_everything_comes_back():
    c, io = make()
    run(c, *at(D(12), 0, 1, 2))
    assert io.get("switch.pump").is_on and io.get("light.lamp").is_on
    c.start_maintenance(D(12, 3), 60)
    for eid in ALL:
        io.set(eid, "off")
    io.set("sensor.t1", 20.0); io.set("sensor.t2", 20.0)  # heater, mister and fan would all have a reason to run
    io.calls.clear()
    for hum in (50, 95):
        io.set("sensor.hum", hum)
        run(c, *at(D(12, 4 if hum == 50 else 35), *range(0, 28)))
    assert not set(on_calls(io)) & set(ALL)
    assert c.wake_at == D(13, 3)
    io.set("sensor.hum", 60)
    run(c, *at(D(13, 3), 0, 1, 2))
    assert not c.maintenance
    for eid in ("switch.pump", "switch.heat", "switch.mist"):
        assert io.get(eid).is_on, eid


def test_pump_comes_back_even_if_switched_off_in_the_last_minute():
    c, io = make()
    c.start_maintenance(D(12), 30)
    io.set("switch.pump", "off")
    c.note_external("switch.pump", D(12, 29))
    run(c, D(12, 29), D(12, 30))
    assert io.get("switch.pump").is_on


def test_safety_cut_offs_still_work():
    c, io = make()
    run(c, D(12))
    c.start_maintenance(D(12), 60)
    io.set("switch.heat", "on")
    c.note_external("switch.heat", D(12, 1))  # switched on by hand
    io.set("sensor.t1", 27.0); io.set("sensor.t2", 27.0)
    io.set("switch.mist", "on")
    run(c, *at(D(12, 1), *range(0, 12)))
    assert not io.get("switch.heat").is_on
    assert not io.get("switch.mist").is_on  # its maximum run time
    assert "heater_temp_high" in c.snapshot.alarms


def test_heater_that_is_on_stops_at_its_target():
    c, io = make()
    io.set("switch.heat", "on")
    c.start_maintenance(D(12), 60)
    io.set("sensor.t1", 23.5); io.set("sensor.t2", 23.5)
    run(c, D(12, 1))
    assert not io.get("switch.heat").is_on


def test_no_alarms_for_unplugged_devices_until_they_had_time_to_come_back():
    c, io = make()
    run(c, D(12))
    c.start_maintenance(D(12), 60)
    for eid in ("switch.pump", "switch.heat", "sensor.t1", "sensor.t2"):
        io.set(eid, "unavailable")
    run(c, *at(D(12), *range(1, 60)))
    assert c.snapshot.alarms == []
    run(c, *at(D(13), *range(0, 14)))
    assert c.snapshot.alarms == []
    run(c, D(13, 15), D(13, 16))  # still not back: now it is reported
    assert "pump_unavailable:switch.pump" in c.snapshot.alarms and "heater_sensor_lost" in c.snapshot.alarms


def test_messages_soon_and_end_but_not_when_ended_by_hand():
    c, io = make()
    c.start_maintenance(D(12), 30)
    run(c, *at(D(12), *range(0, 32)))
    texts = [m[2] for m in io.sent if m[1] == "Palu: Wartung"]
    assert len(texts) == 2 and "endet um 12:30" in texts[0] and "Beendet" in texts[1]
    assert [k for k, _ in c.log_notes] == ["maintenance"] * 2
    io.sent.clear()
    c.start_maintenance(D(14), 30)
    run(c, D(14))
    c.stop_maintenance()
    run(c, D(14, 5))
    assert io.sent == [] and not c.maintenance and len(c.log_notes) == 4


def test_extending_and_limits():
    c, io = make()
    c.start_maintenance(D(12), 30)
    c.start_maintenance(D(12, 20), 60)
    assert c.maint.until == D(13, 20)
    c.start_maintenance(D(12, 20), 9999)
    assert c.maint.until == D(16, 20)
    c.start_maintenance(D(12, 20))
    assert c.maint.until == D(13, 20)


def test_control_off_only_the_pumps_that_ran_come_back():
    c, io = make(enabled=False)
    io.set("switch.heat", "on")
    c.start_maintenance(D(12), 30)
    io.set("switch.pump", "off"); io.set("switch.heat", "off")
    run(c, *at(D(12), *range(0, 30)))
    assert io.calls == []
    run(c, D(12, 30))
    assert on_calls(io) == ["switch.pump"] and len(io.calls) == 1
    assert "Steuerung ist aus" in io.sent[-1][2]


def test_control_off_an_unplugged_pump_comes_back_when_it_answers():
    c, io = make(enabled=False)
    c.start_maintenance(D(12), 30)
    io.set("switch.pump", "unavailable")
    run(c, D(12, 1), D(12, 31), D(12, 50))
    assert io.calls == []
    c2 = load("controller").TankController(FULL, io, "Palu", "de")  # also over a restart
    c2.import_state(c.export_state())
    run(c2, D(12, 55))
    io.set("switch.pump", "off")
    run(c2, D(13), D(13, 1))
    assert on_calls(io) == ["switch.pump"]
    io.set("switch.pump", "off")  # switched off later by hand: Control is off, so it stays off
    run(c2, D(13, 2))
    assert len(io.calls) == 1


def test_control_off_a_pump_that_was_off_before_stays_off():
    c, io = make(enabled=False)
    io.set("switch.pump", "off")
    c.start_maintenance(D(12), 30)
    run(c, D(12), D(12, 31))
    assert io.calls == []


def test_switching_control_does_not_end_it():
    c, io = make()
    c.start_maintenance(D(12), 60)
    io.set("switch.pump", "off")
    c.set_enabled(False)
    c.set_enabled(True)
    run(c, D(12, 1), D(12, 2))
    assert not io.get("switch.pump").is_on and c.maintenance


def test_survives_a_restart_and_ends_on_time():
    c, io = make()
    c.start_maintenance(D(12), 60)
    io.set("switch.pump", "off")
    run(c, D(12, 1))
    saved = c.export_state()
    c2 = load("controller").TankController(FULL, io, "Palu", "de")
    c2.set_enabled(True)
    c2.import_state(saved)
    run(c2, D(12, 30))
    assert c2.maintenance and not io.get("switch.pump").is_on
    # Home Assistant was off when it ended: over at the first look
    c3 = load("controller").TankController(FULL, io, "Palu", "de")
    c3.set_enabled(True)
    c3.import_state(saved)
    run(c3, D(18))
    assert not c3.maintenance and io.get("switch.pump").is_on


def test_light_is_not_affected():
    """The whole light day gives exactly the same light commands with and without a maintenance."""
    data = {**FULL, "light": {**FULL["light"], "moon_entity": "switch.moon", "moon_on_time": "20:00:00", "moon_off_time": "22:00:00"}}
    light = {"light.lamp", "switch.sock", "switch.moon"}
    logs = []
    for maintenance in (False, True):
        c, io = make(data=data)
        io.set("switch.moon", "off")
        for m in range(0, 17 * 60, 2):
            now = D(7) + timedelta(minutes=m)
            if maintenance and m % 120 == 0:
                c.start_maintenance(now, 240)
            run(c, now)
        logs.append([x for x in io.calls if x[2]["entity_id"] in light])
    assert logs[0] == logs[1]
    assert {x[2]["entity_id"] for x in logs[1] if x[1] == "turn_on"} == light


def test_light_switched_by_hand_stays_so_when_maintenance_ends():
    c, io = make()
    run(c, D(12))
    c.toggle_light()
    c.start_maintenance(D(12), 30)
    run(c, D(12, 1), D(12, 30), D(12, 31))
    assert not c.maintenance and not io.get("light.lamp").is_on


def test_light_warnings_are_still_sent():
    c, io = make()
    run(c, D(12))
    c.start_maintenance(D(12), 60)
    io.set("light.lamp", "unavailable")
    io.set("switch.pump", "unavailable")
    run(c, *at(D(12), *range(1, 20)))
    assert c.snapshot.alarms == ["device_unavailable:light.lamp"]


def test_no_top_up_while_the_water_is_low():
    data = {"name": "T", "modules": ["topup"], "notifications": {"alarm_delay_min": 15},
            "topup": {"topup_level_sensor": "binary_sensor.low", "topup_pump": "switch.fill", "topup_max_run_s": 60,
                      "topup_leak_sensors": ["binary_sensor.leak"]}}
    io = FakeIo()
    io.set("binary_sensor.low", "on"); io.set("switch.fill", "off"); io.set("binary_sensor.leak", "off")
    c = load("controller").TankController(data, io, "T", "de")
    c.set_enabled(True)
    c.start_maintenance(D(12), 60)
    run(c, *at(D(12), *range(0, 50)))
    assert io.calls == [] and c.topup.lock is None and c.topup.day_s == 0
    io.set("binary_sensor.leak", "on")
    run(c, D(12, 51))
    assert "leak" in c.snapshot.alarms
    io.set("binary_sensor.leak", "off")
    c.reset_topup()
    run(c, *at(D(13), 0, 1, 2))
    assert on_calls(io) == ["switch.fill"]


def test_fixed_run_missed_during_maintenance_is_not_counted_as_done():
    data = {**FULL, "mister": {**FULL["mister"], "fixed_times": "12:00", "fixed_run_min": 15}}
    c, io = make(data=data)
    c.start_maintenance(D(11, 58), 10)
    run(c, *at(D(11, 58), *range(0, 10)))
    assert not io.get("switch.mist").is_on
    run(c, D(12, 8))
    assert io.get("switch.mist").is_on
    run(c, D(12, 15))
    assert not io.get("switch.mist").is_on


def test_card_lists_every_pump():
    devices = load("card_entities").card_devices({
        "pumps": [{"pump_entity": "switch.a", "pump_name": "Filter", "pump_type": "water"},
                  {"pump_entity": "switch.b", "pump_type": "air"}],
        "heater": {"entity": "switch.h"}, "light": {"entity": "light.l"}})
    assert [(d["key"], d["entity"], d["name"]) for d in devices] == [
        ("pump", "switch.a", "Filter"), ("air_pump", "switch.b", ""), ("heater", "switch.h", "")]


# ---------------------------------------------------------------- Home Assistant side
def _runtime():
    glue._setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = glue.Hass()
    hass._states["switch.pump"] = glue.State("on")
    hass.async_create_task = lambda coro: coro.close()
    entry = types.SimpleNamespace(entry_id="m1", title="Palu", data={
        "name": "Palu", "modules": ["pumps", "feeding"], "pumps": [{"pump_entity": "switch.pump", "pump_name": "Pumpe"}],
        "feeding": {"feed_time_1": "09:00:00", "feeder_entity": "switch.feeder"}, "notifications": {}})
    rt = rt_mod.TankRuntime(hass, entry)
    rt.controller.set_enabled(True)
    return rt, hass


def _event(new, **ctx):
    old = "off" if new == "on" else "on"
    return types.SimpleNamespace(
        data={"entity_id": "switch.pump", "old_state": glue.State(old), "new_state": glue.State(new)},
        context=types.SimpleNamespace(**{"id": "x", "user_id": None, "parent_id": None, **ctx}))


def test_person_switching_right_after_our_own_command_is_respected():
    rt, hass = _runtime()
    hass._states["switch.pump"] = glue.State("off")
    asyncio.run(rt.tick())
    assert ("homeassistant", "turn_on", {"entity_id": "switch.pump"}) in hass.calls
    own = rt.io.own_contexts[-1]
    # a late report of the device or a script that passed our command on is not a person
    rt._state_changed(_event("off"))
    rt._state_changed(_event("off", parent_id=own))
    assert not rt.controller._override_until
    rt._state_changed(_event("off", user_id="tesch"))
    hass.calls.clear()
    asyncio.run(rt.tick())
    assert hass.calls == []  # stays off


def test_runtime_maintenance_logbook_switch_and_feeder():
    rt, hass = _runtime()
    sw = importlib.import_module("aquaterra_pilot.switch").MaintenanceSwitch(rt, "maintenance")
    sw.async_write_ha_state = lambda: None
    hass._states["switch.feeder"] = glue.State("off")
    asyncio.run(sw.async_turn_on())
    assert sw.is_on and sw.extra_state_attributes["until"].startswith("2026-12-14T10:00")
    assert not [c for c in hass.calls if c[2].get("entity_id") == "switch.feeder"] and not rt.log["sent"]
    assert rt.log["entries"][-1]["kind"] == "maintenance" and "10:00" in rt.log["entries"][-1]["text"]
    assert rt.log["controller"]["maintenance"]["pumps_on"] == ["switch.pump"]
    asyncio.run(sw.async_turn_off())
    assert not sw.is_on and rt.log["controller"]["maintenance"] is None
    assert "Beendet" in rt.log["entries"][-1]["text"]
