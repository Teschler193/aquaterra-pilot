"""0.4.7: a wet humidity sensor reads ~99 % for hours: the fan stops and warns instead of running without end."""
import json
from datetime import datetime, timedelta

from tests._load import load
from tests.test_parity0316 import FakeIo, run

ctl = load("controller"); msg = load("messages"); Obs = load("light_control").Obs
T = datetime(2026, 12, 31, 16, 45)
HUM = {"device_class": "humidity", "unit_of_measurement": "%"}


def _m(n):
    return T + timedelta(minutes=n)


def _tank(attrs=HUM, enabled=True, **fan):
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 92, "off_below": 85, **fan}}
    io = FakeIo({"switch.f": Obs("off"), "sensor.h": Obs("98.5", attrs)})
    io.attrs = attrs
    c = ctl.TankController(data, io)
    c.set_enabled(enabled)
    return c, io


def _play(c, io, start, end, hum):
    """Minute by minute; hum = number or {minute: value} (holds until the next). Returns the minutes the fan was on."""
    on, v = [], None
    for i in range(start, end):
        v = hum if not isinstance(hum, dict) else hum.get(i, v)
        if v is not None:
            io.states["sensor.h"] = Obs(str(v), io.attrs)
        run(c, _m(i))
        if io.states["switch.f"].is_on:
            on.append(i)
    return on


def test_wet_sensor_stops_the_fan_and_warns():
    c, io = _tank()
    # recorded: a short dip after the start, then up to 99.6 % and it stays there
    on = _play(c, io, 0, 120, {0: 98.5, 1: 97, 2: 93.6, 6: 94.6, 8: 95.6, 11: 96.6, 13: 97.6, 16: 98.6, 22: 99.6, 49: 98.6})
    assert on[0] == 0 and on[-1] == 31  # it did fall by 3 % in minute 2, so 30 minutes from there
    assert "fan_no_effect" in c.snapshot.alarms


def test_retry_after_three_hours_and_warning_stays():
    c, io = _tank()
    on = _play(c, io, 0, 400, 99.6)
    assert on == list(range(0, 31)) + list(range(211, 242))
    assert "fan_no_effect" in c.snapshot.alarms


def test_dry_again():
    c, io = _tank()
    _play(c, io, 0, 60, 99.6)
    _play(c, io, 60, 62, 80)
    assert "fan_no_effect" not in c.snapshot.alarms
    assert _play(c, io, 62, 65, 93) == [62, 63, 64]  # no wait left


def test_slow_but_real_airing_is_not_stopped():
    c, io = _tank()
    # recorded: hardly anything for 18 minutes, then it falls
    on = _play(c, io, 0, 45, {0: 98.3, 3: 96.2, 21: 95.2, 23: 94.2, 25: 93.2, 26: 92.2, 28: 91.2, 35: 88.2, 42: 86.2, 44: 85})
    assert on == list(range(0, 44)) and "fan_no_effect" not in c.snapshot.alarms


def test_balance_between_the_limits_is_fine():
    c, io = _tank()
    _play(c, io, 0, 5, 93)
    assert len(_play(c, io, 5, 200, 88)) == 195


def test_not_for_temperature_and_can_be_switched_off():
    c, io = _tank({"device_class": "temperature", "unit_of_measurement": "°C"}, on_above=28, off_below=26)
    assert len(_play(c, io, 0, 200, 30)) == 200
    c, io = _tank(no_effect_min=0)
    assert len(_play(c, io, 0, 200, 99)) == 200


def test_fixed_times_still_run_and_end():
    c, io = _tank(fixed_times="17:45", fixed_run_min=10)
    on = _play(c, io, 0, 100, 99.6)
    assert on == list(range(0, 31)) + list(range(60, 70))


def test_lock_survives_a_restart():
    c, io = _tank()
    _play(c, io, 0, 40, 99.6)
    saved = json.loads(json.dumps(c.export_state()))
    c2, io2 = _tank()
    c2.import_state(saved)
    assert not _play(c2, io2, 41, 100, 99.6)
    assert "fan_no_effect" in c2.snapshot.alarms


def test_sensor_gone_keeps_the_warning_text_readable():
    c, io = _tank()
    _play(c, io, 0, 40, 99.6)
    io.states["sensor.h"] = Obs("unavailable", {})
    run(c, _m(41))
    assert "fan_no_effect" in c.snapshot.alarms and not io.states["switch.f"].is_on
    for lang in ("de", "en"):
        _t, text = msg.notification("raised", "fan_no_effect", {"name": "f", "entity": "sensor.h", "minutes": 30, "value": 99.6}, "Tank", lang)
        assert "30" in text and "sensor.h" in text
