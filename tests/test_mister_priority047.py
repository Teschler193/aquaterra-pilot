"""0.4.7: the mister has priority: while it runs, the fan is off, whatever its sensor or a fixed time says."""
from datetime import datetime, timedelta

from tests._load import load
from tests.test_parity0316 import FakeIo, _fan_calls, run

ctl = load("controller"); Obs = load("light_control").Obs
T = datetime(2026, 12, 31, 15, 0)


def _m(n):
    return T + timedelta(minutes=n)


def _tank(fan=None, mister=None, fan_state="on", mister_state="off", humidity="95", enabled=True):
    data = {"modules": ["fan", "mister"],
            "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 92, "off_below": 85,
                    "pause_after_mister_min": 90, **(fan or {})},
            "mister": {"entity": "switch.m", "humidity_sensor": "sensor.h", "day_on_below": 60, "day_off_above": 99,
                       "max_runtime_min": 10, "min_pause_min": 10, **(mister or {})}}
    io = FakeIo({"switch.f": Obs(fan_state), "switch.m": Obs(mister_state), "sensor.h": Obs(humidity)})
    c = ctl.TankController(data, io)
    c.set_enabled(enabled)
    return c, io


def _on(io, eid="switch.f"):
    return io.states[eid].is_on


def test_running_fan_goes_off_when_the_mister_starts_and_waits():
    c, io = _tank(mister={"fixed_times": "15:00", "fixed_run_min": 5})
    run(c, _m(-1))
    assert _on(io)  # humid air: the fan runs
    run(c, _m(0))
    assert _on(io, "switch.m") and not _on(io)  # in the same check
    run(c, *[_m(i) for i in range(1, 94)])
    assert not _on(io, "switch.m") and not _on(io)
    run(c, _m(96))
    assert _on(io)  # 90 minutes after the mister went off


def test_mister_switched_by_hand_or_another_app_counts_too():
    c, io = _tank(fan={"pause_after_mister_min": 0}, mister_state="on")
    run(c, _m(0), _m(1), _m(2))
    assert not _on(io)
    assert len(_fan_calls(io)) == 1  # off once, no going back and forth
    io.states["switch.m"] = Obs("off")
    run(c, _m(3), _m(11))
    assert _on(io)  # no wait set: only the fan's minimum pause of 10 minutes counts, from when it went off


def test_same_fixed_time_mister_first_then_the_fan():
    fixed = {"fixed_times": "15:00"}
    c, io = _tank(fan={**fixed, "fixed_run_min": 15}, mister={**fixed, "fixed_run_min": 5}, fan_state="off", humidity="80")
    run(c, *[_m(i) for i in range(0, 5)])
    assert _on(io, "switch.m") and not _fan_calls(io)  # the fan did not even start for a moment
    run(c, _m(5), _m(6))
    assert not _on(io, "switch.m") and _on(io)
    run(c, _m(15))
    assert not _on(io)


def test_mister_interrupts_a_fixed_fan_run():
    c, io = _tank(fan={"fixed_times": "15:00", "fixed_run_min": 30}, fan_state="off", humidity="80")
    run(c, _m(0))
    assert _on(io)
    io.states["switch.m"] = Obs("on")
    run(c, _m(5), _m(8))
    assert not _on(io)
    io.states["switch.m"] = Obs("off")
    run(c, _m(10))
    assert _on(io)  # the rest of the fixed run
    run(c, _m(30))
    assert not _on(io)


def test_fixed_fan_run_that_ends_during_the_mist_does_not_come_back():
    c, io = _tank(fan={"fixed_times": "15:00", "fixed_run_min": 5}, fan_state="off", humidity="80")
    run(c, _m(0))
    io.states["switch.m"] = Obs("on")
    run(c, _m(3), _m(6))
    io.states["switch.m"] = Obs("off")
    run(c, _m(7), _m(200))
    assert not _on(io)


def test_fan_switched_on_by_hand_goes_off_again_at_once():
    c, io = _tank(mister_state="on", fan_state="off", mister={"max_runtime_min": 60})
    run(c, _m(0))
    for i in (1, 2, 3):  # every time, not only the first
        io.states["switch.f"] = Obs("on")
        c.note_external("switch.f", _m(i))
        run(c, _m(i))
        assert not _on(io)


def test_fan_switched_on_by_hand_before_the_mister_goes_off_too():
    c, io = _tank(fan={"pause_after_mister_min": 0})
    c.note_external("switch.f", _m(0))
    io.states["switch.m"] = Obs("on")
    run(c, _m(1))
    assert not _on(io)
    io.states["switch.m"] = Obs("off")
    run(c, _m(5), _m(16))  # 10 minutes minimum pause of the fan
    assert _on(io)  # no hand pause is left: the sensor rule applies again


def test_fan_by_hand_is_respected_while_the_mister_is_off():
    c, io = _tank(humidity="80")
    c.note_external("switch.f", _m(0))
    run(c, _m(1))
    assert _on(io)


def test_fan_without_any_rule_is_not_touched():
    c, io = _tank(fan={"trigger_sensor": None}, mister_state="on")
    run(c, _m(0), _m(1))
    assert _on(io) and not _fan_calls(io)


def test_mister_module_off_does_not_matter():
    c, io = _tank(mister_state="on")
    c.mods = [m for m in c.mods if m != "mister"]
    run(c, _m(0))
    assert _on(io)


def test_control_off_only_writes_it_down():
    c, io = _tank(mister_state="on", enabled=False)
    run(c, _m(0))
    assert not io.calls and any("turn_off switch.f" in p["text"] for p in c.preview)


def test_maintenance_still_allows_switching_the_fan_off():
    c, io = _tank(mister_state="on")
    c.start_maintenance(_m(0), 60)
    run(c, _m(1))
    assert not _on(io)
