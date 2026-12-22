import asyncio
from datetime import datetime, timedelta
from tests._load import load

ctl = load("controller"); lc = load("light_control"); wd = load("watchdog_logic")
Obs = lc.Obs
NOW = datetime(2026, 12, 14, 12, 0)


class FakeIo:
    def __init__(self, states): self.states = states; self.calls = []; self.notes = []
    def get(self, e): return self.states.get(e)
    async def call(self, d, s, data): self.calls.append((d, s, data))
    async def notify(self, svc, t, m): self.notes.append((svc, t, m))


def run(c, now): asyncio.run(c.tick(now))


def test_stale_logic():
    assert wd.sensor_stale(200, 180) and not wd.sensor_stale(100, 180)
    assert not wd.sensor_stale(500, 0) and not wd.sensor_stale(None, 180)


def test_stale_sensor_alarm():
    data = {"modules": ["sensors"], "sensors": {"water_temp_sensors": ["sensor.w"]}, "notifications": {"stale_min": 60}}
    io = FakeIo({"sensor.w": Obs("23.0", {}, NOW - timedelta(minutes=90))})
    c = ctl.TankController(data, io); run(c, NOW)
    assert "sensor_stale:sensor.w" not in c.snapshot.alarms  # since 0.3.16 only after the alarm delay
    run(c, NOW + timedelta(minutes=15))
    assert "sensor_stale:sensor.w" in c.snapshot.alarms
    io.states["sensor.w"] = Obs("23.0", {}, NOW - timedelta(minutes=5)); run(c, NOW)
    assert not c.snapshot.alarms


def test_fan_without_trigger_still_watched():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "power_sensor": "sensor.fp"}, "notifications": {"alarm_delay_min": 5}}
    io = FakeIo({"switch.f": Obs("on"), "sensor.fp": Obs("3.0")})
    c = ctl.TankController(data, io)
    for i in range(4):  # its power was measured steadily for a few minutes
        run(c, NOW + timedelta(minutes=i))
    io.states["sensor.fp"] = Obs("0.0")
    run(c, NOW + timedelta(minutes=4)); run(c, NOW + timedelta(minutes=10))
    assert "fan_no_power" in c.snapshot.alarms
    io.states["sensor.fp"] = Obs("12.0"); run(c, NOW + timedelta(minutes=11))
    assert "fan_no_power" not in c.snapshot.alarms
