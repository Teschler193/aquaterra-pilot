"""0.3.9: light wave over several lamps or segments."""
import copy
from datetime import timedelta

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")
ll = load("light_logic")

SEGS = [f"light.seg{i}" for i in range(8)]


def test_wave_levels_timing():
    # 60 minutes, 8 segments: first segment starts red at once, the last one is day exactly at the end
    lv = ll.wave_levels("sunrise", 0.0, 3600, 8)
    assert lv[0][0] == ll.WAVE_RED and all(l == ll.WAVE_OFF for l, _ in lv[1:])
    assert round(lv[0][1]) == round(1200 * 4 / 11)
    end = ll.wave_levels("sunrise", 0.9999, 3600, 8)
    assert all(l == ll.WAVE_DAY for l, _ in end)
    mid = ll.wave_levels("sunrise", 0.5, 3600, 8)
    assert {l for l, _ in mid} <= {ll.WAVE_RED, ll.WAVE_WARM}
    down = ll.wave_levels("sunset", 0.0, 3600, 8)
    assert down[0][0] == ll.WAVE_WARM and all(l == ll.WAVE_DAY for l, _ in down[1:])


def make(stage="4", master=True, n=8):
    c = copy.deepcopy(FULL)
    c["modules"] = ["light"]
    c["light"].update({"stage": stage, "entity": "light.main" if master else SEGS[0], "wave_lights": SEGS[:n]})
    io = FakeIo()
    t = ctl.TankController(c, io, "Palu", "de")
    t.set_enabled(True)
    io.set("switch.sock", "off")
    io.set("light.main", "off")
    for s in SEGS[:n]:
        io.set(s, "on", supported_color_modes=["rgbw"])  # WLED keeps the segments on while the master is off
    return t, io


def calls_for(io, eid):
    return [c for c in io.calls if c[2].get("entity_id") == eid]


def test_segmented_sunrise_day_sunset():
    t, io = make()
    run(t, D(8, 0), D(8, 0) + timedelta(seconds=30))
    assert io.states["switch.sock"].is_on and io.states["light.main"].is_on
    first = calls_for(io, "light.seg0")[-1]
    assert first[2]["rgb_color"] == [255, 40, 0] and first[2]["brightness_pct"] == 2 and first[2]["transition"] == 0  # it was bright behind the main light
    assert not io.states["light.seg7"].is_on  # not its turn yet: switched off
    run(t, *[D(8) + timedelta(minutes=m) for m in range(1, 61)])
    for s in SEGS:
        last = calls_for(io, s)[-1][2]
        assert "rgbw_color" not in last or last["rgbw_color"] != [255, 120, 20, 60]
        assert last["brightness_pct"] == 100  # day
    n = len(io.calls)
    run(t, D(12), D(12, 1))
    assert len(io.calls) == n  # nothing to do during the day
    run(t, D(15, 0), D(15, 0) + timedelta(seconds=30))
    warm = calls_for(io, "light.seg7")[-1][2]
    assert (warm.get("rgbw_color") or warm.get("rgb_color"))[:3] == [255, 120, 20]  # sunset starts on the right
    assert calls_for(io, "light.seg0")[-1][2]["brightness_pct"] == 100  # the left end is still day
    run(t, *[D(15) + timedelta(minutes=m) for m in range(1, 61)], D(16, 1), D(16, 2))
    assert not io.states["light.main"].is_on


def test_wave_without_master_several_lamps():
    t, io = make(stage="2", master=False, n=3)
    for s in SEGS[:3]:
        io.set(s, "off")
    run(t, D(8, 0), D(8, 1))
    assert io.states["light.seg0"].is_on and not io.states["light.seg2"].is_on
    run(t, *[D(8) + timedelta(minutes=m) for m in range(2, 61)])
    assert all(io.states[s].is_on for s in SEGS[:3])
    assert "rgb_color" not in calls_for(io, "light.seg2")[-1][2]  # dimmable only: no colours
    run(t, *[D(15) + timedelta(minutes=m) for m in range(0, 61)], D(16, 1), D(16, 2))
    assert not any(io.states[s].is_on for s in SEGS[:3])
    assert io.states["switch.sock"].is_on  # never switched off


def test_switch_wave_stage_1():
    t, io = make(stage="1", master=False, n=4)
    for s in SEGS[:4]:
        io.set(s, "off")
    run(t, D(7, 59))
    assert not any(io.states[s].is_on for s in SEGS[:4])
    run(t, D(8, 1))
    assert io.states["light.seg0"].is_on and not io.states["light.seg3"].is_on
    run(t, D(8, 46))
    assert all(io.states[s].is_on for s in SEGS[:4])
    run(t, D(15, 16))
    assert not io.states["light.seg3"].is_on and io.states["light.seg0"].is_on  # sunset runs back from the right


def test_toggle_with_wave_and_restart_mid_sunrise():
    t, io = make()
    run(t, D(8, 30), D(8, 31))  # start in the middle: segments jump to their place
    lv = {c[2]["entity_id"]: c[2] for c in io.calls if c[2]["entity_id"].startswith("light.seg")}
    assert len(lv) == 8
    t.toggle_light()
    run(t, D(8, 32))
    assert not io.states["light.main"].is_on
    t.toggle_light()  # back to the schedule: every segment is sent again
    n = len(io.calls)
    run(t, D(8, 33), D(8, 34))
    assert io.states["light.main"].is_on
    assert len({c[2]["entity_id"] for c in io.calls[n:] if c[2]["entity_id"].startswith("light.seg")}) == 8
