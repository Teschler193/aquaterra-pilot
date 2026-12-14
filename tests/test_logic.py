from datetime import datetime, time, timedelta

from tests._load import load

lc = load("light_control")
ll = load("light_logic")
hl = load("heater_logic")
ml = load("mister_logic")
fl = load("fan_logic")
wl = load("watchdog_logic")
al = load("alarms")
msg = load("messages")

D = lambda h, m=0: datetime(2026, 12, 14, h, m)


# ------------------------------------------------------------------ light
def light(stage, socket=None, pct=100):
    return lc.LightControl(stage, "light.l" if stage > 1 else "switch.l", socket, pct)


def test_stage1_switches_on_and_off():
    c = light(1)
    a = c.step(ll.evaluate(D(9), time(8), time(16)), lc.Obs("off"), None)
    assert a == [lc.Action("homeassistant", "turn_on", {"entity_id": "switch.l"})]
    assert c.step(ll.evaluate(D(10), time(8), time(16)), lc.Obs("on"), None) == []
    a = c.step(ll.evaluate(D(16, 1), time(8), time(16)), lc.Obs("on"), None)
    assert a[0].service == "turn_off"


def test_stage2_ramp_brightness_and_transition():
    c = light(2)
    st = ll.evaluate(D(8, 30), time(8), time(16))  # half way up
    a = c.step(st, lc.Obs("off"), None)
    assert a[0].data["brightness_pct"] == 50 and a[0].data["transition"] == 30 and "rgb_color" not in a[0].data
    # already close enough: no call
    assert c.step(st, lc.Obs("on", {"brightness": 128}), None) == []
    # day: full day brightness
    a = c.step(ll.evaluate(D(12), time(8), time(16)), lc.Obs("on", {"brightness": 128}), None)
    assert a[0].data["brightness_pct"] == 100 and "transition" not in a[0].data


def test_stage3_colour_wave_only_when_stage_changes():
    c = light(3)
    a = c.step(ll.evaluate(D(8, 5), time(8), time(16)), lc.Obs("off"), None)
    assert a[0].data["rgb_color"] == [255, 40, 0]
    a = c.step(ll.evaluate(D(8, 10), time(8), time(16)), lc.Obs("on", {"brightness": 40}), None)
    assert all("rgb_color" not in x.data for x in a)  # same wave stage, brightness only
    a = c.step(ll.evaluate(D(8, 30), time(8), time(16)), lc.Obs("on", {"brightness": 128}), None)
    assert a == [] or "rgb_color" in a[0].data
    a = c.step(ll.evaluate(D(9, 30), time(8), time(16)), lc.Obs("on", {"brightness": 255}), None)
    assert a[0].data["color_temp_kelvin"] == 4500
    a = c.step(ll.evaluate(D(15, 55), time(8), time(16)), lc.Obs("on", {"brightness": 255}), None)
    assert a[0].data["rgb_color"] == [255, 40, 0]  # sunset ends red


def test_day_brightness_setting():
    c = light(2, pct=70)
    a = c.step(ll.evaluate(D(12), time(8), time(16)), lc.Obs("on", {"brightness": 255}), None)
    assert a[0].data["brightness_pct"] == 70


def test_socket_lead_and_lag():
    c = light(2, socket="switch.s")
    st = ll.evaluate(D(9), time(8), time(16))
    a = c.step(st, lc.Obs("unavailable"), lc.Obs("off"))
    assert a == [lc.Action("homeassistant", "turn_on", {"entity_id": "switch.s"})]  # wait for the lamp
    a = c.step(st, lc.Obs("off"), lc.Obs("on"))
    assert a[0].domain == "light"
    off = ll.evaluate(D(17), time(8), time(16))
    a = c.step(off, lc.Obs("on", {"brightness": 100}), lc.Obs("on"))
    assert a == [lc.Action("homeassistant", "turn_off", {"entity_id": "light.l"})]  # lamp first
    a = c.step(off, lc.Obs("off"), lc.Obs("on"))
    assert a == [lc.Action("homeassistant", "turn_off", {"entity_id": "switch.s"})]  # then socket
    assert c.step(off, lc.Obs("unavailable"), lc.Obs("off")) == []


def test_pause_until_next_phase():
    c = light(2)
    c.step(ll.evaluate(D(12), time(8), time(16)), lc.Obs("on", {"brightness": 255}), None)
    c.paused = True
    assert c.step(ll.evaluate(D(13), time(8), time(16)), lc.Obs("off"), None) == []
    # next phase (sunset) releases it
    assert c.step(ll.evaluate(D(15, 30), time(8), time(16)), lc.Obs("off"), None) != []


# ------------------------------------------------------------------ heater
def h3(**kw):
    base = dict(is_on=False, temp=21.0, power=0.0, latched=False)
    base.update(kw)
    return hl.decide_heater(3, **base)


def test_heater_hysteresis():
    assert h3(temp=21.5).action == "on"
    assert h3(is_on=True, temp=22.5).action is None  # between on_below and off_above
    assert h3(is_on=True, temp=23.5).action == "off"
    assert h3(is_on=False, temp=22.5).action is None


def test_heater_hard_cutoff_latches_until_cool():
    d = h3(is_on=True, temp=26.2)
    assert d.action == "off" and d.latched and "heater_temp_high" in d.alarms and d.state == "cutoff"
    d = h3(is_on=False, temp=24.0, latched=True)
    assert d.action is None and d.latched  # still above off_above
    d = h3(is_on=False, temp=22.5, latched=True)
    assert not d.latched and d.action is None
    assert h3(is_on=False, temp=21.0, latched=False).action == "on"


def test_heater_low_alarm_and_sensor_lost():
    assert "heater_temp_low" in h3(temp=18.0).alarms
    d = h3(is_on=True, temp=None, no_sensor_min=20)
    assert d.action == "off" and "heater_sensor_lost" in d.alarms
    assert h3(is_on=True, temp=None, no_sensor_min=5).action is None


def test_heater_no_power_when_cold_and_on():
    d = h3(is_on=True, temp=20.5, power=0.0, no_power_min=20)
    assert "heater_no_power" in d.alarms
    assert "heater_no_power" not in h3(is_on=True, temp=22.5, power=0.0, no_power_min=999).alarms


def test_heater_stage1_and_2():
    assert hl.decide_heater(1, is_on=False, temp=None, power=None).action == "on"
    assert hl.decide_heater(2, is_on=True, temp=None, power=0.0, no_power_min=200).alarms
    assert not hl.decide_heater(2, is_on=True, temp=None, power=0.0, no_power_min=30).alarms
    assert not hl.decide_heater(2, is_on=True, temp=None, power=40.0, no_power_min=999).alarms


# ------------------------------------------------------------------ mister
def mi(**kw):
    base = dict(is_on=False, humidity=60.0, now=time(12), day_start=time(7), night_start=time(21),
                day_on_below=70, day_off_above=85, night_on_below=80, night_off_above=95,
                running_min=0, since_off_min=60, max_runtime_min=10, min_pause_min=10)
    base.update(kw)
    return ml.decide_mister(**base)


def test_mister_day_night_and_pause():
    assert mi() == ("on", None)
    assert mi(humidity=75) == (None, None)
    assert mi(humidity=75, now=time(22)) == ("on", None)  # night threshold is higher
    assert mi(since_off_min=3) == (None, None)  # minimum pause
    assert mi(is_on=True, humidity=86) == ("off", "target")
    assert mi(is_on=True, humidity=80, running_min=11) == ("off", "runtime")
    assert mi(is_on=True, humidity=None) == ("off", "no_reading")
    assert mi(humidity=None) == (None, None)


def test_mister_window_over_midnight():
    assert ml.is_day(time(1), time(20), time(6)) and not ml.is_day(time(12), time(20), time(6))


# ------------------------------------------------------------------ fan, watchdog, alarms
def test_fan_hysteresis():
    assert fl.decide_fan(is_on=False, value=82, on_above=80, off_below=70) == "on"
    assert fl.decide_fan(is_on=True, value=75, on_above=80, off_below=70) is None
    assert fl.decide_fan(is_on=True, value=69, on_above=80, off_below=70) == "off"
    assert fl.decide_fan(is_on=True, value=None, on_above=80, off_below=70) is None


def test_watchdog_helpers():
    assert wl.pump_no_power(True, 0.2, 20, 15) and not wl.pump_no_power(True, 5, 20, 15)
    assert not wl.pump_no_power(False, 0, 20, 15) and not wl.pump_no_power(True, None, 20, 15)
    assert wl.sensor_difference([23.0, 25.5]) == 2.5 and wl.sensor_difference([23.0]) is None
    assert list(wl.sensor_alarms({"sensor.a": 30, "sensor.b": 5}, 15)) == ["sensor_unavailable:sensor.a"]


def test_timers_and_alarm_book():
    t = al.Timers()
    assert t.minutes("k", True, D(8)) == 0
    assert t.minutes("k", True, D(8, 30)) == 30
    assert t.minutes("k", False, D(9)) == 0 and t.minutes("k", True, D(9, 5)) == 0
    b = al.AlarmBook(repeat_min=60)
    assert [e.kind for e in b.update({"a": {}}, D(8))] == ["raised"]
    assert b.update({"a": {}}, D(8, 30)) == []
    assert [e.kind for e in b.update({"a": {}}, D(9))] == ["repeat"]
    assert [e.kind for e in b.update({}, D(9, 10))] == ["cleared"]


def test_messages_both_languages():
    t, m = msg.notification("raised", "heater_temp_low", {"value": 18.4, "limit": 19.0}, "Palu", "de")
    assert t == "Palu: Warnung" and "18.4" in m and "unter" in m
    t, m = msg.notification("cleared", "sensor_unavailable:sensor.x", {"entity": "sensor.x", "minutes": 20}, "Palu", "en")
    assert t == "Palu: resolved" and "sensor.x" in m
    assert msg.alarm_text("nope", {}, "de") == "nope"


def test_water_change_amount():
    assert msg.water_change_liters(120, 30) == 36 and msg.water_change_liters(None, 30) is None
    assert "36 Liter" in msg.water_change_text(30, 120, "de") and "36 litres" in msg.water_change_text(30, 120, "en")
    assert "30 %" in msg.water_change_text(30, None, "de") and "Liter" not in msg.water_change_text(30, None, "de")
