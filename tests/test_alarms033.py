"""0.3.3: air limits, overheat protection of the light, devices that do not answer, log while Control is off."""
import copy
from datetime import timedelta

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")
wd = load("watchdog_logic")


def make(cfg=None, enabled=True):
    io = FakeIo()
    c = ctl.TankController(copy.deepcopy(cfg or FULL), io, "Palu", "de")
    c.set_enabled(enabled)
    return c, io


def minutes(start, n, step=1):
    return [start + timedelta(minutes=i) for i in range(0, n + 1, step)]


def test_limit_breached_and_hysteresis():
    assert wd.limit_breached(15.0, 16, True, False, 0.5)
    assert not wd.limit_breached(16.2, 16, True, False, 0.5)
    assert wd.limit_breached(16.2, 16, True, True, 0.5)  # active: ends only at 16.5
    assert not wd.limit_breached(16.6, 16, True, True, 0.5)
    assert wd.limit_breached(31, 30, False, False, 0.5)
    assert not wd.limit_breached(31, 0, False, False, 0.5)  # 0 = off
    assert not wd.limit_breached(31, None, False, False, 0.5)
    assert not wd.limit_breached(None, 30, False, False, 0.5)


def air_cfg():
    cfg = copy.deepcopy(FULL)
    cfg["sensors"].update({"air_temp_sensor": "sensor.air", "air_humidity_sensor": "sensor.hum",
                           "air_temp_alarm_below": 16, "air_temp_alarm_above": 30, "humidity_alarm_below": 55})
    return cfg


def base_states(io):
    for eid, st in {"sensor.t1": "23", "sensor.t2": "23", "switch.heat": "off", "switch.pump": "on", "sensor.pump_w": "5",
                    "switch.fan": "off", "switch.mist": "off", "light.lamp": "off", "switch.sock": "off",
                    "sensor.air": "24", "sensor.hum": "80"}.items():
        io.set(eid, st)


def test_air_limits_warn_after_delay_and_clear():
    c, io = make(air_cfg())
    base_states(io)
    io.set("sensor.air", "31.0")
    io.set("sensor.hum", "50")
    run(c, *minutes(D(22), 14))
    assert not [m for m in io.sent if m[2].startswith(("Lufttemperatur", "Luftfeuchtigkeit"))]  # 14 minutes: still within the delay
    run(c, D(22, 16))
    texts = [m[2] for m in io.sent]
    assert any("Lufttemperatur 31.0 °C ist über 30.0 °C" in t for t in texts)
    assert any("Luftfeuchtigkeit 50 % ist unter 55 %" in t for t in texts)
    # just below the limit: no flapping, the warning stays
    io.set("sensor.air", "29.8")
    run(c, D(22, 17))
    assert "air_temp_high" in c.snapshot.alarms
    io.set("sensor.air", "29.0")
    run(c, D(22, 18))
    assert "air_temp_high" not in c.snapshot.alarms
    assert any(m[1] == "Palu: behoben" for m in io.sent)


def test_air_limits_are_off_without_values():
    c, io = make()  # FULL has no air sensor and no limits
    base_states(io)
    io.set("sensor.air", "40")
    run(c, *minutes(D(22), 30, 5))
    assert not [a for a in c.snapshot.alarms if a.startswith(("air_", "humidity_"))]


def overheat_cfg(limit=30):
    cfg = air_cfg()
    cfg["light"]["overheat_above"] = limit
    return cfg


def test_overheat_switches_light_off_and_back():
    c, io = make(overheat_cfg())
    base_states(io)
    run(c, D(12), D(12, 1))
    assert io.states["light.lamp"].is_on
    io.set("sensor.air", "30.5")
    run(c, D(12, 2))
    assert io.states["light.lamp"].is_on  # not yet: needs two minutes
    run(c, D(12, 3), D(12, 4, ))
    assert not io.states["light.lamp"].is_on and c.snapshot.overheat
    assert any("Licht wurde ausgeschaltet" in m[2] for m in io.sent)
    # somebody switches it on by hand: off again while it is too hot
    io.set("light.lamp", "on", brightness=255)
    run(c, D(12, 5))
    assert not io.states["light.lamp"].is_on
    io.set("sensor.air", "29.5")  # inside the hysteresis: stays off
    run(c, D(12, 6))
    assert not io.states["light.lamp"].is_on
    io.set("sensor.air", "28.5")
    run(c, D(12, 7))
    assert io.states["light.lamp"].is_on and not c.snapshot.overheat
    assert any(m[1] == "Palu: behoben" for m in io.sent)


def test_overheat_keeps_light_off_when_air_sensor_is_lost():
    c, io = make(overheat_cfg())
    base_states(io)
    io.set("sensor.air", "31")
    run(c, *minutes(D(12), 4))
    io.set("sensor.air", "unavailable")
    run(c, D(12, 5))
    assert not io.states["light.lamp"].is_on and c.snapshot.overheat


def test_overheat_off_by_default():
    c, io = make(air_cfg())
    base_states(io)
    io.set("sensor.air", "35")
    run(c, *minutes(D(12), 5))
    assert io.states["light.lamp"].is_on and not c.snapshot.overheat


def test_unavailable_pump_and_devices_are_reported():
    c, io = make()
    base_states(io)
    io.set("switch.pump", "unavailable")
    io.set("switch.heat", "unavailable")
    run(c, *minutes(D(22), 16))
    texts = [m[2] for m in io.sent]
    assert any("Pumpe »Pumpe« ist seit 15 Minuten nicht erreichbar" in t for t in texts)
    assert any("switch.heat" in t and "nicht erreichbar und kann nicht geschaltet werden" in t for t in texts)
    io.set("switch.pump", "on")
    run(c, D(22, 17))
    assert not [a for a in c.snapshot.alarms if a.startswith("pump_unavailable")]


def test_lamp_behind_a_socket_that_is_off_is_not_reported():
    c, io = make()
    base_states(io)
    io.set("light.lamp", "unavailable")  # night: socket off, the lamp's controller has no power
    run(c, *minutes(D(22), 30, 5))
    assert not [a for a in c.snapshot.alarms if a.startswith("device_unavailable")]
    # day: the socket is on, but the lamp does not answer
    run(c, *minutes(D(12, day=15), 20, 5))
    assert io.states["switch.sock"].is_on
    assert "device_unavailable:light.lamp" in c.snapshot.alarms


def test_control_off_writes_each_wish_once():
    c, io = make(enabled=False)
    base_states(io)
    io.set("sensor.t1", "20")
    io.set("sensor.t2", "20")
    run(c, *minutes(D(12), 10))
    assert not [x for x in io.calls]  # nothing switched
    texts = [x["text"] for x in c.preview]
    assert sum("turn_on switch.heat" in t for t in texts) == 1
    assert sum("light.lamp" in t for t in texts) == 1  # the lamp, once, not every tick
    assert sum("turn_on switch.sock" in t for t in texts) == 1
