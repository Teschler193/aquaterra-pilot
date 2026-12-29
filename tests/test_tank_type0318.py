"""0.3.18: the tank type shapes the setup, without ever dropping something already set up."""
import asyncio
import types

from tests.test_flow_chain import _load_flow


def _flow(data=None, saved=None):
    mod = _load_flow()
    f = mod.AquaterraPilotConfigFlow()
    f.hass = types.SimpleNamespace(config=types.SimpleNamespace(language="de"))
    f._data = dict(data or {})
    f._saved = dict(saved or {})
    return mod, f


def _keys(form):
    schema = form["data_schema"]
    schema = getattr(schema, "schema", schema)  # real/stand-in Schema, or a plain dict
    return [str(getattr(k, "schema", k)) for k in schema]


def test_modules_offered_per_tank_type():
    mod, _ = _flow()
    assert "mister" not in mod.tank_modules("aquarium")
    assert "water_changes" not in mod.tank_modules("terrarium") and "water_values" not in mod.tank_modules("terrarium")
    assert mod.tank_modules("paludarium") == mod.MODULES
    assert mod.tank_modules(None) == mod.MODULES  # unknown type: everything, as before
    # already set up: always offered
    assert "mister" in mod.tank_modules("aquarium", keep=["mister"])
    assert "mister" in mod.tank_default_modules("paludarium") and "mister" not in mod.tank_default_modules("aquarium")


def test_modules_step_uses_tank_type_and_keeps_saved(monkeypatch):
    mod, f = _flow({"name": "A", "tank_type": "aquarium"})
    seen = {}
    real = mod.selector.SelectSelectorConfig

    def capture(**kw):
        seen.update(kw)
        return real(**kw)

    monkeypatch.setattr(mod.selector, "SelectSelectorConfig", capture)
    asyncio.run(f.async_step_modules())
    assert "mister" not in seen["options"]
    # options flow: an aquarium that has a mister keeps seeing it
    f2 = mod.AquaterraPilotConfigFlow()
    f2._data, f2._saved = {"name": "A", "tank_type": "aquarium"}, {"modules": ["light", "mister"]}
    seen.clear()
    asyncio.run(f2.async_step_modules())
    assert "mister" in seen["options"]


def test_sensor_fields_follow_tank_type():
    _, f = _flow({"tank_type": "aquarium"})
    keys = _keys(asyncio.run(f.async_step_sensors()))
    assert "air_humidity_sensor" not in keys and "humidity_alarm_below" not in keys
    assert "water_temp_sensors" in keys and "air_temp_sensor" in keys
    assert not [k for k in keys if k.startswith("land_")]
    _, f = _flow({"tank_type": "terrarium"})
    keys = _keys(asyncio.run(f.async_step_sensors()))
    assert "water_temp_sensors" not in keys and "water_temp_alarm_above" not in keys
    assert "air_humidity_sensor" in keys
    _, f = _flow({"tank_type": "paludarium"})
    assert len(_keys(asyncio.run(f.async_step_sensors()))) == 11  # paludarium: everything
    _, f = _flow({})  # old entry without a type: everything
    assert len(_keys(asyncio.run(f.async_step_sensors()))) == 11


def test_warm_and_cool_side_need_two_sensors():
    _, f = _flow({"tank_type": "terrarium"})
    r = asyncio.run(f.async_step_sensors({"land_warm_sensor": "sensor.a", "land_cool_sensor": "sensor.a"}))
    assert r["errors"] == {"land_cool_sensor": "same_land_sensor"} and "sensors" not in f._data


def test_sensor_field_with_value_never_hidden():
    _, f = _flow({"tank_type": "terrarium"}, saved={"sensors": {"water_temp_sensors": ["sensor.w"], "water_temp_alarm_above": 0}})
    keys = _keys(asyncio.run(f.async_step_sensors()))
    assert "water_temp_sensors" in keys  # set up before: stays
    assert "water_temp_alarm_above" not in keys  # 0 = off, nothing to lose


def test_heater_defaults_by_tank_type():
    for tank, on_below in (("terrarium", 25.0), ("paludarium", 23.5), ("aquarium", 23.5)):
        _, f = _flow({"tank_type": tank})
        f._heater = {"stage": "3"}
        form = asyncio.run(f.async_step_heater_setup())
        assert "on_below" in _keys(form)
    mod, _ = _flow()
    assert mod._HEATER_DEFAULTS["terrarium"]["on_below"] == 25.0
    assert mod._HEATER_DEFAULTS["water"]["on_below"] == 23.5  # unchanged for water tanks


def test_change_tank_type_keeps_modules():
    _, f = _flow({"name": "P", "tank_type": "paludarium", "modules": ["mister", "light"],
                  "mister": {"entity": "switch.m"}, "notifications": {}})
    r = asyncio.run(f.async_step_tank_type())
    assert r["step_id"] == "tank_type"
    r = asyncio.run(f.async_step_tank_type({"tank_type": "aquarium"}))
    assert r["type"] == "menu" and "tank_type" in r["menu_options"]
    assert f._data["tank_type"] == "aquarium"
    assert f._data["modules"] == ["mister", "light"] and f._data["mister"] == {"entity": "switch.m"}
