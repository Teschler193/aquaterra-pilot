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
    assert "light_still_unreachable" in t.snapshot.alarms  # the second warning
    assert "device_unavailable:light.lamp" not in t.snapshot.alarms  # not twice
    assert any("weiterhin nicht erreichbar" in m[2] for m in io.sent)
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


def test_day_colour_mix_and_light_values():
    lcm = load("light_control")
    lc = lcm.LightControl(3, "light.l")
    assert lc.day_colour_data({}) == {"color_temp_kelvin": 4500}
    lc.set_day_colour("color", None, [128, 0, 128], 70)
    assert lc.day_colour_data({"supported_color_modes": ["rgbw"]}) == {"rgbw_color": [128, 0, 128, 178]}
    assert lc.day_colour_data({"supported_color_modes": ["rgb"]}) == {"rgb_color": [128, 0, 128]}
    lc.set_day_colour("temperature", 5000)
    assert lc.day_colour_data({}) == {"color_temp_kelvin": 5000}


def test_day_colour_is_sent_at_day():
    c = cfg(stage="3", day_color_mode="color", day_rgb=[128, 0, 128], day_white_pct=70, ramp_min=0)
    t, io = make(c)
    io.set("light.lamp", "off", supported_color_modes=["rgbw"])
    run(t, D(12), D(12, 1))
    sent = [x[2] for x in io.calls if x[0] == "light" and x[1] == "turn_on"]
    assert sent and sent[0]["rgbw_color"] == [128, 0, 128, 178]


def test_set_light_value_moves_schedule():
    t, io = make(cfg())
    t.set_light_value("on_time", time(13))
    run(t, D(12), D(12, 1))
    assert not io.states["light.lamp"].is_on
    run(t, D(13, 30))
    assert io.states["light.lamp"].is_on
    t.set_light_value("brightness_pct", 40)
    assert t.light_ctl.day_pct == 40 and t.light_cfg["brightness_pct"] == 40
