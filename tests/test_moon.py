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
    io.set("switch.sock", "on")  # the socket of the light always stays on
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
    assert ("light", "turn_on", {"entity_id": "light.moon", "brightness_pct": 5, "transition": 20, "rgb_color": [40, 60, 255]}) in io.calls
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
    assert ("light", "turn_on", {"entity_id": "light.lamp", "brightness_pct": 5, "transition": 20, "rgb_color": [40, 60, 255]}) in io.calls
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


# ---------------------------------------------------------------- moon modes (0.4.0b2)
from datetime import timedelta, timezone

ml = load("moon_logic")
BERLIN = (52.5, 13.4)
U = lambda *a: datetime(*a, tzinfo=timezone.utc)


def test_moon_phase_follows_the_calendar():
    # December 2026: new moon on the 9th, full moon on the 24th
    assert ml.moon_fraction(U(2026, 12, 9, 12)) < 0.03
    assert ml.moon_fraction(U(2026, 12, 24, 1)) > 0.97
    assert 0.3 < ml.moon_fraction(U(2026, 12, 17, 0)) < 0.7


def test_moon_altitude_full_moon_high_at_midnight_low_at_noon():
    assert ml.moon_altitude(U(2026, 12, 24, 0), *BERLIN) > 50  # winter full moon stands high
    assert ml.moon_altitude(U(2026, 12, 24, 12), *BERLIN) < 0


def test_real_moon_brightness():
    assert ml.real_moon(U(2026, 12, 24, 0), *BERLIN, 10) == 10   # full moon, up
    assert ml.real_moon(U(2026, 12, 24, 12), *BERLIN, 10) == 0   # below the horizon
    assert ml.real_moon(U(2026, 12, 9, 12), *BERLIN, 10) == 0    # new moon
    # waxing half moon in the evening: dimmer, but on
    lvl = ml.real_moon(U(2026, 12, 17, 18), *BERLIN, 10)
    assert 1 <= lvl < 10


def _real(moon="light.moon", **extra):
    c, io = _ctl(moon=moon, moon_mode="real", **extra)
    c.location = BERLIN
    return c, io


def test_real_mode_follows_the_real_moon():
    c, io = _real()
    # 24 Dec 2026, full moon; tests run in UTC; light off from 20:00
    run(c, datetime(2026, 12, 24, 23, 0))
    assert ("light", "turn_on", {"entity_id": "light.moon", "brightness_pct": 5, "transition": 20, "rgb_color": [40, 60, 255]}) in io.calls
    # next noon the moon is down (and it is day anyway); at 07:59 before sunrise it is still up
    run(c, datetime(2026, 12, 25, 7, 59))
    assert io.get("light.moon").state == "on"


def test_real_mode_new_moon_stays_dark_and_without_location():
    c, io = _real()
    run(c, datetime(2026, 12, 9, 23, 0))
    assert io.get("light.moon").state == "off"
    c2, io2 = _ctl(moon_mode="real")  # no home location known
    run(c2, datetime(2026, 12, 24, 23, 0))
    assert io2.get("light.moon").state == "off"


def test_real_mode_thinner_moon_is_dimmer_and_adjusts():
    c, io = _real(moon_brightness_pct=20)
    run(c, datetime(2026, 12, 17, 21, 0))  # half moon, still up in the evening
    on = [x for x in io.calls if x[1] == "turn_on" and x[2]["entity_id"] == "light.moon"]
    assert on and 1 <= on[-1][2]["brightness_pct"] < 20
    n = len(io.calls)
    run(c, datetime(2026, 12, 17, 21, 1))
    assert len(io.calls) == n  # nothing sent again while it fits


def test_mode_off_keeps_the_lamp_dark():
    c, io = _ctl(moon_mode="off")
    run(c, D(21))
    assert io.get("light.moon").state == "off"
    assert not [x for x in io.calls if x[2].get("entity_id") == "light.moon"]


def test_moon_fades_out():
    c, io = _ctl()
    run(c, D(20, 35), D(23, 1))
    assert ("light", "turn_off", {"entity_id": "light.moon", "transition": 20}) in io.calls
    c2, io2 = _ctl(moon="light.lamp")
    run(c2, D(20, 35), D(23, 1))
    assert ("light", "turn_off", {"entity_id": "light.lamp", "transition": 20}) in io2.calls


def test_moon_switch_lamp_just_switches():
    c, io = _ctl(moon="switch.moon")
    io.set("switch.moon", "off")
    run(c, D(20, 35))
    assert io.get("switch.moon").state == "on"
    run(c, D(23, 1))
    assert io.get("switch.moon").state == "off"


# ---------------------------------------------------------------- wandering moon over the wave segments
SEGS = ["light.seg1", "light.seg2", "light.seg3", "light.seg4"]


def _wander(mode="schedule", main="light.lamp", wave=SEGS, **extra):
    c, io = _ctl(moon=None, wave=list(wave), moon_wander=True, moon_mode=mode, **extra)
    if main != "light.lamp":
        c.light_ctl.light = main
    for e in wave:
        io.set(e, "off", supported_color_modes=["rgb"])
    c.location = BERLIN
    return c, io


def _lit(io, ents=SEGS):
    return [e for e in ents if io.get(e).state == "on"]


def test_wandering_moon_moves_segment_by_segment_through_own_times():
    c, io = _wander()  # own times 20:30-23:00 = 150 min, 4 segments
    run(c, D(20, 35))
    assert _lit(io) == ["light.seg1"]
    assert io.get("light.lamp").state == "on"  # the WLED master must be on for a segment to shine
    assert ("light", "turn_on", {"entity_id": "light.seg1", "brightness_pct": 5, "transition": 20, "rgb_color": [40, 60, 255]}) in io.calls
    run(c, D(21, 20))
    assert _lit(io) == ["light.seg2"]
    run(c, D(22, 55))
    assert _lit(io) == ["light.seg4"]
    n = len(io.calls)
    run(c, D(22, 56))
    assert len(io.calls) == n  # nothing sent again while it is right
    run(c, D(23, 1))
    assert ("light", "turn_off", {"entity_id": "light.lamp", "transition": 20}) in io.calls


def test_wandering_moon_real_moon_from_first_to_last_segment():
    c, io = _wander(mode="real")
    run(c, datetime(2026, 12, 24, 21, 0))  # full moon, rose about 15:30 UTC
    first = _lit(io)
    run(c, datetime(2026, 12, 25, 7, 0))   # shortly before it sets
    last = _lit(io)
    assert len(first) == 1 and len(last) == 1
    assert SEGS.index(first[0]) < SEGS.index(last[0]) == 3


def test_wandering_moon_needs_the_wave_and_stays_off_otherwise():
    c, io = _wander(mode="off")
    run(c, D(21))
    assert _lit(io) == [] and io.get("light.lamp").state == "off"
    c2, io2 = _ctl(moon=None, moon_wander=True)  # no wave: nothing to wander over
    run(c2, D(21))
    assert io2.get("light.lamp").state == "off"


def test_wandering_moon_off_by_hand_and_overheat():
    c, io = _wander()
    c.light_manual = "off"
    run(c, D(21))
    assert _lit(io) == []
    c2, io2 = _wander()
    run(c2, D(20, 35))
    assert _lit(io2) == ["light.seg1"]
    io2.set("sensor.air", "40")
    c2.light_cfg["overheat_above"] = 30
    run(c2, D(20, 36), D(20, 45))
    assert io2.get("light.lamp").state == "off"


def test_wandering_moon_with_lamps_without_master():
    lamps = ["light.lamp", "light.l2", "light.l3"]
    c, io = _wander(wave=lamps)
    run(c, D(22, 50))
    assert _lit(io, lamps) == ["light.l3"]


def test_sunrise_after_the_moon_sends_the_wave_again():
    c, io = _wander(off_time="20:00:00", on_time="08:00:00")
    c.light_cfg["moon_off_time"] = "07:00:00"
    run(c, D(20, 35))
    assert _lit(io)
    run(c, datetime(2026, 12, 15, 8, 5), datetime(2026, 12, 15, 8, 20))
    # the sunrise wave drives the segments again (not stuck at the moon level)
    ons = [x for x in io.calls if x[1] == "turn_on" and x[2]["entity_id"] in SEGS and x[2].get("brightness_pct") != 5]
    assert ons


def test_setup_wandering_needs_a_wave():
    from tests.test_flow_chain import _load_flow
    mod = _load_flow()
    f = mod.AquaterraPilotConfigFlow()
    f._data = {"name": "T", "modules": ["light"]}
    f._light = {"stage": "3"}
    r = asyncio.run(f.async_step_light_setup({"entity": "light.l", "moon_wander": True}))
    assert r["errors"] == {"moon_wander": "moon_wander_no_wave"}
    import types
    f.hass = types.SimpleNamespace(config=types.SimpleNamespace(language="de"),
                                   services=types.SimpleNamespace(async_services=lambda: {"notify": {}}))
    f._light = {"stage": "3"}
    r = asyncio.run(f.async_step_light_setup({"entity": "light.l", "wave_lights": ["light.s1", "light.s2"], "moon_wander": True}))
    assert not r.get("errors")
    assert f._data["light"]["moon_wander"] is True
