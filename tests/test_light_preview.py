"""Light preview in time-lapse: the whole day on the real lamps in a minute, then back."""
import asyncio
import importlib
import types
from datetime import datetime, timedelta

from tests._load import load
from tests.test_controller import FakeIo

ctl = load("controller")
T0 = datetime(2026, 12, 14, 22, 0, 0)  # night: the schedule wants the light off
S = lambda s: T0 + timedelta(seconds=s)


def _ctl(stage="2", wave=None, enabled=True):
    io = FakeIo()
    light = {"stage": stage, "entity": "light.lamp", "socket": "switch.sock", "on_time": "08:00:00",
             "off_time": "20:00:00", "ramp_min": 60}
    if wave:
        light["wave_lights"] = wave
    c = ctl.TankController({"name": "P", "modules": ["light"], "light": light, "notifications": {}}, io, "P", "de")
    c.set_enabled(enabled)
    io.set("light.lamp", "off")
    io.set("switch.sock", "off")
    for w in wave or []:
        io.set(w, "off")
    return c, io


def run(c, secs):
    async def go():
        for s in secs:
            await c.tick(S(s))
    asyncio.run(go())


def test_plays_the_day_and_returns_to_schedule():
    c, io = _ctl()
    run(c, [0])
    assert c.start_light_preview(S(0), 60)
    seen = []
    for s in range(0, 62):
        run(c, [s])
        seen.append(c.snapshot.light_phase)
        if s < 60:
            assert c.wake_at == S(s + 1)  # a new value every second
    assert ["off", "sunrise", "day", "sunset", "off"] == [p for i, p in enumerate(seen) if i == 0 or seen[i - 1] != p][:5]
    on_calls = [x for x in io.calls if x[0] == "light" and x[1] == "turn_on"]
    assert on_calls and all(x[2].get("transition", 1) <= 24 for x in on_calls)  # short fades, not 30 s
    assert max(x[2]["brightness_pct"] for x in on_calls) == 100
    assert ("homeassistant", "turn_on", {"entity_id": "switch.sock"}) in io.calls
    # over: back to the schedule (night = off), no more extra ticks
    assert c._lp is None and c.preview_ended
    assert io.get("light.lamp").state == "off"
    assert c.light_ctl.tick_transition_s is None


def test_runs_while_control_off_but_only_the_lamps():
    c, io = _ctl(enabled=False)
    c.start_light_preview(S(0), 20)
    run(c, range(0, 12))
    assert any(x[0] == "light" for x in io.calls)  # asked for by hand: the lamps really change


def test_wave_lamps_take_part():
    c, io = _ctl(stage="3", wave=["light.seg1", "light.seg2", "light.seg3"])
    c.start_light_preview(S(0), 60)
    run(c, range(0, 30))
    for seg in ("light.seg1", "light.seg2", "light.seg3"):
        assert any(x[2].get("entity_id") == seg and x[1] == "turn_on" for x in io.calls), seg


def test_stopped_by_resume_toggle_overheat_and_control():
    c, io = _ctl()
    c.start_light_preview(S(0), 60)
    run(c, [0, 5])
    c.stop_light_preview()
    assert c._lp is None
    c.start_light_preview(S(10), 60)
    c.toggle_light()
    assert c._lp is None
    c.start_light_preview(S(20), 60)
    c.set_enabled(False)
    assert c._lp is None
    # limits
    c.start_light_preview(S(30), 5)
    assert c._lp["seconds"] == 20
    c.start_light_preview(S(30), 9999)
    assert c._lp["seconds"] == 600


def test_not_during_overheat():
    io = FakeIo()
    light = {"stage": "2", "entity": "light.lamp", "on_time": "08:00:00", "off_time": "20:00:00", "overheat_above": 30}
    c = ctl.TankController({"name": "P", "modules": ["light", "sensors"], "light": light,
                            "sensors": {"air_temp_sensor": "sensor.air"}, "notifications": {}}, io, "P", "de")
    c.set_enabled(True)
    io.set("light.lamp", "off")
    io.set("sensor.air", "35")
    run(c, [0, 60 * 6])  # hot for more than the overheat delay
    assert c.snapshot.overheat
    assert not c.start_light_preview(S(400), 60)


def test_runtime_restores_lamps_after_preview_with_control_off():
    from tests.test_glue import Hass, State, _setup
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    hass._states.update({"light.lamp": State("on", {"brightness": 128}), "switch.sock": State("on")})
    entry = types.SimpleNamespace(entry_id="lp", title="P", data={
        "name": "P", "modules": ["light"], "notifications": {},
        "light": {"stage": "2", "entity": "light.lamp", "socket": "switch.sock", "on_time": "08:00:00", "off_time": "20:00:00"}})
    rt = rt_mod.TankRuntime(hass, entry)
    asyncio.run(rt.async_start())
    assert asyncio.run(rt.async_light_preview(30))
    assert ("scene", "create", {"scene_id": "aquaterra_pilot_preview_lp", "snapshot_entities": ["light.lamp", "switch.sock"]}) in hass.calls
    rt.controller.stop_light_preview()
    asyncio.run(rt.tick())
    assert ("scene", "turn_on", {"entity_id": "scene.aquaterra_pilot_preview_lp"}) in hass.calls


def test_runtime_refuses_preview_when_snapshot_fails():
    from tests.test_glue import Hass, State, _setup
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()

    async def broken(domain, service, data, blocking=False, context=None):
        hass.calls.append((domain, service, dict(data)))
        if domain == "scene":
            raise RuntimeError("no scene integration")

    hass.services.async_call = broken
    entry = types.SimpleNamespace(entry_id="lp2", title="P", data={
        "name": "P", "modules": ["light"], "notifications": {},
        "light": {"stage": "2", "entity": "light.lamp", "on_time": "08:00:00", "off_time": "20:00:00"}})
    rt = rt_mod.TankRuntime(hass, entry)
    asyncio.run(rt.async_start())
    assert not asyncio.run(rt.async_light_preview(30))
    assert rt.controller._lp is None


# ---------------------------------------------------------------- the moon at the end of the preview (0.4.1)
SEG = ["light.s1", "light.s2", "light.s3", "light.s4"]


def _moon_ctl(**light):
    c, io = _ctl(stage="3", wave=list(SEG))
    c.light_cfg.update({"moon_wander": True, "moon_brightness_pct": 5, "moon_rgb": [40, 60, 255], **light})
    c.__init__(c.data, io, "P", "de")  # rebuild with the moon settings
    c.set_enabled(True)
    return c, io


def test_preview_ends_with_the_moon_wandering_over_the_wave():
    c, io = _moon_ctl()
    run(c, [0])
    c.start_light_preview(S(0), 100)
    lit_at = {}
    for s in range(0, 102):
        run(c, [s])
        on = [e for e in SEG if io.get(e).state == "on"]
        lit_at[s] = on
    # in the moon part (85 % to 99.5 %) exactly one segment, moving from the first to the last
    moon = [lit_at[s] for s in range(86, 99)]
    assert all(len(x) == 1 for x in moon)
    assert moon[0] == ["light.s1"] and moon[-1] == ["light.s4"]
    assert ("light", "turn_on", {"entity_id": "light.s1", "brightness_pct": 5, "transition": 1, "rgb_color": [40, 60, 255]}) in io.calls
    # over: night without moon window -> the WLED master goes dark again, normal fades back
    assert c._lp is None and io.get("light.lamp").state == "off" and c.light_ctl.moon_fade_s == 20


def test_preview_without_moonlight_is_unchanged():
    c, io = _moon_ctl(moon_mode="off")
    assert not c._preview_has_moon()
    c2, _ = _ctl()
    assert not c2._preview_has_moon()


def test_preview_lights_a_separate_moon_lamp():
    c, io = _ctl(stage="3")
    c.light_cfg.update({"moon_entity": "light.moon", "moon_brightness_pct": 5})
    c.__init__(c.data, io, "P", "de")
    c.set_enabled(True)
    io.set("light.moon", "off", supported_color_modes=["rgb"])
    c.start_light_preview(S(0), 100)
    run(c, [90])
    assert io.get("light.moon").state == "on"
    run(c, [101])
    assert io.get("light.moon").state == "off"
