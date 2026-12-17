"""0.3.15: white light and plant light as two lights (RGBW lamps with an own day mix)."""
import copy

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")
Obs = load("light_control").Obs


class ColourIo(FakeIo):
    """FakeIo that also keeps the colour a lamp was given."""

    async def call(self, domain, service, data):
        await super().call(domain, service, data)
        eid = data["entity_id"]
        if domain == "light" and service == "turn_on":
            o = self.states[eid]
            attrs = dict(o.attrs)
            for k in ("rgbw_color", "rgb_color", "color_temp_kelvin"):
                if k in data:
                    for old in ("rgbw_color", "rgb_color", "color_temp_kelvin"):
                        attrs.pop(old, None)
                    attrs[k] = data[k]
            self.states[eid] = Obs("on", attrs)


RGBW = {"supported_color_modes": ["rgbw"]}


def make(enabled=True, wave=None):
    c = copy.deepcopy(FULL)
    c["modules"] = ["light"]
    c["light"].update({"stage": "3", "day_color_mode": "color", "day_rgb": [128, 0, 128], "day_white_pct": 70})
    if wave:
        c["light"]["wave_lights"] = wave
    io = ColourIo()
    t = ctl.TankController(c, io, "Palu", "de")
    t.set_enabled(enabled)
    io.set("light.lamp", "off", **RGBW)
    io.set("switch.sock", "off")
    for w in wave or []:
        io.set(w, "off", **RGBW)
    return t, io


def attrs(io, eid="light.lamp"):
    return io.states[eid].attrs


def test_only_for_colour_lamps_with_own_mix():
    t, _ = make()
    assert t.has_channels()
    c = copy.deepcopy(FULL)
    c["modules"] = ["light"]
    c["light"].update({"stage": "3", "day_color_mode": "temperature"})
    assert not ctl.TankController(c, FakeIo()).has_channels()
    c["light"].update({"stage": "2", "day_color_mode": "color"})
    assert not ctl.TankController(c, FakeIo()).has_channels()


def test_white_alone_at_night_then_plant_light_added():
    t, io = make(enabled=False)  # by hand: works while Control is off
    run(t, D(22))
    t.set_channels(white=50)
    run(t, D(22, 1), D(22, 2))
    assert io.states["switch.sock"].is_on and io.states["light.lamp"].is_on
    assert attrs(io)["rgbw_color"] == [0, 0, 0, 255]
    assert round(attrs(io)["brightness"] / 2.55) == 50
    assert t.channel_state()["white"] == 50 and t.channel_state()["plant"] == 0
    assert t.snapshot.light_manual == "mix"

    t.set_channels(plant=80)
    run(t, D(22, 3))
    assert attrs(io)["rgbw_color"] == [255, 0, 255, 159]  # plant 80 % carries the brightness, white scaled to 50 %
    assert round(attrs(io)["brightness"] / 2.55) == 80

    t.set_channels(white=0, plant=0)
    run(t, D(22, 4))
    assert not io.states["light.lamp"].is_on
    assert t.light_manual == "off"


def test_reads_the_scheduled_day_mix():
    t, io = make()
    run(t, D(12), D(12, 1))
    st = t.channel_state()
    assert st["white"] == 70 and st["plant"] == 50 and st["rgb"] == (255, 0, 255)
    t.set_channels(white=0)  # white off, plant light stays as it is
    run(t, D(12, 2))
    assert attrs(io)["rgbw_color"] == [255, 0, 255, 0]
    assert round(attrs(io)["brightness"] / 2.55) == 50


def test_hand_mix_ends_with_next_phase_and_with_resume():
    t, io = make()
    run(t, D(12))
    t.set_channels(white=0)
    run(t, D(12, 1))
    t.resume_light()
    run(t, D(12, 2))
    assert attrs(io)["rgbw_color"] == [128, 0, 128, 178]  # day mix again
    t.set_channels(plant=0)
    run(t, D(12, 3), D(15, 0), D(15, 1))  # sunset begins: schedule again
    assert t.light_manual is None


def test_plant_colour_can_be_changed():
    t, io = make()
    run(t, D(22))
    t.set_channels(plant=100, rgb=(255, 0, 64))
    run(t, D(22, 1), D(22, 2))
    assert attrs(io)["rgbw_color"] == [255, 0, 64, 0]
    assert t.channel_state()["rgb"] == (255, 0, 64)


def test_wave_segments_get_the_mix():
    segs = ["light.s1", "light.s2"]
    t, io = make(wave=segs)
    run(t, D(22))
    t.set_channels(white=100)
    run(t, D(22, 1), D(22, 2), D(22, 3))
    for s in segs:
        assert io.states[s].is_on and attrs(io, s)["rgbw_color"] == [0, 0, 0, 255]
    assert t.channel_state()["white"] == 100


def test_toggle_clears_the_mix():
    t, io = make()
    run(t, D(22))
    t.set_channels(white=40)
    run(t, D(22, 1), D(22, 2))
    assert t.toggle_light() == "off"
    run(t, D(22, 3))
    assert not io.states["light.lamp"].is_on and t.channels is None
