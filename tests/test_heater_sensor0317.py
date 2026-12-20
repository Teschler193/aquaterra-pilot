"""0.3.17: one water sensor fails or reports nonsense, the other keeps the heater running."""
from tests._load import load
from tests.test_controller import D, make, run

wl = load("watchdog_logic")


def test_plausible_range():
    assert wl.water_temp_plausible(24.0)
    for bad in (None, 85.0, -127.0, 0.0, 50.0):
        assert not wl.water_temp_plausible(bad)


def test_one_sensor_unavailable_heater_keeps_heating_on_the_other():
    c, io = make()
    io.set("sensor.t1", "unavailable"); io.set("sensor.t2", 21.0)
    run(c, D(17), D(17, 10), D(17, 20), D(17, 40))
    assert io.states["switch.heat"].state == "on"
    assert c.snapshot.heater_state == "heating" and c.snapshot.water_temp == 21.0
    assert "heater_sensor_lost" not in c.snapshot.alarms
    assert "sensor_unavailable:sensor.t1" in c.snapshot.alarms  # warning only
    # the remaining sensor still regulates: warm enough -> off, cold again -> on
    io.set("sensor.t2", 23.5)
    run(c, D(17, 41))
    assert io.states["switch.heat"].state == "off"
    io.set("sensor.t2", 21.5)
    run(c, D(17, 42))
    assert io.states["switch.heat"].state == "on"


def test_faulty_85_degree_reading_does_not_cut_off_the_heater():
    c, io = make()
    io.set("sensor.t1", 85.0); io.set("sensor.t2", 21.0)  # DS18B20 error value
    run(c, D(17), D(17, 20))
    assert io.states["switch.heat"].state == "on"
    assert c.snapshot.heater_state == "heating" and c.snapshot.water_temp == 21.0
    assert "heater_temp_high" not in c.snapshot.alarms
    assert "sensor_implausible:sensor.t1" in c.snapshot.alarms
    assert any("Sensorfehler" in m for _, _, m in io.sent)


def test_faulty_minus_127_reading_does_not_keep_the_heater_on():
    c, io = make()
    io.set("switch.heat", "on")
    io.set("sensor.t1", -127.0); io.set("sensor.t2", 23.6)
    run(c, D(17))
    assert io.states["switch.heat"].state == "off"
    assert "heater_temp_low" not in c.snapshot.alarms


def test_all_sensors_faulty_heater_off_with_alarm_after_delay():
    c, io = make()
    io.set("switch.heat", "on")
    io.set("sensor.t1", 85.0); io.set("sensor.t2", "unavailable")
    run(c, D(17), D(17, 10))
    assert io.states["switch.heat"].state == "on"  # alarm delay not over yet
    run(c, D(17, 20))
    assert io.states["switch.heat"].state == "off"
    assert any("Wassertemperatur pr" in m for _, _, m in io.sent)


def test_slow_sensor_does_not_count_as_failed_for_the_heater():
    c, io = make()
    io.set("sensor.t1", 21.0); io.set("sensor.t2", 21.2)
    # the same values for hours (a sensor that only sends on a change): no "sensor lost", heater keeps working
    run(c, *[D(h) for h in range(9, 18)])
    assert io.states["switch.heat"].state == "on"
    assert "heater_sensor_lost" not in c.snapshot.alarms
