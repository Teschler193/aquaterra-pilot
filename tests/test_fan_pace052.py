"""0.5.2: a fan that blows on its own sensor must not switch the socket every minute."""
from datetime import datetime, timedelta

import pytest

from tests._load import load
from tests.test_parity0316 import FakeIo, _fan_calls, run

ctl = load("controller"); Obs = load("light_control").Obs
T = datetime(2027, 1, 1, 17, 53)
HUM = {"device_class": "humidity", "unit_of_measurement": "%"}


def _tank(modules=("fan",), **fan):
    data = {"modules": list(modules), "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 92, "off_below": 85, **fan},
            "mister": {"entity": "switch.m"}}
    io = FakeIo({"switch.f": Obs("off"), "switch.m": Obs("off"), "sensor.h": Obs("93", HUM)})
    c = ctl.TankController(data, io)
    c.set_enabled(True)
    return c, io


def _hum(io, v):
    io.states["sensor.h"] = Obs(str(v), HUM)


def _swing(c, io, minutes):
    """As recorded: the humidity falls 1 % in 7 s while the fan runs and rises 1 % in 9 s while it is off."""
    v, t = 93.0, T
    switched = []
    while t < T + timedelta(minutes=minutes):
        was = io.states["switch.f"].is_on
        v = max(83.0, v - 1.4) if was else min(95.0, v + 1.1)
        _hum(io, round(v, 1))
        run(c, t)
        if io.states["switch.f"].is_on != was:
            switched.append(t)
        t += timedelta(seconds=10)
    return switched


def test_swinging_humidity_switches_rarely():
    c, io = _tank(min_run_min=0, min_pause_min=0)
    assert len(_swing(c, io, 120)) > 60  # the rule alone does what was seen
    c, io = _tank()
    times = _swing(c, io, 120)
    assert 12 <= len(times) <= 17
    gaps = [(b - a).total_seconds() / 60 for a, b in zip(times, times[1:])]
    assert min(gaps[0::2]) >= 5 and min(gaps[1::2]) >= 10  # on, off, on, ...


def _running(**kw):
    c, io = _tank(**kw)
    run(c, T, T + timedelta(seconds=10))
    assert io.states["switch.f"].is_on
    return c, io, T + timedelta(minutes=1)


def test_mister_does_not_wait():
    c, io, t = _running(modules=("fan", "mister"))
    io.states["switch.m"] = Obs("on")
    run(c, t)
    assert not io.states["switch.f"].is_on


def test_lost_sensor_does_not_wait():
    c, io, t = _running(min_run_min=60)
    io.states["sensor.h"] = Obs("unavailable", HUM)
    run(c, t, t + timedelta(minutes=c.delay + 1))
    assert not io.states["switch.f"].is_on


def test_fixed_time_does_not_wait_for_the_pause():
    c, io, t = _running(fixed_times="18:00", fixed_run_min=2, min_pause_min=60)
    _hum(io, 80)
    run(c, T + timedelta(minutes=6), T + timedelta(minutes=6, seconds=30))
    assert not io.states["switch.f"].is_on
    run(c, T + timedelta(minutes=7))
    assert io.states["switch.f"].is_on
    run(c, T + timedelta(minutes=8), T + timedelta(minutes=9, seconds=5))
    assert not io.states["switch.f"].is_on  # ends on time, minimum run or not


@pytest.mark.parametrize("gap", ["unavailable", "unknown"])
def test_unreachable_socket_does_not_end_the_pause(gap):
    c, io, _ = _running()
    _hum(io, 80)
    t = T + timedelta(minutes=6)
    run(c, t, t + timedelta(seconds=10))
    _hum(io, 95)
    io.states["switch.f"] = Obs(gap)
    run(c, t + timedelta(minutes=1))
    io.states["switch.f"] = Obs("off")
    n = len(_fan_calls(io))
    run(c, t + timedelta(minutes=2))
    assert len(_fan_calls(io)) == n
    run(c, t + timedelta(minutes=11))
    assert io.states["switch.f"].is_on


def test_after_a_start_and_a_clock_set_back():
    c, io = _tank()
    io.states["switch.f"] = Obs("on"); _hum(io, 80)
    run(c, T)
    assert not io.states["switch.f"].is_on  # not known how long it ran: the rule applies at once
    run(c, T + timedelta(seconds=10))
    _hum(io, 95)
    run(c, T - timedelta(hours=1), T - timedelta(minutes=49))
    assert io.states["switch.f"].is_on  # waits 10 minutes, not an hour more
