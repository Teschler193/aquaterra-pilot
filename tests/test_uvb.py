"""#21 UVB lamp: operating hours (kept over restarts) and a replacement reminder."""
import asyncio
from datetime import datetime, timedelta

from tests._load import load
from tests.test_controller import FakeIo

ctl = load("controller")
T0 = datetime(2026, 12, 14, 8, 0)


def _ctl(limit=100, start=0, io=None):
    io = io or FakeIo()
    data = {"name": "T", "tank_type": "terrarium", "modules": ["uvb"], "notifications": {},
            "uvb": {"uvb_entity": "switch.uvb", "uvb_replace_hours": limit, "uvb_hours_start": start}}
    c = ctl.TankController(data, io, "T", "de")
    c.set_enabled(True)
    if "switch.uvb" not in io.states:
        io.set("switch.uvb", "on")
    return c, io


def run(c, times):
    async def go():
        for t in times:
            await c.tick(t)
    asyncio.run(go())


def every(minutes, hours, start=T0):
    return [start + timedelta(minutes=m) for m in range(0, int(hours * 60) + 1, minutes)]


def test_counts_only_while_on():
    c, io = _ctl()
    run(c, every(1, 2))
    assert abs(c.uvb_hours - 2) < 0.01 and c.snapshot.uvb_hours == 2.0
    io.set("switch.uvb", "off")
    run(c, every(1, 1, T0 + timedelta(hours=2, minutes=1)))
    assert abs(c.uvb_hours - 2) < 0.05


def test_gap_after_restart_adds_at_most_5_minutes():
    c, io = _ctl()
    run(c, [T0, T0 + timedelta(hours=10)])
    assert abs(c.uvb_hours - 5 / 60) < 0.001


def test_reminder_at_the_limit_and_reset():
    c, io = _ctl(limit=3, start=2.5)
    run(c, every(1, 0.4))
    assert "uvb_replace" not in c.snapshot.alarms
    run(c, every(1, 0.2, T0 + timedelta(minutes=25)))
    assert "uvb_replace" in c.snapshot.alarms
    c.reset_uvb()
    run(c, [T0 + timedelta(hours=1)])
    assert c.uvb_hours < 0.1 and "uvb_replace" not in c.snapshot.alarms


def test_hours_survive_a_restart_but_follow_a_changed_start_value():
    c, io = _ctl(start=10)
    run(c, every(1, 1))
    saved = c.export_state()
    c2, _ = _ctl(start=10, io=io)
    c2.import_state(saved)
    assert abs(c2.uvb_hours - 11) < 0.02
    c3, _ = _ctl(start=500, io=io)  # start value changed in the setup: counter jumps to it
    c3.import_state(saved)
    assert c3.uvb_hours == 500
    c.reset_uvb()
    c4, _ = _ctl(start=10, io=io)  # reset (start 0) is kept, the old start value does not come back
    c4.import_state(c.export_state())
    assert c4.uvb_hours < 0.1


def test_hidden_for_aquariums():
    const = load("const")
    assert "uvb" in const.TANK_HIDDEN_MODULES["aquarium"] and "uvb" in const.MODULES
