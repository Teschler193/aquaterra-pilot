"""CO2 valve with the light period: simulated, not tested on a real CO2 system yet."""
import asyncio
from datetime import datetime, time

from tests._load import load
from tests.test_controller import FakeIo

ctl = load("controller")
cl = load("co2_logic")
D = lambda h, m=0: datetime(2026, 12, 14, h, m)


def test_window():
    on, off = time(10), time(20)
    assert not cl.in_window(D(8, 59), on, off, 60, 60)
    assert cl.in_window(D(9, 0), on, off, 60, 60)
    assert cl.in_window(D(18, 59), on, off, 60, 60)
    assert not cl.in_window(D(19, 0), on, off, 60, 60)
    assert not cl.in_window(D(23), on, off, 60, 60) and not cl.in_window(D(3), on, off, 60, 60)
    # early off longer than the light period: never open (not "open all night")
    assert not any(cl.in_window(D(h), time(10), time(11), 0, 120) for h in range(24))
    # light across midnight
    assert cl.in_window(D(23, 30), time(22), time(2), 0, 30) and not cl.in_window(D(1, 45), time(22), time(2), 0, 30)


def test_ph_values():
    assert cl.ph_value("6.8", True) == 6.8
    for bad in ("unknown", "x", "0", "14", None):
        assert cl.ph_value(bad, True) is None
    assert cl.ph_value("6.8", False) is None


def _ctl(light=True, **co):
    io = FakeIo()
    cfg = {"co2_valve": "switch.co2", "co2_lead_min": 60, "co2_early_off_min": 60, **co}
    data = {"name": "A", "modules": ["co2"] + (["light"] if light else []), "co2": cfg,
            "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}}
    if light:
        data["light"] = {"stage": "1", "entity": "switch.lamp", "on_time": "10:00:00", "off_time": "20:00:00"}
    c = ctl.TankController(data, io, "A", "de")
    c.set_enabled(True)
    io.set("switch.co2", "off")
    io.set("switch.lamp", "off")
    return c, io


def tick(c, *ts):
    async def go():
        for t in ts:
            await c.tick(t)
    asyncio.run(go())


def valve(io):
    return io.get("switch.co2").state


def test_follows_light_and_light_time_changes():
    c, io = _ctl()
    tick(c, D(8, 30))
    assert valve(io) == "off"
    tick(c, D(9, 0))
    assert valve(io) == "on"
    tick(c, D(19, 0))
    assert valve(io) == "off"
    c.set_light_value("off_time", time(21))  # changed on the dashboard
    tick(c, D(19, 30))
    assert valve(io) == "on"


def test_hand_on_at_night_is_closed_again():
    c, io = _ctl()
    io.set("switch.co2", "on")
    c.note_external("switch.co2", D(23))
    tick(c, D(23, 1))
    assert valve(io) == "off"


def test_ph_limit_with_hysteresis_and_lost_sensor():
    c, io = _ctl(co2_ph_sensor="sensor.ph", co2_ph_min=6.6)
    io.set("sensor.ph", "6.9")
    tick(c, D(11))
    assert valve(io) == "on"
    io.set("sensor.ph", "6.5")
    tick(c, D(11, 5))
    assert valve(io) == "off" and "co2_ph_low" in c.snapshot.alarms
    io.set("sensor.ph", "6.7")  # above the limit, but not 0.2 above
    tick(c, D(11, 10))
    assert valve(io) == "off"
    io.set("sensor.ph", "6.85")
    tick(c, D(11, 15))
    assert valve(io) == "on"
    io.set("sensor.ph", "unavailable")
    tick(c, D(11, 16))
    assert valve(io) == "off"
    assert "co2_ph_lost" not in c.snapshot.alarms  # warning after the alarm delay
    tick(c, D(11, 32))
    assert "co2_ph_lost" in c.snapshot.alarms
    io.set("sensor.ph", "42")  # nonsense = no reading
    tick(c, D(11, 33))
    assert valve(io) == "off"


def test_without_light_module_own_times():
    c, io = _ctl(light=False, co2_on_time="09:00:00", co2_off_time="17:00:00")
    tick(c, D(8, 30))
    assert valve(io) == "on"  # 60 min before 09:00
    tick(c, D(16, 30))
    assert valve(io) == "off"


def test_missing_times_never_open_and_control_off_only_records():
    c, io = _ctl(light=False)
    tick(c, D(12))
    assert valve(io) == "off"
    c, io = _ctl()
    c.set_enabled(False)
    tick(c, D(12))
    assert valve(io) == "off" and any("switch.co2" in e["text"] for e in c.preview)


def test_setup_needs_times_without_light():
    from tests.test_flow_chain import _load_flow
    mod = _load_flow()
    f = mod.AquaterraPilotConfigFlow()
    f._data = {"name": "T", "modules": ["co2"]}
    r = asyncio.run(f.async_step_co2({"co2_valve": "switch.c"}))
    assert r["errors"] == {"base": "co2_times"}
