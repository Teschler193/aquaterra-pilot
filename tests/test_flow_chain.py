"""Run the config flow's step chain with a tiny fake Home Assistant (no HA installed needed)."""
import asyncio
import importlib
import sys
import types
from pathlib import Path

import pytest



def _install_fakes():
    try:
        import voluptuous
        if not hasattr(voluptuous, "Schema"):
            raise ImportError
    except ImportError:  # minimal stand-in, enough to build the form schemas
        vol = types.ModuleType("voluptuous")

        class _Marker:
            def __init__(self, key, default=None, **kw):
                self.schema = key

        class Schema:
            def __init__(self, schema):
                self.schema = schema

        vol.Schema, vol.Required, vol.Optional = Schema, type("Required", (_Marker,), {}), type("Optional", (_Marker,), {})
        sys.modules["voluptuous"] = vol
    ha = types.ModuleType("homeassistant")
    ce = types.ModuleType("homeassistant.config_entries")

    class ConfigFlow:
        def __init_subclass__(cls, domain=None, **kw):
            pass

        def async_show_form(self, **kw):
            return {"type": "form", **kw}

        def add_suggested_values_to_schema(self, schema, suggested):
            self.suggested_seen = dict(suggested)
            return schema

        def async_show_menu(self, **kw):
            return {"type": "menu", **kw}

        def async_create_entry(self, **kw):
            return {"type": "create_entry", **kw}

        # unique id handling, as in Home Assistant (entries come from `existing`, a list on the test flow)
        existing: list = []
        unique_id = None

        def _async_current_entries(self, include_ignore=True):
            return list(self.existing)

        async def async_set_unique_id(self, uid, raise_on_progress=True):
            self.unique_id = uid

        def _abort_if_unique_id_configured(self):
            if any(e.unique_id == self.unique_id for e in self.existing):
                raise AbortFlow("already_configured")

    class AbortFlow(Exception):
        pass

    ce.AbortFlow = AbortFlow

    class OptionsFlow(ConfigFlow):
        pass

    ce.ConfigFlow = ConfigFlow
    ce.OptionsFlow = OptionsFlow
    helpers = types.ModuleType("homeassistant.helpers")
    sel = types.ModuleType("homeassistant.helpers.selector")

    class Any_:  # noqa
        def __init__(self, *a, **k):
            pass

    for n in ("SelectSelector", "SelectSelectorConfig", "NumberSelector", "NumberSelectorConfig",
              "EntitySelector", "EntitySelectorConfig", "TimeSelector", "TextSelector", "ColorRGBSelector"):
        setattr(sel, n, type(n, (Any_,), {}))
    sel.SelectSelectorMode = types.SimpleNamespace(DROPDOWN="d", LIST="l")
    sel.NumberSelectorMode = types.SimpleNamespace(BOX="b")
    ha.config_entries, ha.helpers = ce, helpers
    helpers.selector = sel
    sys.modules.update({
        "homeassistant": ha, "homeassistant.config_entries": ce,
        "homeassistant.helpers": helpers, "homeassistant.helpers.selector": sel,
    })


def _load_flow():
    _install_fakes()
    root = Path(__file__).parent.parent / "custom_components"
    sys.path.insert(0, str(root))
    for m in [m for m in sys.modules if m.startswith("aquaterra_pilot")]:
        del sys.modules[m]
    pkg = types.ModuleType("aquaterra_pilot")
    pkg.__path__ = [str(root / "aquaterra_pilot")]
    sys.modules["aquaterra_pilot"] = pkg
    return importlib.import_module("aquaterra_pilot.config_flow")


def test_all_modules_chain_to_confirm():
    flow_mod = _load_flow()
    f = flow_mod.AquaterraPilotConfigFlow()
    f.hass = types.SimpleNamespace(config=types.SimpleNamespace(language="de"), services=types.SimpleNamespace(async_services=lambda: {"notify": {"mobile_app_x": 1}}))

    async def run():
        r = await f.async_step_user({"name": "T", "tank_type": "paludarium"})
        assert r["step_id"] == "modules"
        r = await f.async_step_modules({"modules": ["light", "pumps", "fan", "heater", "mister", "sensors", "feeding", "feeding_foods", "feeding_plan", "water_changes", "additives", "water_values"]})
        seq = [r["step_id"]]
        answers = {
            "light": {"stage": "1"},
            "light_setup": {"entity": "switch.l", "on_time": "08:00:00", "off_time": "16:00:00"},
            "pumps": {"pump_name": "P", "pump_type": "water", "pump_entity": "switch.p", "add_another": False},
            "fan": {"entity": "switch.f"},
            "heater": {"stage": "1"},
            "heater_setup": {"entity": "switch.h"},
            "mister": {"entity": "switch.m"},
            "sensors": {},
            "feeding": {"feed_time_1": "09:00:00", "feed_reminder": True},
            "feeding_foods": {"foods": ["Flocken", "Frostfutter"]},
            "feeding_plan": {"mon": ["Flocken"], "tue": ["Frostfutter"], "wed": []},
            "water_changes": {"volume_l": 120, "interval_days": 7, "percent": 30, "reminder": True, "reminder_time": "18:00:00"},
            "additives": {"additive_name": "Dünger", "additive_interval_days": 7, "add_another": True},
            "water_values": {"values": ["gh", "kh"], "test_method": "drops", "interval_days": 7, "reminder": True},
            "notifications": {"notify_services": [], "alarm_delay_min": 15},
        }
        guard = 0
        added_second = False
        while r["type"] == "form" and guard < 40:
            guard += 1
            sid = r["step_id"]
            ans = dict(answers[sid])
            if sid == "additives" and added_second:
                ans = {"additive_name": "Bakterien", "additive_interval_days": 3, "add_another": False}
            if sid == "additives":
                added_second = added_second or ans["add_another"]
            r = await getattr(f, f"async_step_{sid}")(ans)
            if r["type"] == "form":
                seq.append(r["step_id"])
        return r, seq

    r, seq = asyncio.run(run())
    assert r["type"] == "menu" and r["step_id"] == "confirm"
    assert seq == ["light", "light_setup", "pumps", "fan", "heater", "heater_setup", "mister", "sensors",
                   "feeding", "feeding_foods", "feeding_plan", "water_changes", "additives", "additives", "water_values", "notifications"]
    d = f._data
    assert [a["additive_name"] for a in d["additives"]] == ["Dünger", "Bakterien"]
    assert d["water_values"]["values"] == ["gh", "kh"] and d["feeding"]["feed_time_1"] == "09:00:00"
    plan = d["feeding"]["plan"]
    assert d["feeding"]["foods"] == ["Flocken", "Frostfutter"]
    assert plan["mon"] == ["Flocken"] and plan["tue"] == ["Frostfutter"] and plan["sun"] == []
    summary = f._summary()
    assert "Dünger" in summary and "Bakterien" in summary and "36 Liter" in summary
    done = asyncio.run(f.async_step_confirm_create())
    assert done["type"] == "create_entry" and done["title"] == "T"


def test_redo_additives_restarts_list():
    flow_mod = _load_flow()
    f = flow_mod.AquaterraPilotConfigFlow()
    f._data = {"name": "T", "modules": ["additives"], "additives": [{"additive_name": "x"}], "notifications": {}}
    r = asyncio.run(f.async_step_confirm_redo({"module": "additives"}))
    assert r["step_id"] == "additives" and f._additives == []


def test_options_flow_keeps_settings_and_saves():
    flow_mod = _load_flow()
    saved = {}
    entry = types.SimpleNamespace(
        data={"name": "T", "tank_type": "paludarium", "modules": ["fan", "mister"], "fan": {"entity": "switch.f"}, "mister": {"entity": "switch.m"}, "notifications": {}}
    )
    f = flow_mod.AquaterraPilotOptionsFlow()
    f.config_entry = entry
    f.hass = types.SimpleNamespace(
        config=types.SimpleNamespace(language="de"),
        config_entries=types.SimpleNamespace(async_update_entry=lambda e, data: saved.update(data)),
    )

    async def run():
        r = await f.async_step_init()
        assert r["type"] == "menu"
        r = await f.async_step_confirm_redo({"module": "fan"})  # change only the fan
        assert r["step_id"] == "fan"
        assert f.suggested_seen == {"entity": "switch.f"}  # the old answers are the starting values
        r = await f.async_step_fan({"entity": "switch.f2"})
        assert r["type"] == "menu"
        return await f.async_step_confirm_create()

    done = asyncio.run(run())
    assert done["type"] == "create_entry"
    assert saved["fan"]["entity"] == "switch.f2" and saved["mister"]["entity"] == "switch.m" and saved["name"] == "T"
    # switching a module off removes its settings
    f2 = flow_mod.AquaterraPilotOptionsFlow()
    f2.config_entry = entry
    f2.hass = f.hass
    asyncio.run(f2.async_step_init())
    r = asyncio.run(f2.async_step_modules({"modules": ["mister"]}))
    assert "fan" not in f2._data and r["type"] == "menu"


def test_tank_name_is_unique():
    flow_mod = _load_flow()
    f = flow_mod.AquaterraPilotConfigFlow()
    old = types.SimpleNamespace(unique_id=None, title="Paludarium", data={"name": "Paludarium"})  # set up before 0.3.2
    f.existing = [old]
    r = asyncio.run(f.async_step_user({"name": "  paludarium ", "tank_type": "paludarium"}))
    assert r["step_id"] == "user" and r["errors"] == {"name": "name_exists"}
    r = asyncio.run(f.async_step_user({"name": "   ", "tank_type": "paludarium"}))
    assert r["errors"] == {"name": "name_empty"}
    r = asyncio.run(f.async_step_user({"name": "Becken  Zwei", "tank_type": "aquarium"}))
    assert r["step_id"] == "modules" and f.unique_id == "becken zwei"
    # a second setup with the same name finished first: this one stops before saving
    f.existing.append(types.SimpleNamespace(unique_id="becken zwei", title="Becken Zwei", data={"name": "Becken Zwei"}))
    with pytest.raises(sys.modules["homeassistant.config_entries"].AbortFlow):
        asyncio.run(f.async_step_confirm_create())
