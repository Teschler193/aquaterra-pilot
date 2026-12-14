import asyncio
from datetime import datetime, timedelta
from tests._load import load

ctl = load("controller"); lc = load("light_control"); pl = load("pump_logic")
Obs = lc.Obs
T0 = datetime(2026, 12, 14, 12, 0)


class FakeIo:
    def __init__(self, states): self.states = states; self.calls = []
    def get(self, e): return self.states.get(e)
    async def call(self, d, s, data):
        self.calls.append((s, data["entity_id"]))
        self.states[data["entity_id"]] = Obs("on" if s == "turn_on" else "off")
    async def notify(self, *a): pass


def test_interval_cycle():
    assert pl.interval_should_run(datetime(2026, 1, 1, 0, 10), 15, 45)
    assert not pl.interval_should_run(datetime(2026, 1, 1, 0, 20), 15, 45)
    assert pl.interval_should_run(datetime(2026, 1, 1, 1, 5), 15, 45)
    assert pl.interval_should_run(datetime(2026, 1, 1, 5, 5), 10, 0)  # no off time = always


def test_feeding_pauses_and_resumes():
    data = {"modules": ["pumps"], "pumps": [
        {"pump_name": "Bach", "pump_type": "water", "pump_entity": "switch.p"},
        {"pump_name": "Luft", "pump_type": "air", "pump_entity": "switch.a"}]}
    io = FakeIo({"switch.p": Obs("on"), "switch.a": Obs("on")})
    c = ctl.TankController(data, io); c.set_enabled(True)
    asyncio.run(c.tick(T0)); assert io.calls == []
    c.start_feeding(T0, 10)
    asyncio.run(c.tick(T0 + timedelta(seconds=30)))
    assert io.calls == [("turn_off", "switch.p")]  # the air pump keeps running
    assert c.snapshot.feeding
    asyncio.run(c.tick(T0 + timedelta(minutes=11)))
    assert io.calls[-1] == ("turn_on", "switch.p") and not c.snapshot.feeding


def test_interval_pump_switches():
    data = {"modules": ["pumps"], "pumps": [{"pump_name": "I", "pump_type": "other", "pump_entity": "switch.i", "pump_mode": "interval", "on_min": 15, "off_min": 45}]}
    io = FakeIo({"switch.i": Obs("on")})
    c = ctl.TankController(data, io); c.set_enabled(True)
    asyncio.run(c.tick(datetime(2026, 1, 1, 0, 20)))
    assert io.calls == [("turn_off", "switch.i")]
    asyncio.run(c.tick(datetime(2026, 1, 1, 1, 2)))
    assert io.calls[-1] == ("turn_on", "switch.i")
