"""0.4.11: what happens when something fails: contradicting water sensors, an error in one part, a pump that stays off,
a lost fan sensor, a mister without effect, a device that never answers."""
import asyncio
import copy
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from tests._load import load
from tests.test_controller import FULL, FakeIo, make, run

ctl = load("controller"); msg = load("messages"); ws = load("water_sensors")
T = datetime(2026, 12, 14, 10, 0)
HUM = {"device_class": "humidity", "unit_of_measurement": "%"}


def _heater_tank(sensors=("sensor.a", "sensor.b"), **extra):
    data = {"modules": ["heater"], "heater": {"entity": "switch.h", "stage": 3, "temp_sensors": list(sensors), "on_below": 23.5,
            "off_above": 24, "hard_off_above": 26, "alarm_below": 19},
            "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}, **extra}
    io = FakeIo()
    io.set("switch.h", "off")
    c = ctl.TankController(data, io, "Tank", "en")
    c.set_enabled(True)
    return c, io


def _simulate(c, io, hours, readings, water=23.8, heat=1.5, restart_at=None):
    """A tank in a 20 °C room, one step a minute. `readings(water, hour)` = what each sensor says. Returns (min, max)."""
    seen = []
    for i in range(hours * 60):
        on = io.get("switch.h").is_on
        water += (heat if on else 0) / 60 - (water - 20) * 0.06 / 60
        for eid, v in readings(water, i / 60).items():
            io.set(eid, v if isinstance(v, str) else round(v, 2))
        if restart_at == i / 60:
            saved = c.export_state()
            c = ctl.TankController(c.data, io, "Tank", "en")
            c.import_state(saved)
            c.set_enabled(True)
        run(c, T + timedelta(minutes=i))
        seen.append(water)
    return min(seen), max(seen), c


@pytest.mark.parametrize("fault", [
    lambda w, h: 20.0,                                   # fell out of the water, room temperature
    lambda w, h: 20.0 - h * 0.05,                        # ... and the room cools down at night
    lambda w, h: 5.0,                                    # broken: far too low
    lambda w, h: 23.4,                                   # frozen just below "on below"
    lambda w, h: 30.0,                                   # broken: far too high
    lambda w, h: 26.1 if h < 2 else 25.7,                # too high, then it hangs just below the cut-off
    lambda w, h: 25.8,                                   # too high, but below the cut-off
    lambda w, h: 23.8 + h * 0.3,                         # drifts up slowly
    lambda w, h: max(1.0, 23.8 - h * 0.3),               # drifts down slowly
])
@pytest.mark.parametrize("restart_at", [None, 20.5])
def test_one_wrong_sensor_never_cooks_or_chills_the_tank(fault, restart_at):
    c, io = _heater_tank()
    lo, hi, c = _simulate(c, io, 48, lambda w, h: {"sensor.a": w, "sensor.b": fault(w, h)}, restart_at=restart_at)
    assert lo > 21.9, lo
    assert hi < 27.3, hi


def test_dry_sensor_warns_and_stops_at_the_cut_off():
    c, io = _heater_tank()
    _, hi, _ = _simulate(c, io, 24, lambda w, h: {"sensor.a": w, "sensor.b": 20.0})
    assert hi < 26.1
    assert any("thermometer" in m for _, _, m in io.sent)
    assert any("cut off" in m for _, _, m in io.sent)


def test_short_gap_of_one_sensor_forgets_nothing():
    c = ws.SensorConflict()
    c.resolve([20.0, 27.0], 26); c.resolve([18.9, 27.0], 26)
    assert c.ignored_at == 27.0
    assert c.resolve([18.9], 26).temp == 18.9 and c.ignored_at == 27.0
    c.resolve([24.0, 24.4], 26)
    assert c.ignored_at is None and not c.active


def test_three_sensors_the_majority_counts():
    for bad in (20.0, 30.0):
        c, io = _heater_tank(("sensor.a", "sensor.b", "sensor.c"))
        lo, hi, _ = _simulate(c, io, 24, lambda w, h: {"sensor.a": w, "sensor.b": w + 0.2, "sensor.c": bad})
        assert lo > 23 and hi < 24.3


def test_agreeing_sensors_work_as_before():
    c, io = _heater_tank()
    lo, hi, _ = _simulate(c, io, 24, lambda w, h: {"sensor.a": w, "sensor.b": w + 0.6})
    assert lo > 23 and hi < 24.3 and not io.sent


def test_terrarium_keeps_the_average():
    c, io = _heater_tank(tank_type="terrarium")
    io.set("sensor.a", 20); io.set("sensor.b", 30)
    run(c, T)
    assert not io.get("switch.h").is_on and "heater_temp_high" not in c.snapshot.alarms


# ---------------------------------------------------------------- one part fails

def test_error_in_the_light_does_not_stop_the_heater():
    c, io = make()
    c._tick_light = _async_boom
    io.set("sensor.t1", 21); io.set("sensor.t2", 21); io.set("switch.pump", "off")
    run(c, T)
    assert io.get("switch.heat").is_on and io.get("switch.pump").is_on
    assert not any("Interner Fehler" in m for _, _, m in io.sent)  # not for a single hiccup
    run(c, T + timedelta(minutes=1), T + timedelta(minutes=3))
    assert sum("Interner Fehler im Bereich Licht" in m for _, _, m in io.sent) == 1
    del c._tick_light
    run(c, T + timedelta(minutes=4))
    assert not any(a.startswith("part_error") for a in c.snapshot.alarms)


async def _async_boom(*a, **k):
    raise TypeError("bug")


def test_failed_part_does_not_resolve_warnings():
    c, io = make()
    io.set("sensor.t1", 18); io.set("sensor.t2", 18)
    run(c, T)
    assert "heater_temp_low" in c.snapshot.alarms
    n = len(io.sent)
    c._tick_heater = _async_boom
    run(c, T + timedelta(minutes=1))
    assert "heater_temp_low" in c.snapshot.alarms and len(io.sent) == n


def test_lasting_error_does_not_hold_the_warnings_of_other_parts():
    c, io = make()
    c._tick_light = _async_boom
    io.set("sensor.t1", 18); io.set("sensor.t2", 18)
    run(c, T, T + timedelta(minutes=3))
    assert {"heater_temp_low", "part_error:light"} <= set(c.snapshot.alarms)
    io.set("sensor.t1", 24); io.set("sensor.t2", 24)
    run(c, T + timedelta(minutes=4))
    assert "heater_temp_low" not in c.snapshot.alarms and "part_error:light" in c.snapshot.alarms


def test_start_of_home_assistant_holds_back_only_missing_answers():
    """Together with 0.4.10: devices that are still starting are no news, a pump that stays off and an error are."""
    c, io = make()
    c.starting = True
    c._tick_light = _async_boom
    io.set("switch.pump", "off")
    io.set("switch.heat", "unavailable")
    switch = io.call

    async def dead_pump(domain, service, data):
        if data["entity_id"] != "switch.pump":
            await switch(domain, service, data)
    io.call = dead_pump
    run(c, *(T + timedelta(minutes=i) for i in range(17)))
    assert "part_error:light" in c.snapshot.alarms and "pump_stays_off:switch.pump" in c.snapshot.alarms
    assert not any("unavailable" in a for a in c.snapshot.alarms)
    c.starting = False
    run(c, T + timedelta(minutes=17))
    assert any("unavailable" in a for a in c.snapshot.alarms)


def test_unwatched_devices_go_off():
    c, io = make()
    io.set("switch.heat", "on"); io.set("switch.mist", "on"); io.set("switch.fan", "on")
    c._tick_heater = c._tick_mister = c._tick_fan = _async_boom
    run(c, *[T + timedelta(minutes=i) for i in range(5)])
    assert not io.get("switch.mist").is_on and not io.get("switch.fan").is_on
    assert io.get("switch.heat").is_on  # like lost sensors: after the alarm delay
    run(c, *[T + timedelta(minutes=i) for i in range(5, 17)])
    assert not io.get("switch.heat").is_on


def test_one_broken_pump_does_not_stop_the_other():
    data = copy.deepcopy(FULL)
    data["pumps"] = [{"pump_name": "A", "pump_entity": "switch.pump", "pump_mode": "interval", "on_min": "x"},
                     {"pump_name": "B", "pump_entity": "switch.pump2"}]
    c, io = make(data=data)
    io.set("switch.pump2", "off")
    run(c, T)
    assert io.get("switch.pump2").is_on


# ---------------------------------------------------------------- pump stays off
def test_pump_that_stays_off_is_reported():
    data = {"modules": ["pumps"], "pumps": [{"pump_name": "Filter", "pump_entity": "switch.p"}],
            "notifications": {"notify_services": ["notify.phone"]}}
    io = FakeIo(); io.set("switch.p", "off")
    real = io.call

    async def dead(*a):
        io.calls.append(a)
    io.call = dead
    c = ctl.TankController(data, io, "Tank", "en")
    run(c, *[T + timedelta(minutes=i) for i in range(20)])
    assert not io.sent  # Control off: nobody expects it to run
    c.set_enabled(True)
    t = T + timedelta(minutes=30)
    run(c, *[t + timedelta(minutes=i) for i in range(15)])
    assert not io.sent
    run(c, t + timedelta(minutes=15))
    assert ["Filter" in m and "15 minutes" in m for _, _, m in io.sent] == [True]
    io.call = real
    run(c, t + timedelta(minutes=16), t + timedelta(minutes=17))
    assert not c.snapshot.alarms


def test_pump_off_by_hand_or_by_plan_is_no_alarm():
    c, io = make()
    run(c, T)
    io.set("switch.pump", "off"); c.note_external("switch.pump", T)
    run(c, *[T + timedelta(minutes=i) for i in range(29)])
    assert not [a for a in c.snapshot.alarms if a.startswith("pump_stays_off")]


# ---------------------------------------------------------------- fan sensor lost
@pytest.mark.parametrize("attrs,lost_attrs,stays_on", [
    (HUM, HUM, False), (HUM, {}, False), ({"device_class": "temperature", "unit_of_measurement": "°C"}, {}, True)])
def test_fan_without_reading(attrs, lost_attrs, stays_on):
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 30, "off_below": 20},
            "notifications": {"notify_services": ["notify.phone"]}}
    io = FakeIo(); io.set("switch.f", "off"); io.set("sensor.h", 35, **attrs)
    c = ctl.TankController(data, io, "Tank", "en"); c.set_enabled(True)
    run(c, T)
    assert io.get("switch.f").is_on
    io.set("sensor.h", "unavailable", **lost_attrs)
    run(c, *[T + timedelta(minutes=i) for i in range(1, 15)])
    assert io.get("switch.f").is_on and not io.sent  # a short gap changes nothing
    run(c, *[T + timedelta(minutes=i) for i in range(15, 20)])
    assert io.get("switch.f").is_on is stays_on
    assert len(io.sent) == 1 and "sensor.h" in io.sent[0][2]


# ---------------------------------------------------------------- mister without effect
def _mist(hum, hours=24, max_run=10, fixed=None, restart_at=None):
    data = {"modules": ["mister"], "mister": {"entity": "switch.m", "humidity_sensor": "sensor.h", "day_start": "00:00:00",
            "night_start": "23:59:00", "day_on_below": 60, "day_off_above": 75, "max_runtime_min": max_run, "min_pause_min": 10,
            "fixed_times": fixed, "fixed_run_min": 5}, "notifications": {"notify_services": ["notify.phone"]}}
    io = FakeIo(); io.set("switch.m", "off")
    c = ctl.TankController(data, io, "Tank", "en"); c.set_enabled(True)
    on = []
    for i in range(hours * 60):
        io.set("sensor.h", hum(i, io.get("switch.m").is_on))
        if i == restart_at:
            saved = c.export_state()
            c = ctl.TankController(data, io, "Tank", "en"); c.import_state(saved); c.set_enabled(True)
        run(c, T + timedelta(minutes=i))
        if io.get("switch.m").is_on:
            on.append(i)
    return on, c, io


def test_mister_without_effect_pauses():
    on, c, io = _mist(lambda i, m: 40)
    assert len(on) < 115  # before: 12 hours a day
    assert "mister_no_effect" in c.snapshot.alarms
    assert any("every 3 hours" in m for _, _, m in io.sent)


def test_pause_survives_a_restart():
    on, c, _ = _mist(lambda i, m: 40, hours=3, restart_at=100)
    assert not [i for i in on if i > 60]


def test_fixed_times_go_on_during_the_pause():
    on, _, _ = _mist(lambda i, m: 40, hours=3, fixed="12:00")
    assert [i for i in on if i > 60] == list(range(120, 125))


def test_slow_but_working_mister_is_left_alone():
    state = {"h": 40.0}

    def hum(i, m):
        state["h"] = min(99, state["h"] + (0.35 if m else -0.1))
        return round(state["h"], 1)
    _, c, io = _mist(hum, hours=12)
    assert not any("every 3 hours" in m for _, _, m in io.sent)
    assert state["h"] > 50


def test_humid_again_ends_the_pause():
    on, c, _ = _mist(lambda i, m: 40 if i < 100 else 70 if i < 110 else 50, hours=2)
    assert 110 in on and "mister_no_effect" not in c.snapshot.alarms


# ---------------------------------------------------------------- texts, hanging device
def test_texts_in_all_languages():
    for lang in ("de", "en", "fr", "nl"):
        for key, p in {"part_error:pump:switch.p": {"part": "pump:switch.p"}, "pump_stays_off:x": {"name": "F", "minutes": 15},
                       "mister_no_effect": {"entity": "sensor.h", "value": 40.0}, "sensor_diff": {"diff": 3.0, "heater": True}}.items():
            text = msg.alarm_text(key, p, lang)
            assert "{" not in text and text != key
    assert "Pumpe (switch.p)" in msg.alarm_text("part_error:pump:x", {"part": "pump:switch.p"}, "de")


def test_device_that_never_answers_does_not_block():
    from tests.test_glue import _setup  # the stand-in for Home Assistant
    _setup()
    rt = load("runtime")
    old, rt.CALL_WAIT_S = rt.CALL_WAIT_S, 0.05

    async def go():
        ev, asked = asyncio.Event(), []

        async def async_call(domain, service, data, blocking, context):
            asked.append(data["entity_id"])
            if data["entity_id"] == "switch.hang":
                await ev.wait()
        io = rt.HaIo(SimpleNamespace(services=SimpleNamespace(async_call=async_call)))
        for _ in range(3):
            assert await io.call("homeassistant", "turn_on", {"entity_id": "switch.hang"}) is False
            assert await io.call("homeassistant", "turn_on", {"entity_id": "switch.ok"}) is True
        assert asked == ["switch.hang", "switch.ok", "switch.ok", "switch.ok"]  # no pile of waiting commands
        ev.set()
        await asyncio.sleep(0.01)
        assert await io.call("homeassistant", "turn_on", {"entity_id": "switch.hang"}) is True
        with pytest.raises(ValueError):
            await io._wait(_fail())
        # while Home Assistant starts, an open call would hold up the whole start: given up and tried again
        ev.clear()
        io.hass.is_running = False
        for _ in range(2):
            assert await io.call("homeassistant", "turn_on", {"entity_id": "switch.hang"}) is False
            await asyncio.sleep(0.01)
            assert not io._pending
    try:
        asyncio.run(go())
    finally:
        rt.CALL_WAIT_S = old


async def _fail():
    raise ValueError
