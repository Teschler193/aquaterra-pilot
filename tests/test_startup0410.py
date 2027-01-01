"""Home Assistant starts faster than the devices answer (for example Zigbee2MQTT): the automatic self-test and the
"does not answer" warnings wait for them, real failures are still reported, and the control never waits."""
import asyncio
import importlib
import types
from datetime import datetime, timedelta, timezone

import pytest

import tests.test_glue as glue

T0 = datetime(2027, 1, 1, 15, 0, tzinfo=timezone.utc)
SENSORS = ["sensor.water", "sensor.water2"]
SWITCHES = ["switch.heater", "switch.pump"]


class Sim:
    """A tank whose Home Assistant starts; `run()` lets the time pass in ticks of 30 seconds."""

    def __init__(self, delay=15, running=False, feeder=None):
        glue._setup()
        self.rt_mod = importlib.import_module("aquaterra_pilot.runtime")
        self.t = 0
        self.started_cb = None

        def at_started(hass, cb):
            if running:
                cb(hass)
            else:
                self.started_cb = cb
            return lambda: None

        self.rt_mod.async_at_started = at_started
        self.rt_mod.time = types.SimpleNamespace(monotonic=lambda: self.t)
        dt = types.SimpleNamespace(
            now=lambda: T0 + timedelta(seconds=self.t), utcnow=lambda: T0 + timedelta(seconds=self.t),
            parse_datetime=lambda s: datetime.fromisoformat(s) if s else None)
        self.rt_mod.dt_util = dt
        self.hass = glue.Hass()
        self.hass.config.language = "en"
        for e in SENSORS + SWITCHES:
            self.hass._states[e] = glue.State("unavailable")
        data = {"name": "Tank", "tank_type": "aquarium", "modules": ["heater", "pumps", "sensors"],
                "heater": {"stage": "3", "entity": "switch.heater", "temp_sensors": ["sensor.water"], "on_below": 23.5,
                           "off_above": 24, "hard_off_above": 26, "alarm_below": 19},
                "pumps": [{"pump_name": "Filter", "pump_entity": "switch.pump", "pump_mode": "always"}],
                "sensors": {"water_temp_sensors": SENSORS},
                "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": delay}}
        if feeder:
            data["modules"].append("feeding")
            data["feeding"] = {"feed_time_1": "15:01:00", "feeder_entity": feeder}
            self.hass._states[feeder] = glue.State("unavailable")
        self.rt = self.rt_mod.TankRuntime(
            self.hass, types.SimpleNamespace(entry_id="s", title="Tank", data=data))
        self.rt.controller.set_enabled(True)
        asyncio.run(self.rt.async_start())

    def run(self, minutes):
        for _ in range(int(minutes * 2)):
            self.t += 30
            asyncio.run(self.rt.tick())

    def started(self):
        self.started_cb(self.hass)

    def answer(self, *skip, temp="23.0"):
        for e in SENSORS:
            if e not in skip:
                self.hass._states[e] = glue.State(temp)
        for e in SWITCHES:
            if e not in skip:
                self.hass._states[e] = glue.State("off")

    def calls(self, domain, service=None):
        return [c for c in self.hass.calls if c[0] == domain and service in (None, c[1])]

    def popup(self):
        return self.calls("persistent_notification", "create")

    def notes(self):
        return [e["text"] for e in self.rt.log["entries"] if e["kind"] == "note"]


def test_late_devices_cause_no_message_and_the_test_runs_once_they_answer():
    s = Sim(delay=1)  # even with a very short alarm delay
    s.run(4)
    s.started()
    s.run(6)
    assert not s.popup() and not s.calls("notify") and not s.notes()
    assert s.rt.controller.snapshot.alarms == []
    s.answer()
    s.run(0.5)
    assert s.rt.controller.starting is False
    assert len(s.notes()) == 1 and "all 4" in s.notes()[0]
    assert not s.popup() and not s.calls("notify")


def test_control_does_not_wait_for_the_startup():
    s = Sim()
    s.answer("sensor.water2")  # one sensor is still missing: the startup is not over
    s.run(0.5)
    assert s.rt.controller.starting is True
    on = [c[2]["entity_id"] for c in s.calls("homeassistant", "turn_on")]
    assert "switch.heater" in on and "switch.pump" in on


def test_a_sensor_that_stays_away_is_reported_after_the_startup():
    s = Sim()
    s.run(1)
    s.started()
    s.answer("sensor.water2")
    s.hass._states["switch.pump"] = glue.State("on")  # the pump obeys: otherwise 0.4.11 rightly reports that it stays off
    s.run(14.5)
    assert not s.popup() and not s.calls("notify")
    s.run(1)  # 15 minutes after "started": the time without an answer counted on, so there is no second wait
    assert len(s.popup()) == 1 and "sensor.water2" in s.popup()[0][2]["message"]
    assert len(s.calls("notify")) == 1 and "sensor.water2" in str(s.calls("notify")[0])
    s.run(30)
    assert len(s.popup()) == 1 and len(s.notes()) == 1  # not again and again
    s.answer()
    s.run(0.5)
    assert len(s.notes()) == 2 and "all 4" in s.notes()[1]  # solved by itself: message gone
    assert s.calls("persistent_notification", "dismiss")
    n = len(s.hass.calls)
    s.run(2)
    assert len([c for c in s.hass.calls[n:] if c[0] == "persistent_notification"]) == 0


def test_started_is_never_reported():
    s = Sim()
    s.run(29.5)
    assert not s.calls("notify")
    s.run(1)
    assert s.popup() and s.calls("notify")


def test_reload_while_home_assistant_runs_waits_two_minutes():
    s = Sim(running=True)
    s.answer("sensor.water2")
    s.run(1.5)
    assert not s.popup()
    s.run(1)
    assert len(s.popup()) == 1


def test_dangers_are_reported_during_the_startup():
    s = Sim()
    s.answer("sensor.water2", temp="27.0")
    s.hass._states["switch.heater"] = glue.State("on")
    s.run(0.5)
    assert s.rt.controller.starting is True
    assert "heater_temp_high" in s.rt.controller.snapshot.alarms and s.calls("notify")
    assert ("homeassistant", "turn_off", {"entity_id": "switch.heater"}) in s.hass.calls


def test_heater_without_any_sensor():
    s = Sim(delay=5)
    s.run(6)
    assert "heater_sensor_lost" not in s.rt.controller.snapshot.alarms  # the heater does not answer either
    s.hass._states["switch.heater"] = glue.State("on")  # now it does, but no sensor: really switched off, so say it
    s.run(0.5)
    assert ("homeassistant", "turn_off", {"entity_id": "switch.heater"}) in s.hass.calls
    assert "heater_sensor_lost" in s.rt.controller.snapshot.alarms and s.calls("notify")


def test_self_test_by_hand_during_the_startup_says_so():
    s = Sim()
    res = asyncio.run(s.rt.async_self_test())
    assert res["ok"] is False and "only just started" in res["message"]
    s.answer()
    s.run(0.5)
    assert "all 4" in s.notes()[-1] and "only just" not in s.notes()[-1]


@pytest.mark.parametrize("comes_back", [True, False])
def test_feeding_time_during_the_startup(comes_back):
    s = Sim(feeder="switch.feeder")
    s.answer()
    s.run(6)
    assert not s.calls("notify")
    if comes_back:
        s.hass._states["switch.feeder"] = glue.State("off")
        s.run(0.5)
        assert ("switch", "turn_on", {"entity_id": "switch.feeder"}) in s.hass.calls
        assert not s.calls("notify")
    else:
        s.run(10)
        assert len([c for c in s.calls("notify") if "did not trigger" in str(c)]) == 1


def test_a_button_that_was_never_pressed_is_fine():
    s = Sim(feeder="button.feed")
    s.answer()
    s.hass._states["button.feed"] = glue.State("unknown")
    s.run(0.5)
    assert s.rt.controller.starting is False and not s.popup()
