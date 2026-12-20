"""#24: the mister's water reservoir: empty -> warning, mister off and kept off (also at fixed times)."""
import copy
from datetime import datetime

from tests.test_controller import FULL, make, run

D = lambda h, m=0: datetime(2026, 12, 14, h, m)


def _data(**mister):
    d = copy.deepcopy(FULL)
    d["mister"].update(mister)
    return d


def test_float_switch_empty_stops_and_warns_after_a_minute():
    c, io = make(data=_data(reservoir_sensor="binary_sensor.tank", reservoir_empty_state="on"))
    io.set("sensor.hum", 50)  # dry: the mister wants to run
    io.set("binary_sensor.tank", "off")
    run(c, D(10))
    assert io.get("switch.mist").state == "on"
    io.set("binary_sensor.tank", "on")  # empty
    run(c, D(10, 0))
    assert io.get("switch.mist").state == "on"  # a wave sloshing: not yet
    run(c, D(10, 2))
    assert io.get("switch.mist").state == "off" and "mister_reservoir_empty" in c.snapshot.alarms
    run(c, D(10, 30))
    assert io.get("switch.mist").state == "off"  # stays off while empty
    io.set("binary_sensor.tank", "off")
    run(c, D(10, 31))
    assert io.get("switch.mist").state == "on" and "mister_reservoir_empty" not in c.snapshot.alarms


def test_level_sensor_and_fixed_times_and_hand():
    c, io = make(data=_data(reservoir_sensor="sensor.tank_pct", reservoir_min=10, fixed_times="12:00", fixed_run_min=5))
    io.set("sensor.hum", 95)  # humid: only the fixed time would spray
    io.set("sensor.tank_pct", 5)
    run(c, D(11, 58), D(12, 0), D(12, 1))
    assert io.get("switch.mist").state == "off" and "mister_reservoir_empty" in c.snapshot.alarms
    # switched on by hand while empty: switched off again (protects the pump)
    io.set("switch.mist", "on")
    c.note_external("switch.mist", D(12, 2))
    run(c, D(12, 3))
    assert io.get("switch.mist").state == "off"


def test_no_reading_changes_nothing():
    c, io = make(data=_data(reservoir_sensor="sensor.tank_pct", reservoir_min=10))
    io.set("sensor.hum", 50)
    io.set("sensor.tank_pct", "unavailable")
    run(c, D(10), D(10, 5))
    assert io.get("switch.mist").state == "on" and "mister_reservoir_empty" not in c.snapshot.alarms
