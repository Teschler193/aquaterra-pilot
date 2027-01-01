"""0.5.4: the humidity rule of the mister waits for a fan run of a set length."""
from tests._load import load
from tests.test_fan_runs053 import HUM, _m, _play, _runs, _tank
from tests.test_parity0316 import run

Obs = load("light_control").Obs


def _night(**mister):
    c, io = _tank(pause_after_mister_min=90)
    c.data["mister"].update(humidity_sensor="sensor.h", day_on_below=75, day_off_above=85, night_on_below=75,
                            night_off_above=85, **mister)
    return c, io


def _watch(io, sprayed):
    return lambda i: sprayed.append(i) if io.states["switch.m"].is_on else None


def test_fan_runs_its_full_length_although_the_humidity_is_below_the_mister_limit():
    c, io = _night()
    sprayed, off = [], [0]

    def hum(i, on):  # falls quickly, and recovers within three minutes after the run
        off[0] = 0 if on else off[0] + 1
        return 70 if on or (i > 1 and off[0] <= 2) else 95

    runs = _runs(_play(c, io, 0, 200, hum, _watch(io, sprayed)))
    assert len(runs) >= 2 and all(20 <= n <= 21 for _, n in runs) and not sprayed


def test_really_dry_air_is_sprayed_soon_after_the_run():
    c, io = _night()
    sprayed = []
    runs = _runs(_play(c, io, 0, 40, lambda i, on: 95 if i == 0 else 60, _watch(io, sprayed)))
    assert 20 <= runs[0][1] <= 21 and 24 <= sprayed[0] <= 28


def test_fixed_spray_time_still_comes_first():
    c, io = _night(fixed_times="12:10", fixed_run_min=5)
    on = _play(c, io, 0, 14, lambda i, on: 80 if on else 95)
    assert on and max(on) <= 10 and io.states["switch.m"].is_on


def test_without_a_set_length_the_mister_does_not_wait():
    c, io = _night()
    c.data["fan"]["run_min"] = 0
    _play(c, io, 0, 1, 95)
    io.states["sensor.h"] = Obs("70", HUM)
    run(c, _m(1)); run(c, _m(2))
    assert io.states["switch.m"].is_on and not io.states["switch.f"].is_on


def test_a_restart_keeps_the_mister_waiting_and_an_idle_fan_does_not():
    Pace = load("fan_logic").FanPace
    p = Pace(); p.update(_m(0), False)
    assert not p.holds_mister(_m(1), 20)
    p.update(_m(2), True)
    q = Pace(); q.restore(p.export())
    assert q.holds_mister(_m(10), 20) and not q.holds_mister(_m(28), 20)
    assert not q.holds_mister(_m(10), 0) and not q.holds_mister(_m(68), 600)
