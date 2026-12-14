from tests._load import load

sim = load("simulator")
ll = load("light_control")


def _tank():
    return {
        "modules": ["heater", "mister", "sensors", "pumps"],
        "heater": {"entity": "switch.h", "power_sensor": "sensor.hp", "temp_sensors": ["sensor.w"]},
        "mister": {"entity": "switch.m", "humidity_sensor": "sensor.hum"},
        "pumps": [{"pump_entity": "switch.p", "pump_power_sensor": "sensor.pp"}],
        "sensors": {"water_temp_sensors": ["sensor.w"], "air_temp_sensor": "sensor.air", "air_humidity_sensor": "sensor.hum"},
    }


def _env():
    store = {}
    get = lambda e: store.get(e)  # noqa: E731
    put = lambda e, s, a: store.__setitem__(e, ll.Obs(s, a))  # noqa: E731
    return store, get, put


def test_seed_copies_real_values_and_isolates_devices():
    s = sim.Simulator(_tank())
    real = {"switch.h": ll.Obs("on"), "sensor.w": ll.Obs("23.1"), "sensor.hum": ll.Obs("55")}
    store, get, put = _env()
    s.seed(lambda e: real.get(e), put)
    assert store["switch.h"].state == "on" and store["switch.m"].state == "off"
    assert float(store["sensor.w"].state) == 23.1 and float(store["sensor.hum"].state) == 55.0
    assert store["sensor.hp"].state == "0.0"


def test_heater_warms_and_cools_mister_raises_humidity_power_follows():
    s = sim.Simulator(_tank())
    store, get, put = _env()
    s.seed(lambda e: None, put)
    t0 = float(store["sensor.w"].state)
    put("switch.h", "on", {})
    for _ in range(60):
        s.step(get, put, 60)  # one simulated hour
    assert float(store["sensor.w"].state) > t0 + 0.3
    assert store["sensor.hp"].state == "150.0000"
    put("switch.h", "off", {})
    t1 = float(store["sensor.w"].state)
    for _ in range(600):
        s.step(get, put, 60)
    assert float(store["sensor.w"].state) < t1  # cools towards the room
    h0 = float(store["sensor.hum"].state)
    put("switch.m", "on", {})
    for _ in range(60):
        s.step(get, put, 60)
    assert float(store["sensor.hum"].state) > h0 and float(store["sensor.hum"].state) <= 100
