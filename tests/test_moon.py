"""Moonlight: a separate lamp or the main lamp, in its own times, only while the day light is off."""
import asyncio
from datetime import datetime

from tests._load import load
from tests.test_controller import FakeIo

ctl = load("controller")
D = lambda h, m=0: datetime(2026, 12, 14, h, m)


def _ctl(moon="light.moon", stage="3", wave=None, **extra):
    io = FakeIo()
    light = {"stage": stage, "entity": "light.lamp", "socket": "switch.sock", "on_time": "08:00:00", "off_time": "20:00:00",
             "ramp_min": 30, "moon_entity": moon, "moon_on_time": "20:30:00", "moon_off_time": "23:00:00",
             "moon_brightness_pct": 5, "moon_rgb": [40, 60, 255], **extra}
    if wave:
        light["wave_lights"] = wave
    data = {"name": "P", "modules": ["light", "sensors"], "light": light, "sensors": {"air_temp_sensor": "sensor.air"},
            "notifications": {}}
    c = ctl.TankController(data, io, "P", "de")
    c.set_enabled(True)
    for e in ("light.lamp", "switch.sock", "light.moon"):
        io.set(e, "off")
    io.set("light.moon", "off", supported_color_modes=["rgb"])
    io.set("sensor.air", "24")
    return c, io


def run(c, *ts):
    async def go():
        for t in ts:
            await c.tick(t)
    asyncio.run(go())


def test_separate_moon_lamp():
    c, io = _ctl()
    run(c, D(20, 15))
    assert io.get("light.moon").state == "off"
    run(c, D(20, 30))
    assert ("light", "turn_on", {"entity_id": "light.moon", "brightness_pct": 5, "rgb_color": [40, 60, 255]}) in io.calls
    run(c, D(23, 0))
    assert io.get("light.moon").state == "off"


def test_moon_window_during_daylight_does_nothing():
    c, io = _ctl(moon_on_time="12:00:00", moon_off_time="14:00:00")
    run(c, D(13))
    assert not [x for x in io.calls if x[2].get("entity_id") == "light.moon"]


def test_moon_on_main_lamp_keeps_socket_and_ends():
    c, io = _ctl(moon="light.lamp")
    io.set("switch.sock", "on")
    io.set("light.lamp", "on", brightness=255)
    run(c, D(20, 10))  # day light over, before the moon: off
    assert io.get("light.lamp").state == "off"
    run(c, D(20, 31))
    assert ("light", "turn_on", {"entity_id": "light.lamp", "brightness_pct": 5, "rgb_color": [40, 60, 255]}) in io.calls
    assert io.get("switch.sock").state == "on"
    n = len(io.calls)
    run(c, D(20, 40))
    assert len(io.calls) == n  # nothing sent again while it is right
    run(c, D(23, 1))
    assert io.get("light.lamp").state == "off"


def test_moon_off_with_overheat_and_hand_off():
    c, io = _ctl()
    run(c, D(20, 35))
    assert io.get("light.moon").state == "on"
    io.set("sensor.air", "40")
    c.light_cfg["overheat_above"] = 30
    run(c, D(20, 36), D(20, 45))
    assert io.get("light.moon").state == "off"
    c2, io2 = _ctl(moon="light.lamp")
    c2.light_manual = "off"  # light off by hand
    run(c2, D(21))
    assert not [x for x in io2.calls if x[1] == "turn_on" and x[2].get("entity_id") == "light.lamp"]


def test_control_off_only_records():
    c, io = _ctl()
    c.set_enabled(False)
    run(c, D(21))
    assert io.get("light.moon").state == "off" and any("light.moon" in e["text"] for e in c.preview)


def test_setup_refuses_moon_on_wave_or_switch_lamp():
    from tests.test_flow_chain import _load_flow
    mod = _load_flow()
    f = mod.AquaterraPilotConfigFlow()
    f._data = {"name": "T", "modules": ["light"]}
    f._light = {"stage": "3"}
    r = asyncio.run(f.async_step_light_setup({"entity": "light.l", "wave_lights": ["light.s1"], "moon_entity": "light.s1"}))
    assert r["errors"] == {"moon_entity": "moon_conflict"}
    r = asyncio.run(f.async_step_light_setup({"entity": "light.l", "wave_lights": ["light.s1"], "moon_entity": "light.l"}))
    assert r["errors"] == {"moon_entity": "moon_conflict"}
    f._light = {"stage": "1"}
    r = asyncio.run(f.async_step_light_setup({"entity": "switch.l", "moon_entity": "switch.l"}))
    assert r["errors"] == {"moon_entity": "moon_conflict"}
