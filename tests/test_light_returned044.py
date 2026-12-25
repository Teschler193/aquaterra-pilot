"""0.4.4: a lamp controller that restarted comes back with its own state; the schedule is sent again."""
import asyncio
import importlib
import types

import pytest

from tests.test_glue import Hass, State, _setup
from tests.test_moon import D, SEGS, _ctl, _wander, run

BOOT = {"brightness": 128, "supported_color_modes": ["rgb"]}


def _restart(c, io, ents):
    """All lamps were away and are back on with the controller's own colour and brightness."""
    for e in ents:
        io.set(e, "on", **BOOT)
        c.note_returned(e)
    io.calls.clear()


def _sent(io, eid):
    return [(s, d) for _, s, d in io.calls if d["entity_id"] == eid]


def test_moon_segment_is_sent_again():
    c, io = _wander()
    run(c, D(20, 35))
    _restart(c, io, ["light.lamp", *SEGS])
    run(c, D(20, 36))
    assert _sent(io, "light.seg1") == [
        ("turn_on", {"entity_id": "light.seg1", "brightness_pct": 5, "transition": 20, "rgb_color": [40, 60, 255]})]
    assert all(_sent(io, e)[0][0] == "turn_off" for e in SEGS[1:])
    assert _sent(io, "light.lamp")[0][1]["brightness_pct"] == 100
    io.calls.clear()
    run(c, D(20, 37))
    assert not io.calls  # only once


def test_day_wave_and_main_brightness_are_sent_again():
    c, io = _wander()
    run(c, D(12), D(12, 1))
    _restart(c, io, ["light.lamp", *SEGS])
    run(c, D(12, 2))
    for e in SEGS:
        assert _sent(io, e)[0][1]["brightness_pct"] == 100
    assert _sent(io, "light.lamp")[0][1]["brightness_pct"] == 100
    io.calls.clear()
    run(c, D(12, 3))
    assert not io.calls


def test_sunrise_segments_not_yet_due_go_off_again():
    c, io = _wander()
    run(c, D(8, 1))
    _restart(c, io, ["light.lamp", *SEGS])
    run(c, D(8, 1))
    assert _sent(io, "light.seg1")[0][0] == "turn_on"
    assert _sent(io, "light.seg4")[0][0] == "turn_off"


def test_single_lamp_gets_its_day_colour_again():
    c, io = _ctl()
    run(c, D(12), D(12, 1))
    io.calls.clear()
    c.note_returned("light.lamp")  # back with the right brightness, but another colour
    run(c, D(12, 2))
    assert "color_temp_kelvin" in _sent(io, "light.lamp")[0][1]


@pytest.mark.parametrize("old, new, returned", [
    ("unavailable", "on", True), ("unavailable", "off", True), (None, "on", True),
    ("on", "unavailable", False), ("off", "on", False), ("on", "on", False),
])
def test_runtime_reports_a_return(old, new, returned):
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    entry = types.SimpleNamespace(entry_id="e1", title="P", data={
        "name": "P", "modules": ["light"], "light": {"stage": "2", "entity": "light.lamp"}, "notifications": {}})
    rt = rt_mod.TankRuntime(hass, entry)
    asyncio.run(rt.async_start())
    hass.async_create_task = lambda coro: coro.close()
    seen = []
    rt.controller.note_returned = seen.append
    rt._state_changed(types.SimpleNamespace(
        data={"entity_id": "light.lamp", "old_state": State(old) if old else None, "new_state": State(new)},
        context=types.SimpleNamespace(id="x")))
    assert seen == (["light.lamp"] if returned else [])
