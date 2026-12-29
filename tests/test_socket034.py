"""0.3.4: day colour and light values (the socket: see test_socket_stays_on045.py)."""
import copy

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")
from datetime import time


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
