"""0.4.5: the light's socket is never switched off, and no full light in the dark when a lamp gets power."""
import asyncio
import importlib
import types
from datetime import datetime, timedelta

import pytest

from tests._load import load
from tests.test_glue import Hass, State, _setup
from tests.test_moon import SEGS, D, _ctl, _wander, run

lcm = load("light_control")
SOCK = "switch.sock"
OLD = {"socket_lead_min": 1, "socket_lag_min": 1, "controller_restart_min": 5}


def _sent(io, eid):
    return [(s, d) for _, s, d in io.calls if d.get("entity_id") == eid]


def _day(step=5):
    start = datetime(2026, 12, 14, 7, 0)
    return [start + timedelta(minutes=step * i) for i in range(int(26 * 60 / step))]


@pytest.mark.parametrize("build", [
    lambda: _ctl(**OLD), lambda: _ctl(moon="light.lamp", **OLD), lambda: _ctl(moon=None, stage="2", **OLD),
    lambda: _wander(**OLD), lambda: _wander(mode="off", **OLD),
    lambda: _wander(wave=["light.lamp", "light.l2"], **OLD),
])
@pytest.mark.parametrize("lamp_gone", [False, True])
@pytest.mark.parametrize("manual", [None, "off"])
def test_socket_is_never_switched_off(build, lamp_gone, manual):
    c, io = build()
    if lamp_gone:  # also not to restart a lamp that does not answer
        io.set("light.lamp", "unavailable")
    c.light_manual = manual
    run(c, *_day())
    assert not [x for x in _sent(io, SOCK) if x[0] == "turn_off"]


def test_lamp_that_does_not_answer_is_reported():
    c, io = _ctl(moon=None, **OLD)
    io.set("light.lamp", "unavailable")
    run(c, *[D(12, m) for m in range(0, 25)])
    assert "device_unavailable:light.lamp" in c.snapshot.alarms and not _sent(io, SOCK)


def test_overheat_leaves_the_socket_on():
    c, io = _wander(overheat_above=30)
    run(c, D(12))
    io.set("sensor.air", "40")
    run(c, D(12, 1), D(12, 5))
    assert io.get("light.lamp").state == "off" and io.get(SOCK).state == "on"


@pytest.mark.parametrize("build", [lambda: _wander(), lambda: _ctl(moon="light.lamp")])
def test_socket_that_is_off_stays_off_in_the_dark_and_comes_on_with_the_light(build):
    c, io = build()
    io.set(SOCK, "off")
    for e in ("light.lamp", *SEGS):
        io.set(e, "unavailable")
    run(c, D(20, 15), D(20, 35), D(22), D(23, 30))
    assert not io.calls
    run(c, datetime(2026, 12, 15, 8, 0))
    assert _sent(io, SOCK) == [("turn_on", {"entity_id": SOCK})]


def _booted(io, segs=SEGS, main="off"):
    """The controller got power: main light off (or on), every segment at its own full brightness."""
    io.set("light.lamp", main, brightness=255, supported_color_modes=["brightness"])
    for e in segs:
        io.set(e, "on", brightness=255, supported_color_modes=["rgb"])


def _bright(io, limit=20):
    """Segments that can be seen and are brighter than `limit` (0 to 255)."""
    if io.get("light.lamp").state != "on":
        return []
    return [e for e in SEGS if (o := io.get(e)).state == "on" and o.attrs.get("brightness", 255) > limit]


def _watch(io):
    """After every command: which segments shine brightly? And no slow fade down from full brightness."""
    seen, call = [], io.call

    async def watched(domain, service, data):
        was = io.get(data["entity_id"])
        if data["entity_id"] in SEGS and was.state == "on" and was.attrs.get("brightness", 255) > 20:
            assert data.get("transition") == 0
        await call(domain, service, data)
        seen.append(_bright(io))
    io.call = watched
    return seen


def test_moon_after_power_on_is_never_bright():
    c, io = _wander()
    _booted(io)
    seen = _watch(io)
    run(c, D(20, 35))
    assert seen and not any(seen)
    assert io.calls[-1][2] == {"entity_id": "light.lamp", "brightness_pct": 100}  # the main light comes last
    assert [e for e in SEGS if io.get(e).state == "on"] == ["light.seg1"]


def test_moon_waits_for_segments_that_have_not_answered_yet():
    c, io = _wander()
    for e in SEGS:
        io.set(e, "unavailable")
    run(c, D(20, 35), D(20, 45))
    assert not io.calls  # the main light answers first: it stays off
    _booted(io)
    for e in SEGS:
        c.note_returned(e)
    seen = _watch(io)
    run(c, D(20, 46))
    assert not any(seen) and io.get("light.lamp").state == "on"


def test_controller_that_starts_bright_is_dimmed_without_a_fade():
    c, io = _wander()
    run(c, D(20, 35))
    _booted(io, main="on")
    for e in ("light.lamp", *SEGS):
        c.note_returned(e)
    _watch(io)
    run(c, D(20, 36))
    assert not _bright(io)
    # the next step of the moon fades softly again
    io.calls.clear()
    run(c, D(21, 20))
    assert all(d["transition"] == 20 for _, _, d in io.calls)


def test_main_lamp_and_own_moon_lamp_that_come_back_bright():
    for lamp in ("light.lamp", "light.moon"):
        c, io = _ctl(moon=lamp)
        run(c, D(20, 35))
        io.set(lamp, "on", brightness=255, supported_color_modes=["rgb"])
        c.note_returned(lamp)
        io.calls.clear()
        run(c, D(20, 36))
        assert _sent(io, lamp) == [("turn_on", {"entity_id": lamp, "brightness_pct": 5, "transition": 0, "rgb_color": [40, 60, 255]})]


def test_return_in_the_dark_ends_a_hand_pause_but_not_by_day():
    c, io = _wander()
    run(c, D(20, 35))
    c.light_ctl.paused = True
    c.note_returned("light.seg2")
    assert not c.light_ctl.paused
    run(c, datetime(2026, 12, 15, 12))
    c.light_ctl.paused = True
    c.note_returned("light.seg2")
    assert c.light_ctl.paused


def test_sunrise_waits_for_the_segments_but_not_forever():
    c, io = _wander()
    io.set("light.seg4", "unavailable")
    run(c, D(8, 1), D(8, 2))
    assert io.get("light.lamp").state == "off"
    run(c, D(8, 3))
    assert io.get("light.lamp").state == "on"  # one broken segment does not keep the tank dark


def test_runtime_looks_again_when_a_lamp_returns_during_a_tick():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    entry = types.SimpleNamespace(entry_id="e1", title="P", data={
        "name": "P", "modules": ["light"], "light": {"stage": "2", "entity": "light.lamp"}, "notifications": {}})
    rt = rt_mod.TankRuntime(hass, entry)
    asyncio.run(rt.async_start())
    hass.async_create_task = lambda coro: coro.close()
    ticks = []

    async def tick(now):
        ticks.append(now)
        if len(ticks) == 1:
            rt._state_changed(types.SimpleNamespace(
                data={"entity_id": "light.lamp", "old_state": State("unavailable"), "new_state": State("on")},
                context=types.SimpleNamespace(id="x")))
    rt.controller.tick = tick
    asyncio.run(rt.tick())
    assert len(ticks) == 2
    assert rt.io.recently_commanded("light.lamp", 60)  # its start-up reports are not taken for a hand


def test_setup_drops_the_old_socket_times():
    from tests.test_flow_chain import _load_flow
    mod = _load_flow()
    f = mod.AquaterraPilotConfigFlow()
    f._data = {"name": "T", "modules": ["light"]}
    f._light = {"stage": "2", "socket": SOCK, **OLD}
    f.hass = types.SimpleNamespace(config=types.SimpleNamespace(language="de"),
                                   services=types.SimpleNamespace(async_services=lambda: {"notify": {}}))
    asyncio.run(f.async_step_light_setup({"entity": "light.l", "socket": SOCK}))
    assert f._data["light"] == {"stage": "2", "entity": "light.l", "socket": SOCK}
