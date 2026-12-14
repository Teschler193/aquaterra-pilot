import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "card_entities", Path(__file__).parent.parent / "custom_components/aquaterra_pilot/card_entities.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
card_entities = mod.card_entities


def test_full_setup():
    data = {
        "light": {"stage": "4", "entity": "light.wled", "socket": "switch.s4"},
        "pumps": [
            {"pump_type": "air", "pump_entity": "switch.air"},
            {"pump_type": "water", "pump_entity": "switch.water"},
        ],
        "heater": {"entity": "switch.h", "temp_sensors": ["sensor.hz"]},
        "mister": {"entity": "switch.m", "humidity_sensor": "sensor.hum_m"},
        "sensors": {"water_temp_sensors": ["sensor.w1", "sensor.w2"], "air_temp_sensor": "sensor.at", "air_humidity_sensor": "sensor.ah"},
    }
    assert card_entities(data) == {
        "light": "light.wled", "light_socket": "switch.s4", "pump": "switch.water", "heater": "switch.h",
        "mister": "switch.m", "water_temp": "sensor.w1", "air_temp": "sensor.at", "humidity": "sensor.ah",
    }


def test_fallbacks_and_missing_modules():
    data = {
        "pumps": [{"pump_type": "air", "pump_entity": "switch.air"}],
        "heater": {"entity": "switch.h", "temp_sensors": ["sensor.hz"]},
        "mister": {"entity": "switch.m", "humidity_sensor": "sensor.hum_m"},
    }
    out = card_entities(data)
    assert out["pump"] == "switch.air"          # only an air pump: better than nothing
    assert out["water_temp"] == "sensor.hz"      # from the heater sensors
    assert out["humidity"] == "sensor.hum_m"     # from the mister
    assert "light" not in out and "air_temp" not in out


def test_empty():
    assert card_entities({}) == {}
