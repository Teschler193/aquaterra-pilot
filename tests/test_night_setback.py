"""#23 Night setback: heater targets and its low warning lower at night; the hard cut-off stays."""
import copy
from datetime import datetime

from tests._load import load
from tests.test_controller import FULL, make, run

ctl = load("controller")
D = lambda d, h, m=0: datetime(2026, 12, d, h, m)


def _data(**heater):
    d = copy.deepcopy(FULL)
    d["heater"].update(heater)
    return d


def test_window_and_limits():
    h = {"night_setback": 2, "setback_from": "22:00:00", "setback_to": "07:00:00"}
    f = ctl.TankController._night_setback
    assert f(h, D(14, 23)) == 2 and f(h, D(15, 3)) == 2 and f(h, D(15, 6, 59)) == 2
    assert f(h, D(15, 7)) == 0 and f(h, D(14, 12)) == 0 and f(h, D(14, 21, 59)) == 0
    assert f({"night_setback": 9}, D(14, 23)) == 5  # capped at 5 °C
    assert f({"night_setback": 0}, D(14, 23)) == 0
    assert f({}, D(14, 23)) == 0
    assert f({"night_setback": 2, "setback_from": "01:00:00", "setback_to": "05:00:00"}, D(14, 3)) == 2  # same-day window
    assert f({"night_setback": "x"}, D(14, 23)) == 0


def test_heater_stays_off_at_night_but_heats_by_day():
    c, io = make(data=_data(night_setback=2))
    io.set("sensor.t1", 21.0); io.set("sensor.t2", 21.0)  # below 22 by day, above 20 at night
    run(c, D(14, 23))
    assert io.get("switch.heat").state == "off" and c.snapshot.heater_setback == 2
    run(c, D(15, 7, 1))
    assert io.get("switch.heat").state == "on" and c.snapshot.heater_setback == 0


def test_night_heats_below_lowered_target_and_cutoff_unchanged():
    c, io = make(data=_data(night_setback=2))
    io.set("sensor.t1", 19.5); io.set("sensor.t2", 19.5)
    run(c, D(14, 23))
    assert io.get("switch.heat").state == "on"
    io.set("sensor.t1", 26.5); io.set("sensor.t2", 26.5)
    run(c, D(14, 23, 1))
    assert io.get("switch.heat").state == "off" and c.snapshot.heater_state == "cutoff"


def test_low_warning_lowered_at_night():
    c, io = make(data=_data(night_setback=2))
    io.set("sensor.t1", 18.0); io.set("sensor.t2", 18.0)  # below 19 by day, above 17 at night
    run(c, D(14, 23), D(14, 23, 30))
    assert "heater_temp_low" not in c.snapshot.alarms
    c2, io2 = make(data=_data(night_setback=0))
    io2.set("sensor.t1", 18.0); io2.set("sensor.t2", 18.0)
    run(c2, D(14, 23), D(14, 23, 30))
    assert "heater_temp_low" in c2.snapshot.alarms


def test_without_setback_nothing_changes():
    c, io = make()
    io.set("sensor.t1", 21.0); io.set("sensor.t2", 21.0)
    run(c, D(14, 23))
    assert io.get("switch.heat").state == "on" and c.snapshot.heater_setback == 0
