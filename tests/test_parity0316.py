"""0.3.16: comparison with existing automations, slow sensors, small fans, fixed mister and fan times."""
import asyncio
from datetime import datetime, time, timedelta

from tests._load import load

ctl = load("controller"); lc = load("light_control"); wd = load("watchdog_logic"); ft = load("fixed_times")
Obs = lc.Obs
NOW = datetime(2026, 12, 20, 12, 0)


class FakeIo:
    def __init__(self, states): self.states = states; self.calls = []; self.notes = []
    def get(self, e): return self.states.get(e)
    async def call(self, d, s, data):
        self.calls.append((d, s, data))
        eid = data.get("entity_id")
        if eid in self.states and s in ("turn_on", "turn_off"):
            self.states[eid] = Obs("on" if s == "turn_on" else "off")
    async def notify(self, svc, t, m): self.notes.append((svc, t, m))


def run(c, *nows):
    for n in nows:
        asyncio.run(c.tick(n))


# ---------------------------------------------------------------- control off: no hand pause
def test_control_off_ignores_foreign_switching():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 80, "off_below": 70}}
    io = FakeIo({"switch.f": Obs("off"), "sensor.h": Obs("90")})
    c = ctl.TankController(data, io)
    c.note_external("switch.f", NOW)  # another automation switched it
    run(c, NOW)
    assert any("switch.f" in p["text"] and "turn_on" in p["text"] for p in c.preview)
    assert not c._override_until


def test_switching_control_on_starts_clean():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f"}}
    c = ctl.TankController(data, FakeIo({"switch.f": Obs("off")}))
    c.set_enabled(True)
    c.note_external("switch.f", NOW)
    assert c._override_until
    c.set_enabled(False)
    assert not c._override_until


# ---------------------------------------------------------------- the list survives a restart
def test_preview_saved_and_restored():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 80, "off_below": 70}}
    io = FakeIo({"switch.f": Obs("off"), "sensor.h": Obs("90")})
    c = ctl.TankController(data, io)
    run(c, NOW)
    assert c.state_dirty
    saved = c.export_state()
    c2 = ctl.TankController(data, io)
    c2.import_state(saved)
    assert list(c2.preview) == list(c.preview)
    run(c2, NOW + timedelta(minutes=1))
    assert len(c2.preview) == 1  # the same wish is not written again after the restart


# ---------------------------------------------------------------- slow sensors
def test_gaps_learn_own_rhythm():
    g = wd.ReportGaps()
    start = NOW - timedelta(days=2)
    for h in range(0, 48, 3):  # reports every 3 hours
        g.observe("sensor.slow", start + timedelta(hours=h), start + timedelta(hours=h))
    for m in range(0, 48 * 60, 2):  # every 2 minutes
        g.observe("sensor.fast", start + timedelta(minutes=m), start + timedelta(minutes=m))
    assert g.limit("sensor.slow", 360, NOW) == 9 * 60
    assert g.limit("sensor.fast", 360, NOW) == wd.STALE_FLOOR_MIN
    assert g.limit("sensor.new", 360, NOW) == 360
    young = wd.ReportGaps()
    young.observe("s", NOW - timedelta(hours=2), NOW - timedelta(hours=2))
    young.observe("s", NOW, NOW)
    assert young.limit("s", 360, NOW) == 360  # watched less than a day


def test_slow_sensor_no_false_alarm_fast_sensor_found():
    data = {"modules": ["sensors"], "sensors": {"air_temp_sensor": "sensor.air", "water_temp_sensors": ["sensor.w"]},
            "notifications": {"alarm_delay_min": 15}}
    io = FakeIo({})
    c = ctl.TankController(data, io)
    start = NOW - timedelta(days=2)
    t = start
    while t < NOW:
        if (t - start).total_seconds() % (3 * 3600) == 0:
            io.states["sensor.air"] = Obs("22.0", {}, t)
        io.states["sensor.w"] = Obs("24.0", {}, t)
        run(c, t)
        t += timedelta(minutes=5)
    assert not c.snapshot.alarms
    last_air = io.states["sensor.air"].last_seen
    last_w = io.states["sensor.w"].last_seen
    # the slow sensor is quiet for 4 h: normal for it; the fast one is quiet for 31 min: not yet reported
    run(c, last_w + timedelta(minutes=31))
    assert "sensor_stale:sensor.w" not in c.snapshot.alarms  # only after the alarm delay
    run(c, last_w + timedelta(minutes=47))
    assert "sensor_stale:sensor.w" in c.snapshot.alarms
    assert "sensor_stale:sensor.air" not in c.snapshot.alarms  # quiet for hours, but that is its rhythm


# ---------------------------------------------------------------- small fans
def test_fan_too_small_to_measure_no_alarm():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "power_sensor": "sensor.fp"}, "notifications": {"alarm_delay_min": 5}}
    io = FakeIo({"switch.f": Obs("on"), "sensor.fp": Obs("0.0")})
    c = ctl.TankController(data, io)
    run(c, *[NOW + timedelta(minutes=i) for i in range(30)])
    assert "fan_no_power" not in c.snapshot.alarms


def test_fan_power_check_can_be_switched_off():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "power_sensor": "sensor.fp", "min_power_w": 0},
            "notifications": {"alarm_delay_min": 5}}
    io = FakeIo({"switch.f": Obs("on"), "sensor.fp": Obs("3.0")})
    c = ctl.TankController(data, io)
    run(c, NOW)
    io.states["sensor.fp"] = Obs("0.0")
    run(c, *[NOW + timedelta(minutes=i) for i in range(1, 20)])
    assert "fan_no_power" not in c.snapshot.alarms


# ---------------------------------------------------------------- fixed times
def test_parse_times():
    assert ft.parse_times("08:00, 12:30 16") == [time(8), time(12, 30), time(16)]
    assert ft.parse_times("") == []
    assert ft.parse_times("25:00") is None and ft.parse_times("abc") is None
    assert ft.active_slot(datetime(2026, 12, 20, 0, 3), [time(23, 58)], 10) == "2026-12-19T23:58"
    assert ft.active_slot(datetime(2026, 12, 20, 8, 10), [time(8)], 10) is None


def test_mister_fixed_times_even_when_humid():
    data = {"modules": ["mister"], "mister": {
        "entity": "switch.m", "humidity_sensor": "sensor.h", "day_on_below": 60, "day_off_above": 75,
        "night_on_below": 75, "night_off_above": 85, "max_runtime_min": 10, "min_pause_min": 10,
        "fixed_times": "12:00, 15:00", "fixed_run_min": 2}}
    io = FakeIo({"switch.m": Obs("off"), "sensor.h": Obs("92")})
    c = ctl.TankController(data, io); c.set_enabled(True)
    run(c, NOW - timedelta(minutes=1))
    assert not io.calls
    run(c, NOW)
    assert io.calls[-1] == ("homeassistant", "turn_on", {"entity_id": "switch.m"}) or io.calls[-1][1] == "turn_on"
    run(c, NOW + timedelta(minutes=1))  # humidity is high, but the fixed run goes on
    assert io.states["switch.m"].is_on
    run(c, NOW + timedelta(minutes=2))
    assert not io.states["switch.m"].is_on
    n = len(io.calls)
    run(c, NOW + timedelta(minutes=3), NOW + timedelta(minutes=30))
    assert len(io.calls) == n  # once per time
    assert "mister_runtime" not in c.snapshot.alarms


def test_mister_fixed_times_without_sensor():
    data = {"modules": ["mister"], "mister": {"entity": "switch.m", "fixed_times": "12:00", "fixed_run_min": 3}}
    io = FakeIo({"switch.m": Obs("off")})
    c = ctl.TankController(data, io); c.set_enabled(True)
    run(c, NOW, NOW + timedelta(minutes=1))
    assert io.states["switch.m"].is_on
    run(c, NOW + timedelta(minutes=3))
    assert not io.states["switch.m"].is_on


def test_fan_fixed_times_wait_for_mister():
    data = {"modules": ["fan", "mister"],
            "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 92, "off_below": 85,
                    "fixed_times": "12:00", "fixed_run_min": 15},
            "mister": {"entity": "switch.m"}}
    io = FakeIo({"switch.f": Obs("off"), "switch.m": Obs("on"), "sensor.h": Obs("80")})
    c = ctl.TankController(data, io); c.set_enabled(True)
    run(c, NOW)
    assert not io.states["switch.f"].is_on  # mister still running
    io.states["switch.m"] = Obs("off")
    run(c, NOW + timedelta(minutes=2))
    assert io.states["switch.f"].is_on
    run(c, NOW + timedelta(minutes=5))
    assert io.states["switch.f"].is_on  # below off_below, but the fixed run goes on
    run(c, NOW + timedelta(minutes=15))
    assert not io.states["switch.f"].is_on


# ---------------------------------------------------------------- water too warm
def test_water_too_warm_warning():
    data = {"modules": ["sensors"], "sensors": {"water_temp_sensors": ["sensor.w"], "water_temp_alarm_above": 26},
            "notifications": {"alarm_delay_min": 15}}
    io = FakeIo({"sensor.w": Obs("26.4", {}, NOW)})
    c = ctl.TankController(data, io)
    run(c, NOW)
    assert "water_temp_high" not in c.snapshot.alarms
    io.states["sensor.w"] = Obs("26.4", {}, NOW + timedelta(minutes=15))
    run(c, NOW + timedelta(minutes=15))
    assert "water_temp_high" in c.snapshot.alarms


def test_fan_start_spike_is_not_learned():
    """A small fan shows one short spike when it starts (5.7 W for 10 s, then 0.6 W): no alarm afterwards."""
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "power_sensor": "sensor.fp"},
            "notifications": {"alarm_delay_min": 5}}
    io = FakeIo({"switch.f": Obs("on"), "sensor.fp": Obs("5.7")})
    c = ctl.TankController(data, io)
    run(c, NOW)
    io.states["sensor.fp"] = Obs("0.6")
    run(c, *[NOW + timedelta(minutes=i) for i in range(1, 60)])
    assert "fan_no_power" not in c.snapshot.alarms
    assert c.export_state()["fan_power_learned"] is False


def test_fan_flag_from_old_version_is_not_taken_over():
    data = {"modules": ["fan"], "fan": {"entity": "switch.f", "power_sensor": "sensor.fp"},
            "notifications": {"alarm_delay_min": 5}}
    io = FakeIo({"switch.f": Obs("on"), "sensor.fp": Obs("0.6")})
    c = ctl.TankController(data, io)
    c.import_state({"fan_power_seen": True})
    run(c, *[NOW + timedelta(minutes=i) for i in range(60)])
    assert "fan_no_power" not in c.snapshot.alarms
    c.import_state({"fan_power_learned": True})
    run(c, *[NOW + timedelta(minutes=i) for i in range(60, 120)])
    assert "fan_no_power" in c.snapshot.alarms


# ---------------------------------------------------------------- fan waits after the mister
def _fan_mister(wait):
    data = {"modules": ["fan", "mister"],
            "fan": {"entity": "switch.f", "trigger_sensor": "sensor.h", "on_above": 92, "off_below": 85,
                    "pause_after_mister_min": wait, "fixed_times": "10:30", "fixed_run_min": 10},
            "mister": {"entity": "switch.m", "humidity_sensor": "sensor.h", "day_on_below": 60, "day_off_above": 75,
                       "night_on_below": 75, "night_off_above": 85, "max_runtime_min": 10, "min_pause_min": 10,
                       "fixed_times": "09:00", "fixed_run_min": 15}}
    io = FakeIo({"switch.f": Obs("off"), "switch.m": Obs("off"), "sensor.h": Obs("88")})
    c = ctl.TankController(data, io); c.set_enabled(True)
    return c, io


def _fan_calls(io):
    return [c for c in io.calls if c[2].get("entity_id") == "switch.f"]


def _sim(c, io, start, minutes, hum):
    """Runs the controller minute by minute; the switches follow the calls, humidity from hum(t)."""
    for i in range(minutes):
        t = start + timedelta(minutes=i)
        io.states["sensor.h"] = Obs(str(hum(t)))
        run(c, t)


def test_fan_sensor_rule_waits_after_mister():
    c, io = _fan_mister(90)
    start = datetime(2026, 12, 22, 8, 55)
    # the fixed misting at 09:00 drives the humidity over 92 % until well after it stopped
    _sim(c, io, start, 80, lambda t: 95 if t >= datetime(2026, 12, 22, 9, 3) else 88)
    assert [x for x in io.calls if x[2].get("entity_id") == "switch.m" and x[1] == "turn_on"]  # it did mist
    assert not [x for x in _fan_calls(io) if x[1] == "turn_on"]  # 09:00 to 10:15: the fan stayed off
    assert not io.states["switch.m"].is_on


def test_fan_sensor_rule_runs_after_the_wait():
    c, io = _fan_mister(30)
    start = datetime(2026, 12, 22, 8, 55)
    _sim(c, io, start, 60, lambda t: 95 if t >= datetime(2026, 12, 22, 9, 3) else 88)
    on = [x for x in _fan_calls(io) if x[1] == "turn_on"]
    assert on  # mister off at 09:15, plus 30 min: the fan may run from 09:45


def test_fan_without_wait_runs_right_after_the_mister():
    c, io = _fan_mister(0)
    start = datetime(2026, 12, 22, 8, 55)
    hum = lambda t: 95 if t >= datetime(2026, 12, 22, 9, 3) else 88
    _sim(c, io, start, 20, hum)
    assert not [x for x in _fan_calls(io) if x[1] == "turn_on"]  # 09:00 to 09:14: the mister runs (since 0.4.7)
    _sim(c, io, start + timedelta(minutes=20), 5, hum)
    assert [x for x in _fan_calls(io) if x[1] == "turn_on"]


def test_fan_fixed_time_not_blocked_by_wait():
    c, io = _fan_mister(240)
    start = datetime(2026, 12, 22, 8, 55)
    _sim(c, io, start, 100, lambda t: 80)
    on = [x for x in _fan_calls(io) if x[1] == "turn_on"]
    assert on  # the fixed run at 10:30 still happens
