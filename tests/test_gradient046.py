"""#22: warm and cool side on land. Warnings when the gradient is lost, nothing is switched."""
from datetime import datetime, timedelta

from tests._load import load
from tests.test_controller import FakeIo, ctl, run

messages = load("messages")
summary = load("summary")
D = lambda h, m=0, day=14: datetime(2026, 12, day, h, m)

SENSORS = {"land_warm_sensor": "sensor.warm", "land_cool_sensor": "sensor.cool",
           "land_warm_alarm_below": 30, "land_cool_alarm_above": 27}
LIGHT = {"stage": "2", "entity": "light.lamp", "on_time": "08:00:00", "off_time": "18:00:00", "ramp_min": 60}


def make(warm=34, cool=24, light=True, **sensors):
    io = FakeIo()
    io.set("sensor.warm", warm)
    io.set("sensor.cool", cool)
    io.set("light.lamp", "off")
    data = {"name": "T", "tank_type": "terrarium", "modules": ["sensors"] + (["light"] if light else []),
            "sensors": {**SENSORS, **sensors}, "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}}
    if light:
        data["light"] = LIGHT
    return ctl.TankController(data, io, "T", "en"), io


def every_minute(c, start, minutes):
    run(c, *(start + timedelta(minutes=i) for i in range(minutes + 1)))


def test_good_gradient_is_quiet_and_measured():
    c, io = make()
    every_minute(c, D(12), 30)
    assert c.snapshot.alarms == [] and (c.snapshot.land_warm, c.snapshot.land_cool) == (34, 24)
    assert {"sensor.warm", "sensor.cool"} <= set(c.watched_entities())


def test_warm_side_too_cold_after_the_delay_and_resolved_with_a_margin():
    c, io = make(warm=25)
    every_minute(c, D(12), 14)
    assert c.snapshot.alarms == []
    run(c, D(12, 15))
    assert c.snapshot.alarms == ["land_warm_low"]
    assert "warm side has only 25.0" in io.sent[-1][2]
    io.set("sensor.warm", 30.2)  # just above the limit: no flapping
    run(c, D(12, 16))
    assert c.snapshot.alarms == ["land_warm_low"]
    io.set("sensor.warm", 30.6)
    run(c, D(12, 17))
    assert c.snapshot.alarms == [] and "resolved" in io.sent[-1][1]


def test_warm_side_has_time_in_the_morning_also_after_a_restart():
    # sunrise 8 to 9, one hour to warm up: from 10 on it counts; a new controller = Home Assistant just started
    c, io = make(warm=22)
    every_minute(c, D(9, 30), 29)
    assert c.snapshot.alarms == []
    every_minute(c, D(10), 15)
    assert c.snapshot.alarms == ["land_warm_low"]
    c, io = make(warm=22)
    every_minute(c, D(10, 30), 15)
    assert c.snapshot.alarms == ["land_warm_low"]


def test_night_cools_down_without_a_warning_and_without_a_false_resolved():
    c, io = make(warm=25)
    every_minute(c, D(16), 55)
    assert c.snapshot.alarms == ["land_warm_low"]
    n = len(io.sent)
    every_minute(c, D(17), 300)  # sunset from 17, then dark
    assert c.snapshot.alarms == [] and len(io.sent) == n
    every_minute(c, D(10, 0, 15), 15)  # still broken the next day: reported again
    assert c.snapshot.alarms == ["land_warm_low"] and len(io.sent) == n + 1


def test_cool_side_too_warm_also_at_night_and_during_maintenance():
    c, io = make(cool=29)
    c.start_maintenance(D(2), 60)
    every_minute(c, D(2), 15)
    assert c.snapshot.alarms == ["land_cool_high"]
    assert not [x for x in io.calls if x[0] != "light"]  # only warns


def test_lost_sensor_does_not_resolve_the_warning():
    c, io = make(cool=29)
    every_minute(c, D(12), 15)
    io.set("sensor.cool", "unavailable")
    every_minute(c, D(12, 16), 20)
    assert c.snapshot.alarms == ["land_cool_high", "sensor_unavailable:sensor.cool"]
    assert not [m for m in io.sent if "resolved" in m[1]]


def test_faulty_reading_is_ignored_and_reported():
    for bad in (85, -127):
        c, io = make(cool=bad)
        every_minute(c, D(12), 15)
        assert c.snapshot.alarms == ["land_sensor_implausible:sensor.cool"] and c.snapshot.land_cool is None


def test_one_sensor_no_limits_and_no_light_module():
    c, io = make(warm=20, light=False, land_cool_sensor=None)
    every_minute(c, D(2), 15)  # without a schedule the warm side always counts
    assert c.snapshot.alarms == ["land_warm_low"]
    c, io = make(warm=5, cool=40, land_warm_alarm_below=0, land_cool_alarm_above=0)
    every_minute(c, D(12), 30)
    assert c.snapshot.alarms == []


def test_texts_and_summary():
    p = {"value": 20.0, "limit": 25.0}
    assert "Wassertemperatur" in messages.alarm_text("heater_temp_low", p, "de")
    assert "Wasser" not in messages.alarm_text("heater_temp_low", {**p, "land": True}, "de")
    data = {"name": "T", "tank_type": "terrarium", "modules": ["sensors"], "sensors": SENSORS}
    assert "warme Seite (Warnung unter 30 °C), kühle Seite (Warnung über 27 °C)" in summary.build_summary(data, "de")
    assert "warm side (warning below 30 °C), cool side (warning above 27 °C)" in summary.build_summary(data, "en")


def test_terrarium_heater_warning_does_not_talk_about_water():
    io = FakeIo()
    io.set("switch.mat", "off")
    io.set("sensor.ground", 15)
    c = ctl.TankController({"name": "T", "tank_type": "terrarium", "modules": ["heater"], "heater": {
        "stage": "3", "entity": "switch.mat", "temp_sensors": ["sensor.ground"], "on_below": 25, "off_above": 27,
        "hard_off_above": 32, "alarm_below": 18}, "notifications": {"notify_services": ["notify.phone"]}}, io, "T", "en")
    run(c, D(12))
    assert "Temperature at the heater 15.0" in io.sent[-1][2] and "ater temperature" not in io.sent[-1][2]


def test_alarm_delay_zero_does_not_report_working_sensors():
    c, io = make()
    c.delay = 0
    run(c, D(12))
    assert c.snapshot.alarms == []
    io.set("sensor.cool", "unavailable")
    run(c, D(12, 1))
    assert c.snapshot.alarms == ["sensor_unavailable:sensor.cool"]
