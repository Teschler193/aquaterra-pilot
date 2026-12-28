"""0.4.5: the fan's wait after the mister and the mister's pause go on over a restart of Home Assistant."""
import json
from datetime import datetime, timedelta

from tests._load import load
from tests.test_parity0316 import FakeIo, _fan_calls, run

ctl = load("controller"); Obs = load("light_control").Obs
OFF_AT = datetime(2026, 12, 22, 15, 15)


def _tank(mister="off", humidity="95", saved=None, mister_cfg=None, enabled=True):
    data = {"modules": ["fan", "mister"],
            "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 92, "off_below": 85,
                    "pause_after_mister_min": 90},
            "mister": {"entity": "switch.m", "humidity_sensor": "sensor.h", "day_on_below": 60, "day_off_above": 75,
                       "max_runtime_min": 10, "min_pause_min": 10, **(mister_cfg or {})}}
    io = FakeIo({"switch.f": Obs("off"), "switch.m": Obs(mister), "sensor.h": Obs(humidity)})
    c = ctl.TankController(data, io)
    if saved is not None:
        c.import_state(json.loads(json.dumps(saved)))  # as the store writes and reads it
    c.set_enabled(enabled)
    return c, io


def _after_misting():
    """The mister ran and went off at OFF_AT; returns what is saved."""
    c, io = _tank("on", "70")
    run(c, OFF_AT - timedelta(minutes=5))
    assert c.state_dirty
    c.export_state()
    io.states["switch.m"] = Obs("off")
    run(c, OFF_AT)
    assert c.state_dirty  # saved at once, not only with the next other change
    return c.export_state()


def _fan_on(io):
    return [x for x in _fan_calls(io) if x[1] == "turn_on"]


def test_fan_keeps_waiting_after_a_restart():
    c, io = _tank(saved=_after_misting())
    run(c, *[OFF_AT + timedelta(minutes=m) for m in range(35, 90, 5)])
    assert not _fan_on(io)
    run(c, OFF_AT + timedelta(minutes=91))
    assert _fan_on(io)  # the wait is not longer than set


def test_mister_running_at_the_restart():
    c, io = _tank("on", "70")
    run(c, OFF_AT)
    saved = c.export_state()
    c, io = _tank("unavailable", saved=saved)  # its integration is not ready yet
    run(c, OFF_AT + timedelta(minutes=1))
    assert not _fan_on(io)
    assert c.export_state()["mister_on"]  # a second restart now does not lose it
    io.states["switch.m"] = Obs("off")
    run(c, OFF_AT + timedelta(minutes=2), OFF_AT + timedelta(minutes=90))
    assert not _fan_on(io)
    run(c, OFF_AT + timedelta(minutes=93))
    assert _fan_on(io)


def test_mister_pause_goes_on_after_a_restart():
    c, io = _tank(humidity="50", saved=_after_misting())
    run(c, OFF_AT + timedelta(minutes=3))
    assert not io.states["switch.m"].is_on
    run(c, OFF_AT + timedelta(minutes=11))
    assert io.states["switch.m"].is_on


def test_clock_set_back_does_not_block_the_fan():
    c, io = _tank(saved=_after_misting())
    start = OFF_AT - timedelta(days=2)
    run(c, start)
    assert not _fan_on(io)
    run(c, start + timedelta(minutes=91))
    assert _fan_on(io)


def test_saved_state_of_older_versions_or_broken():
    for saved in ({}, {"mister_off_since": "nonsense"}, {"mister_off_since": 5}):
        c, io = _tank(saved=saved)
        run(c, OFF_AT)
        assert _fan_on(io)


def test_control_off_does_not_save_every_tick():
    c, io = _tank("on", "90", enabled=False)  # over the target: it would be switched off
    run(c, OFF_AT)
    c.export_state()
    run(c, OFF_AT + timedelta(minutes=1), OFF_AT + timedelta(minutes=2))
    assert not c.state_dirty
