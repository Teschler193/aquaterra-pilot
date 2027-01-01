"""0.5.2: fan runs of a set length (with and without a sensor), and the warning for a humidity that does not move."""
import json
from datetime import datetime, timedelta

import pytest

from tests._load import load
from tests.test_parity0316 import FakeIo, run

ctl = load("controller"); msg = load("messages"); Obs = load("light_control").Obs
T = datetime(2027, 1, 1, 12, 0)
HUM = {"device_class": "humidity", "unit_of_measurement": "%"}


def _m(n):
    return T + timedelta(minutes=n)


def _tank(sensor=True, modules=("fan", "mister"), notify=None, **fan):
    f = {"entity": "switch.f", "on_above": 92, "off_below": 85, "run_min": 20, "min_pause_min": 60, **fan}
    if sensor:
        f["trigger_sensor"] = "sensor.h"
    data = {"modules": list(modules), "fan": f, "mister": {"entity": "switch.m"}, "notifications": notify or {}}
    io = FakeIo({"switch.f": Obs("off"), "switch.m": Obs("off"), "sensor.h": Obs("95", HUM)})
    c = ctl.TankController(data, io)
    c.set_enabled(True)
    return c, io


def _play(c, io, a, b, hum=None, each=None):
    """Minutes a to b in which the fan is on. hum: a number, or a function of (minute, is the fan on)."""
    on = []
    for i in range(a, b):
        if hum is not None:
            v = hum(i, io.states["switch.f"].is_on) if callable(hum) else hum
            io.states["sensor.h"] = Obs(str(v), HUM)
        if each:
            each(i)
        run(c, _m(i))
        if io.states["switch.f"].is_on:
            on.append(i)
    return on


def _runs(on):
    out = []
    for i in on:
        if out and out[-1][1] == i - 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return [(a, b - a + 1) for a, b in out]


def test_runs_its_full_length_far_below_the_lower_limit():
    c, io = _tank()
    runs = _runs(_play(c, io, 0, 300, lambda i, on: 50 if on else 95))
    assert len(runs) == 4 and all(20 <= n <= 21 for _, n in runs)
    assert all(b - a - n >= 60 for (a, n), (b, _) in zip(runs, runs[1:]))


def test_dry_air_starts_nothing():
    c, io = _tank()
    assert not _play(c, io, 0, 200, 88)


def test_without_a_sensor_run_and_pause_take_turns():
    c, io = _tank(sensor=False)
    runs = _runs(_play(c, io, 0, 250))
    assert len(runs) == 4 and all(20 <= n <= 21 for _, n in runs[:3])


def test_without_sensor_and_length_nothing_is_switched():
    c, io = _tank(sensor=False, run_min=0)
    assert not _play(c, io, 0, 200)


@pytest.mark.parametrize("sensor", [True, False])
def test_mister_ends_a_run_and_the_wait_after_it_counts(sensor):
    c, io = _tank(sensor=sensor, pause_after_mister_min=90)

    def mist(i):
        io.states["switch.m"] = Obs("on" if 5 <= i < 20 else "off")
    runs = _runs(_play(c, io, 0, 140, 95 if sensor else None, mist))
    assert runs[0] == (0, 5)
    assert 109 <= runs[1][0] <= 112 and 20 <= runs[1][1] <= 21


def test_a_lost_sensor_does_not_cut_the_run_and_starts_none():
    c, io = _tank()
    _play(c, io, 0, 2, 95)
    io.states["sensor.h"] = Obs("unavailable", {})
    assert 17 <= len(_play(c, io, 2, 200)) <= 20


def test_restart_keeps_run_and_pause():
    c, io = _tank()
    _play(c, io, 0, 10, 95)
    c2, io2 = _tank()
    c2.import_state(json.loads(json.dumps(c.export_state())))
    io2.states["switch.f"] = Obs("on")
    on = _play(c2, io2, 11, 40, 95)
    assert 20 <= on[-1] + 1 <= 22
    c3, io3 = _tank()
    c3.import_state(json.loads(json.dumps(c2.export_state())))
    assert 81 <= _play(c3, io3, 41, 100, 95)[0] <= 83


def test_fixed_time_keeps_its_own_length_and_a_run_keeps_its_own():
    c, io = _tank(fixed_times="13:00", fixed_run_min=10)
    assert _play(c, io, 0, 130, 80) == list(range(60, 70))
    c, io = _tank(fixed_times="13:00", fixed_run_min=10)
    on = _play(c, io, 0, 130, lambda i, _on: 95 if i >= 55 else 80)
    assert on[0] == 55 and 20 <= len(on) <= 21


def test_wet_sensor_is_found_over_several_runs():
    c, io = _tank()
    on = _runs(_play(c, io, 0, 250, 99.9))
    assert len(on) == 2 and "fan_no_effect" in c.snapshot.alarms  # 2 x 20 minutes, then the 3 hours pause
    c, io = _tank()
    _play(c, io, 0, 250, lambda i, on: 88 if on else 95)
    assert "fan_no_effect" not in c.snapshot.alarms


# ---------------------------------------------------------------- humidity that does not move
def _flat(c):
    return [a for a in c.snapshot.alarms if a.startswith("humidity_flat")]


def test_flat_humidity_warns_after_four_hours_also_over_a_restart():
    c, io = _tank(run_min=0)
    _play(c, io, 0, 180, lambda i, _on: 99.6 if i < 60 else 99.9)
    assert not _flat(c)
    c2, io2 = _tank(run_min=0)
    c2.import_state(json.loads(json.dumps(c.export_state())))
    io2.states["sensor.h"] = Obs("unavailable", {})
    run(c2, _m(181))
    _play(c2, io2, 182, 239, 99.9)
    assert not _flat(c2)
    _play(c2, io2, 239, 245, 99.9)
    assert _flat(c2) == ["humidity_flat:sensor.h"]
    _play(c2, io2, 245, 246, 97)
    assert not _flat(c2)


def test_flat_warning_can_be_off_and_moving_air_is_fine():
    c, io = _tank(notify={"humidity_flat_hours": 0})
    _play(c, io, 0, 300, 99.9)
    assert not _flat(c)
    c, io = _tank()
    _play(c, io, 0, 600, lambda i, _on: 90 + (i // 120) % 2)
    assert not _flat(c)


@pytest.mark.parametrize("lang", ["de", "en", "fr", "nl"])
def test_flat_text(lang):
    _t, text = msg.notification("raised", "humidity_flat:sensor.h", {"entity": "sensor.h", "hours": 4, "value": 99.9}, "Tank", lang)
    assert "sensor.h" in text and "4" in text and "100" in text
