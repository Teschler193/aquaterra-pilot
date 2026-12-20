"""Water level and top-up: simulated with a fake Home Assistant, because it is not tested on real hardware yet.

Covers: normal fills, the per-fill and per-day limits, a level that does not rise, overflow, leak, a missing or
nonsense level sensor, a restart in the middle of a fill, hand switching and Control off."""
import asyncio
from datetime import datetime, timedelta

from tests._load import load
from tests.test_controller import FakeIo

ctl = load("controller")
tl = load("topup_logic")
T0 = datetime(2026, 12, 14, 10, 0, 0)
S = lambda s: T0 + timedelta(seconds=s)


def _data(**tu):
    cfg = {"topup_level_sensor": "binary_sensor.float", "topup_low_state": "on", "topup_pump": "switch.topup",
           "topup_max_run_s": 60, "topup_max_day_s": 300, "topup_min_pause_min": 30,
           "topup_overflow_sensor": "binary_sensor.high", "topup_leak_sensors": ["binary_sensor.leak1", "binary_sensor.leak2"]}
    cfg.update(tu)
    return {"name": "Palu", "modules": ["topup"], "topup": cfg,
            "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}}


def _ctl(enabled=True, **tu):
    io = FakeIo()
    c = ctl.TankController(_data(**tu), io, "Palu", "de")
    c.set_enabled(enabled)
    io.set("switch.topup", "off")
    io.set("binary_sensor.float", "off")
    io.set("binary_sensor.high", "off")
    io.set("binary_sensor.leak1", "off")
    io.set("binary_sensor.leak2", "off")
    return c, io


def tick(c, *secs):
    async def go():
        for s in secs:
            await c.tick(S(s))
    asyncio.run(go())


def pump(io):
    return io.get("switch.topup").state


def test_normal_fill_waits_for_steady_low_then_stops_when_full():
    c, io = _ctl()
    tick(c, 0)
    io.set("binary_sensor.float", "on")  # low
    tick(c, 1, 30)
    assert pump(io) == "off"  # a wave: not yet 60 s low
    tick(c, 61)
    assert pump(io) == "on"
    assert c.wake_at == S(61 + 60)  # the runtime ticks exactly at the end of the allowed run
    io.set("binary_sensor.float", "off")  # full
    tick(c, 80)
    assert pump(io) == "off"
    assert not c.snapshot.alarms


def test_level_does_not_rise_locks_until_released():
    c, io = _ctl()
    io.set("binary_sensor.float", "on")
    tick(c, 0, 60)
    assert pump(io) == "on"
    tick(c, 119)
    assert pump(io) == "on"
    tick(c, 120)  # 60 s run, still low
    assert pump(io) == "off"
    assert "topup_no_rise" in c.snapshot.alarms
    assert any("stieg nicht" in m for _, _, m in io.sent)
    tick(c, 120 + 3600 * 5)  # hours later, still low: stays locked
    assert pump(io) == "off"
    assert c.export_state()["topup"]["lock"] == "no_rise"  # saved: survives a restart
    c.reset_topup()
    tick(c, 120 + 3600 * 5 + 1)  # still low since long ago: fills again at once
    assert pump(io) == "on"


def test_pause_between_fills_and_day_limit():
    c, io = _ctl(topup_max_day_s=100, topup_min_pause_min=10)
    io.set("binary_sensor.float", "on")
    tick(c, 0, 60)
    io.set("binary_sensor.float", "off")
    tick(c, 90)  # 30 s used
    io.set("binary_sensor.float", "on")
    tick(c, 200, 300)
    assert pump(io) == "off"  # pause of 10 min not over
    tick(c, 90 + 600)
    assert pump(io) == "on"
    io.set("binary_sensor.float", "off")
    tick(c, 750)  # 60 s more: 90 s used
    io.set("binary_sensor.float", "on")
    tick(c, 1400, 1460)
    assert pump(io) == "on" and c.wake_at == S(1470)  # only 10 s left today
    tick(c, 1470)
    assert pump(io) == "off" and "topup_day_limit" in c.snapshot.alarms
    tick(c, 4000)
    assert pump(io) == "off"
    # next day: a new budget
    tick(c, 86400)
    assert pump(io) == "on"


def test_overflow_and_leak_switch_off_at_once_and_lock():
    for sensor, alarm in (("binary_sensor.high", "topup_overflow"), ("binary_sensor.leak2", "leak")):
        c, io = _ctl()
        io.set("binary_sensor.float", "on")
        tick(c, 0, 60)
        assert pump(io) == "on"
        io.set(sensor, "on")
        tick(c, 61)
        assert pump(io) == "off" and alarm in c.snapshot.alarms
        io.set(sensor, "off")
        tick(c, 3600, 7200)
        assert pump(io) == "off" and "topup_locked" in c.snapshot.alarms  # only released by hand
        c.reset_topup()
        tick(c, 7201)
        assert pump(io) == "on"


def test_leak_alarm_names_the_sensor_and_works_without_pump():
    c, io = _ctl(topup_pump=None)
    io.set("binary_sensor.leak1", "on")
    tick(c, 0)
    assert "leak" in c.snapshot.alarms
    assert any("binary_sensor.leak1" in m for _, _, m in io.sent)
    assert not io.calls


def test_level_sensor_missing_or_nonsense_keeps_pump_off():
    for state in ("unavailable", "unknown", None, "kaputt"):
        c, io = _ctl()
        io.set("binary_sensor.float", "on")
        tick(c, 0, 60)
        assert pump(io) == "on"
        if state is None:
            del io.states["binary_sensor.float"]
        else:
            io.set("binary_sensor.float", state)
        tick(c, 61)
        assert pump(io) == "off", state
        tick(c, 61 + 15 * 60)
        assert "level_sensor_lost" in c.snapshot.alarms  # warning after the alarm delay


def test_numeric_level_sensor_with_hysteresis():
    c, io = _ctl(topup_level_sensor="sensor.level", topup_fill_below=20, topup_full_above=22, topup_max_run_s=300,
                 topup_max_day_s=600)
    io.set("sensor.level", "19.5")
    tick(c, 0, 60)
    assert pump(io) == "on"
    io.set("sensor.level", "21")  # above "fill below", not yet full: keeps going
    tick(c, 90)
    assert pump(io) == "on"
    io.set("sensor.level", "22.1")
    tick(c, 120)
    assert pump(io) == "off"
    assert tl.level_reading("5", True) == (None, None)  # a number without limits is never trusted


def test_float_switch_reversed():
    c, io = _ctl(topup_low_state="off")
    io.set("binary_sensor.float", "on")  # on = ok here
    tick(c, 0, 61)
    assert pump(io) == "off"
    io.set("binary_sensor.float", "off")
    tick(c, 62, 123)
    assert pump(io) == "on"


def test_restart_in_the_middle_of_a_fill():
    c, io = _ctl()
    io.set("binary_sensor.float", "on")
    tick(c, 0, 60)
    tick(c, 90)
    saved = c.export_state()
    assert saved["topup"]["on_since"]
    # Home Assistant restarts, the pump stays on
    c2 = ctl.TankController(_data(), io, "Palu", "de")
    c2.import_state(saved)
    c2.set_enabled(True)
    asyncio.run(c2.tick(S(100)))
    assert pump(io) == "on"
    asyncio.run(c2.tick(S(120)))
    assert pump(io) == "off" and "topup_no_rise" in c2.snapshot.alarms  # 60 s counted from the real start


def test_hand_switching_is_capped_too():
    c, io = _ctl()
    io.set("binary_sensor.float", "on")
    io.set("switch.topup", "on")  # switched on by hand
    tick(c, 0, 30)
    assert pump(io) == "on"
    tick(c, 60)
    assert pump(io) == "off"
    c, io = _ctl()
    io.set("binary_sensor.leak1", "on")
    io.set("switch.topup", "on")
    c.note_external("switch.topup", S(0))  # a hand override never beats a leak
    tick(c, 1)
    assert pump(io) == "off"


def test_control_off_only_records_and_never_locks():
    c, io = _ctl(enabled=False)
    io.set("binary_sensor.float", "on")
    tick(c, 0, 61, 200, 400)
    assert pump(io) == "off" and not [x for x in io.calls if x[2]["entity_id"] == "switch.topup"]
    assert any("switch.topup" in e["text"] for e in c.preview)
    assert c.topup.lock is None and c.topup.day_s == 0
    io.set("binary_sensor.leak1", "on")
    tick(c, 500)
    assert "leak" in c.snapshot.alarms and c.topup.lock is None  # warns, but Control off decides nothing


def test_unreachable_pump_does_nothing_and_is_reported():
    c, io = _ctl()
    io.set("binary_sensor.float", "on")
    io.set("switch.topup", "unavailable")
    tick(c, 0, 61, 61 + 15 * 60)
    assert not [x for x in io.calls if x[1] == "turn_on"]
    assert any(a.startswith("device_unavailable:switch.topup") for a in c.snapshot.alarms)


def test_old_setups_without_topup_unchanged():
    io = FakeIo()
    c = ctl.TankController({"name": "P", "modules": ["light"], "notifications": {}}, io, "P", "de")
    assert c.topup is None and c.export_state()["topup"] is None
    asyncio.run(c.tick(T0))
    assert c.wake_at is None


def test_runtime_ticks_exactly_at_the_end_of_a_fill():
    import importlib
    import types
    from tests.test_glue import Hass, State, _setup
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    later = []
    rt_mod.async_call_later = lambda h, d, cb: later.append((d, cb)) or (lambda: later.append("cancelled"))
    hass = Hass()
    hass._states.update({"binary_sensor.float": State("on"), "switch.topup": State("off"),
                         "binary_sensor.high": State("off"), "binary_sensor.leak1": State("off"),
                         "binary_sensor.leak2": State("off")})
    entry = types.SimpleNamespace(entry_id="et", title="Palu", data=_data())
    rt = rt_mod.TankRuntime(hass, entry)
    rt.controller.set_enabled(True)
    asyncio.run(rt.async_start())
    # low for less than a minute: an extra tick is planned when the minute is over
    assert any(isinstance(x, tuple) and 0 < x[0] <= 61 for x in later)
    hass._states["switch.topup"] = State("on")
    later.clear()
    asyncio.run(rt.tick())
    assert any(isinstance(x, tuple) and 59 <= x[0] <= 61 for x in later)  # the end of the fill, exactly
    asyncio.run(rt.async_reset_topup())  # the button works without a lock too


def test_setup_form_checks_limits():
    from tests.test_flow_chain import _load_flow
    mod = _load_flow()
    f = mod.AquaterraPilotConfigFlow()
    f._data = {"name": "T", "modules": ["topup"]}
    r = asyncio.run(f.async_step_topup({"topup_level_sensor": "sensor.level", "topup_fill_below": 0,
                                        "topup_max_run_s": 60, "topup_max_day_s": 300}))
    assert r["errors"] == {"topup_fill_below": "level_limits"}
    r = asyncio.run(f.async_step_topup({"topup_level_sensor": "binary_sensor.f", "topup_max_run_s": 60,
                                        "topup_max_day_s": 30}))
    assert r["errors"] == {"topup_max_day_s": "day_below_run"}
    import types as _t
    f.hass = _t.SimpleNamespace(config=_t.SimpleNamespace(language="de"))
    f._data["notifications"] = {}
    r = asyncio.run(f.async_step_topup({"topup_level_sensor": "binary_sensor.f", "topup_max_run_s": 60,
                                        "topup_max_day_s": 300}))
    assert r["type"] == "menu" and f._data["topup"]["topup_level_sensor"] == "binary_sensor.f"
    assert "Wasserstand" in mod.build_summary(f._data, "de")
