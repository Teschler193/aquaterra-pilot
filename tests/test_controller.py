"""Simulated days with a fake Home Assistant (states + recorded calls)."""
import asyncio
from datetime import datetime, timedelta

from tests._load import load

ctl = load("controller")
lc = load("light_control")

Obs = lc.Obs
D = lambda h, m=0, day=14: datetime(2026, 12, day, h, m)


class FakeIo:
    def __init__(self):
        self.states = {}
        self.calls = []
        self.sent = []

    def set(self, eid, state, **attrs):
        self.states[eid] = Obs(str(state), attrs)

    def get(self, eid):
        return self.states.get(eid)

    async def call(self, domain, service, data):
        self.calls.append((domain, service, data))
        eid = data["entity_id"]
        if service == "turn_on" and domain == "homeassistant" or domain == "light" and service == "turn_on":
            attrs = dict(self.states.get(eid, Obs("off")).attrs)
            if "brightness_pct" in data:
                attrs["brightness"] = round(data["brightness_pct"] * 2.55)
            self.states[eid] = Obs("on", attrs)
        elif service == "turn_off":
            self.states[eid] = Obs("off", {})

    async def notify(self, service, title, message):
        self.sent.append((service, title, message))


def run(c, *times):
    async def go():
        for t in times:
            await c.tick(t)
    asyncio.run(go())


FULL = {
    "name": "Palu",
    "modules": ["light", "pumps", "fan", "heater", "mister", "sensors"],
    "light": {"stage": "2", "entity": "light.lamp", "socket": "switch.sock", "on_time": "08:00:00", "off_time": "16:00:00", "ramp_min": 60},
    "pumps": [{"pump_name": "Pumpe", "pump_type": "water", "pump_entity": "switch.pump", "pump_power_sensor": "sensor.pump_w"}],
    "fan": {"entity": "switch.fan", "trigger_sensor": "sensor.hum", "on_above": 90, "off_below": 80},
    "heater": {"stage": "3", "entity": "switch.heat", "power_sensor": "sensor.heat_w", "min_power_w": 5,
               "temp_sensors": ["sensor.t1", "sensor.t2"], "on_below": 22, "off_above": 23, "hard_off_above": 26, "alarm_below": 19},
    "mister": {"entity": "switch.mist", "humidity_sensor": "sensor.hum", "day_start": "07:00:00", "night_start": "21:00:00",
               "day_on_below": 70, "day_off_above": 85, "night_on_below": 80, "night_off_above": 95, "max_runtime_min": 10, "min_pause_min": 10},
    "sensors": {"water_temp_sensors": ["sensor.t1", "sensor.t2"]},
    "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15},
}


def make(enabled=True, data=None):
    io = FakeIo()
    for k, v in {"light.lamp": "off", "switch.sock": "off", "switch.pump": "on", "switch.fan": "off", "switch.heat": "off",
                 "switch.mist": "off", "sensor.hum": 80, "sensor.t1": 22.5, "sensor.t2": 22.6, "sensor.heat_w": 0, "sensor.pump_w": 5}.items():
        io.set(k, v)
    c = ctl.TankController(data or FULL, io, "Palu", "de")
    c.set_enabled(enabled)
    return c, io


def test_disabled_never_switches_but_still_reports():
    c, io = make(enabled=False)
    io.set("sensor.t1", 18.0); io.set("sensor.t2", 18.1)
    run(c, D(9), D(9, 1))
    assert io.calls == []
    assert c.snapshot.light_phase == "sunrise" or c.snapshot.light_phase == "day"
    assert "heater_temp_low" in c.snapshot.alarms and io.sent  # warning still goes out


def test_morning_sequence_socket_then_lamp_ramp_and_evening_off():
    c, io = make()
    run(c, D(8, 10))
    assert io.calls[0] == ("homeassistant", "turn_on", {"entity_id": "switch.sock"})
    io.set("switch.sock", "on")
    run(c, D(8, 11))
    assert io.calls[-1][0] == "light" and io.calls[-1][2]["brightness_pct"] in range(15, 20)
    run(c, D(12))
    assert io.states["light.lamp"].attrs["brightness"] == 255
    run(c, D(16, 1))
    assert io.calls[-1] == ("homeassistant", "turn_off", {"entity_id": "light.lamp"})
    run(c, D(16, 2))
    assert io.calls[-1] == ("homeassistant", "turn_off", {"entity_id": "light.lamp"})  # the socket stays on
    assert io.states["switch.sock"].is_on


def test_manual_switch_pauses_light_until_next_phase():
    c, io = make()
    io.set("switch.sock", "on"); io.set("light.lamp", "on", brightness=255)
    run(c, D(12))
    c.note_external("light.lamp", D(12, 5))
    io.set("light.lamp", "off")
    n = len(io.calls)
    run(c, D(13))
    assert len(io.calls) == n
    run(c, D(15, 30))  # sunset begins: control takes over again
    assert len(io.calls) > n


def test_heater_cycle_and_hard_cutoff():
    c, io = make()
    io.set("sensor.t1", 21.0); io.set("sensor.t2", 21.0)
    run(c, D(17))
    assert ("homeassistant", "turn_on", {"entity_id": "switch.heat"}) in io.calls
    io.set("sensor.t1", 26.5); io.set("sensor.t2", 26.4)
    c.note_external("switch.heat", D(17, 5))  # even with a hand override the cut-off wins
    run(c, D(17, 6))
    assert io.states["switch.heat"].state == "off"
    assert c.snapshot.heater_state == "cutoff" and "heater_temp_high" in c.snapshot.alarms
    assert any("hart abgeschaltet" in m for _, _, m in io.sent)


def test_heater_failsafe_when_sensors_vanish():
    c, io = make()
    io.set("switch.heat", "on")
    io.set("sensor.t1", "unavailable"); io.set("sensor.t2", "unavailable")
    run(c, D(17), D(17, 10))
    assert io.states["switch.heat"].state == "on"  # delay not over yet
    run(c, D(17, 20))
    assert io.states["switch.heat"].state == "off"
    assert any("Sicherheitsgr" in m for _, _, m in io.sent)


def test_pump_watchdog_restarts_once_then_alarms():
    c, io = make()
    io.set("sensor.pump_w", 0.0)
    run(c, D(10), D(10, 16))
    assert [x[1] for x in io.calls[-2:]] == ["turn_off", "turn_on"]  # restart
    n = len(io.calls)
    io.set("sensor.pump_w", 0.0)
    run(c, D(10, 17), D(10, 33))
    assert len(io.calls) == n  # no second restart
    assert any("Pumpe" in m and "läuft aber nicht" in m for _, _, m in io.sent)
    io.set("sensor.pump_w", 5.0)
    run(c, D(10, 40))
    assert io.sent[-1][1] == "Palu: behoben"


def test_pump_turned_off_by_hand_comes_back_after_pause():
    c, io = make()
    io.set("switch.pump", "off")
    c.note_external("switch.pump", D(11))
    run(c, D(11, 10))
    assert io.states["switch.pump"].state == "off"
    run(c, D(11, 40))
    assert io.states["switch.pump"].state == "on"


def test_mister_runs_stops_and_flags_empty_tank():
    c, io = make()
    io.set("sensor.hum", 60)
    run(c, D(12))
    assert io.states["switch.mist"].state == "on"
    io.set("sensor.hum", 62)
    run(c, D(12, 5), D(12, 11))
    assert io.states["switch.mist"].state == "off" and "mister_runtime" in c.snapshot.alarms
    run(c, D(12, 12))  # minimum pause not over: stays off
    assert io.states["switch.mist"].state == "off"
    run(c, D(12, 25))
    assert io.states["switch.mist"].state == "on"
    io.set("sensor.hum", 90)
    run(c, D(12, 28))
    assert io.states["switch.mist"].state == "off" and "mister_runtime" not in c.snapshot.alarms


def test_fan_follows_humidity():
    c, io = make()
    io.set("sensor.hum", 92)
    run(c, D(12))
    assert io.states["switch.fan"].state == "on"
    io.set("sensor.hum", 75)
    run(c, D(12, 1), D(12, 6))  # minimum run time of 5 minutes, see test_fan_pace052
    assert io.states["switch.fan"].state == "off"


def test_sensor_difference_and_unreachable_sensor_warnings():
    c, io = make(enabled=False)
    io.set("sensor.t1", 22.0); io.set("sensor.t2", 25.0)
    run(c, D(12))
    assert "sensor_diff" in c.snapshot.alarms
    io.set("sensor.t2", "unavailable")
    run(c, D(12, 5), D(12, 25))
    assert "sensor_unavailable:sensor.t2" in c.snapshot.alarms


def test_watched_and_controlled_entities():
    c, _ = make()
    assert "sensor.t1" in c.watched_entities() and "switch.sock" in c.controlled_entities()
    assert "sensor.t1" not in c.controlled_entities()
