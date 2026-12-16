"""0.3.8: a device switched off by hand comes back on after a set time, with a message."""
import copy
from datetime import timedelta

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")


def make(restore=5, modules=("pumps",), enabled=True):
    c = copy.deepcopy(FULL)
    c["modules"] = list(modules)
    c["notifications"]["restore_min"] = restore
    io = FakeIo()
    t = ctl.TankController(c, io, "Palu", "de")
    t.set_enabled(enabled)
    io.set("switch.pump", "on")
    io.set("sensor.pump_w", 10)
    io.set("light.lamp", "off")
    io.set("switch.sock", "off")
    return t, io


def hand(t, io, eid, state, now):
    io.set(eid, state)
    t.note_external(eid, now)


def test_pump_comes_back_with_message():
    t, io = make()
    run(t, D(12))
    hand(t, io, "switch.pump", "off", D(12, 1))
    run(t, D(12, 2), D(12, 5))
    assert not io.states["switch.pump"].is_on  # still in the pause
    run(t, D(12, 6, ) + timedelta(seconds=30))
    assert io.states["switch.pump"].is_on
    msgs = [m for m in io.sent if "wieder eingeschaltet" in m[2]]
    assert len(msgs) == 1 and "»Pumpe« war 6 Minuten aus" in msgs[0][2]
    assert msgs[0][1] == "Palu: wieder eingeschaltet"


def test_default_is_30_minutes():
    t, io = make(restore=None)
    run(t, D(12))
    hand(t, io, "switch.pump", "off", D(12))
    run(t, D(12, 29))
    assert not io.states["switch.pump"].is_on
    run(t, D(12, 30))
    assert io.states["switch.pump"].is_on


def test_switched_on_again_by_hand_no_message():
    t, io = make()
    run(t, D(12))
    hand(t, io, "switch.pump", "off", D(12, 1))
    hand(t, io, "switch.pump", "on", D(12, 2))
    run(t, D(12, 10))
    assert not [m for m in io.sent if "wieder eingeschaltet" in m[2]]


def test_control_off_no_switch_no_message():
    t, io = make(enabled=False)
    run(t, D(12))
    hand(t, io, "switch.pump", "off", D(12, 1))
    run(t, D(12, 10))
    assert not io.states["switch.pump"].is_on and not io.sent


def test_light_socket_switched_off_in_light_period_comes_back():
    t, io = make(modules=("light",))
    run(t, D(12), D(12, 1))
    assert io.states["switch.sock"].is_on and io.states["light.lamp"].is_on
    io.set("light.lamp", "unavailable")
    hand(t, io, "switch.sock", "off", D(12, 2))
    run(t, D(12, 3), D(12, 6))
    assert not io.states["switch.sock"].is_on
    run(t, D(12, 7, ) + timedelta(seconds=30))
    assert io.states["switch.sock"].is_on
    assert any("»Licht-Steckdose« war" in m[2] for m in io.sent)


def test_much_later_turn_on_by_rule_gets_no_message():
    t, io = make()
    t._hand_off["switch.fan"] = D(6)
    t._now = D(12)
    import asyncio
    asyncio.run(t._note_restored("switch.fan"))
    assert not io.sent
