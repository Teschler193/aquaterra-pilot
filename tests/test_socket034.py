"""0.3.4: socket lead/lag and restarting a lamp that does not answer."""
import copy
from datetime import timedelta

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")
ll = load("light_logic")
from datetime import time


def test_socket_window():
    on, off = time(8), time(16)
    assert ll.socket_window(D(7, 59), on, off, 1, 1)
    assert not ll.socket_window(D(7, 58), on, off, 1, 1)
    assert ll.socket_window(D(16, 0), on, off, 1, 1)
    assert not ll.socket_window(D(16, 1), on, off, 1, 1)
    assert not ll.socket_window(D(7, 59), on, off, 0, 0)
    # over midnight
    assert ll.socket_window(D(21, 50), time(22), time(6), 15, 0)
    assert ll.socket_window(D(6, 10), time(22), time(6), 0, 15)


def cfg(**light):
    c = copy.deepcopy(FULL)
    c["modules"] = ["light"]
    c["light"].update(light)
    return c


def make(c, enabled=True):
    io = FakeIo()
    t = ctl.TankController(c, io, "Palu", "de")
    t.set_enabled(enabled)
    io.set("light.lamp", "off")
    io.set("switch.sock", "off")
    return t, io


def test_lead_and_lag():
    t, io = make(cfg(socket_lead_min=2, socket_lag_min=3))
    run(t, D(7, 57))
    assert not io.states["switch.sock"].is_on
    run(t, D(7, 58, ))
    assert io.states["switch.sock"].is_on and not io.states["light.lamp"].is_on  # socket first, lamp still off
    run(t, D(8, 0, ), D(8, 1))
    assert io.states["light.lamp"].is_on
    run(t, D(16, 0), D(16, 1))
    assert not io.states["light.lamp"].is_on and io.states["switch.sock"].is_on  # lag: socket stays on
    run(t, D(16, 3))
    assert not io.states["switch.sock"].is_on


def test_without_lead_lag_socket_follows_light():
    t, io = make(cfg())
    run(t, D(7, 59))
    assert not io.states["switch.sock"].is_on
    run(t, D(8, 0))
    assert io.states["switch.sock"].is_on


def test_dead_lamp_is_restarted_once_then_warned():
    t, io = make(cfg(controller_restart_min=5))
    io.set("switch.sock", "on")
    io.set("light.lamp", "unavailable")
    times = [D(12) + timedelta(seconds=30 * i) for i in range(10)]  # 4.5 minutes: nothing yet
    run(t, *times)
    assert not [c for c in io.calls if c[1] == "turn_off"]
    run(t, D(12, 5))
    assert ("homeassistant", "turn_off", {"entity_id": "switch.sock"}) in io.calls
    assert any("Steckdose wurde kurz aus- und wieder eingeschaltet" in m[2] for m in io.sent)
    io.states["light.lamp"] = ctl.Obs("unavailable")  # the fake turned nothing on, the lamp is still gone
    run(t, D(12, 5, ) + timedelta(seconds=30))
    assert io.states["switch.sock"].is_on  # socket back on in the next tick
    n_off = sum(1 for c in io.calls if c[1] == "turn_off")
    run(t, *[D(12, 6) + timedelta(minutes=i) for i in range(20)])
    assert sum(1 for c in io.calls if c[1] == "turn_off") == n_off  # only once per outage
    assert "device_unavailable:light.lamp" in t.snapshot.alarms  # the second warning
    # the lamp answers again: warnings clear, next outage may restart again
    io.set("light.lamp", "on", brightness=255)
    run(t, D(12, 30))
    assert not t._lamp_cycled and "light_controller_restart" not in t.snapshot.alarms


def test_restart_off_by_default_and_not_outside_window():
    t, io = make(cfg())
    io.set("switch.sock", "on")
    io.set("light.lamp", "unavailable")
    run(t, *[D(12) + timedelta(minutes=i) for i in range(10)])
    assert not [c for c in io.calls if c[2]["entity_id"] == "switch.sock" and c[1] == "turn_off"]
    t, io = make(cfg(controller_restart_min=5))
    io.set("switch.sock", "on")  # at night the socket is switched off, not restarted
    io.set("light.lamp", "unavailable")
    run(t, *[D(22) + timedelta(minutes=i) for i in range(10)])
    assert not t._lamp_cycled


def test_restart_with_control_off_only_logged():
    t, io = make(cfg(controller_restart_min=5), enabled=False)
    io.set("switch.sock", "on")
    io.set("light.lamp", "unavailable")
    run(t, *[D(12) + timedelta(minutes=i) for i in range(7)])
    assert not io.calls
    assert any("turn_off switch.sock" in x["text"] for x in t.preview)
