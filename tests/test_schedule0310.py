"""0.3.10: all on and off times in one form (options menu "Schedule")."""
import asyncio
import types

from tests.test_flow_chain import _load_flow


def entry_data():
    return {
        "name": "T", "tank_type": "paludarium",
        "modules": ["light", "pumps", "mister", "feeding", "water_changes"],
        "light": {"stage": "3", "entity": "light.l", "on_time": "08:00:00", "off_time": "16:00:00", "ramp_min": 60},
        "pumps": [
            {"pump_name": "Bach", "pump_mode": "always", "pump_entity": "switch.a"},
            {"pump_name": "Sprudler", "pump_mode": "interval", "pump_entity": "switch.b", "on_min": 15, "off_min": 45},
        ],
        "mister": {"entity": "switch.m", "day_start": "07:00:00", "night_start": "21:00:00"},
        "feeding": {"feed_time_1": "09:00:00", "feed_time_2": "17:00:00", "feed_reminder": True},
        "water_changes": {"interval_days": 7, "percent": 30, "reminder": True, "reminder_time": "18:00:00"},
        "notifications": {},
    }


def make():
    flow_mod = _load_flow()
    saved = {}
    f = flow_mod.AquaterraPilotOptionsFlow()
    f.config_entry = types.SimpleNamespace(data=entry_data())
    f.hass = types.SimpleNamespace(
        config=types.SimpleNamespace(language="de"),
        config_entries=types.SimpleNamespace(async_update_entry=lambda e, data: saved.update(data)),
    )
    return f, saved


def test_menu_offers_schedule_and_form_lists_all_times():
    f, _ = make()
    r = asyncio.run(f.async_step_init())
    assert "schedule" in r["menu_options"]
    r = asyncio.run(f.async_step_schedule())
    sch = getattr(r["data_schema"], "schema", r["data_schema"])
    keys = [str(getattr(k, "schema", k)) for k in (sch.keys() if isinstance(sch, dict) else sch)]
    assert keys == ["light_on", "light_off", "light_ramp", "mister_day", "mister_night", "pump1_on", "pump1_off",
                    "feed_1", "feed_2", "feed_3", "water_change"]
    assert "Sprudler" in r["description_placeholders"]["pumps"]


def test_schedule_saves_into_the_modules():
    f, saved = make()

    async def run():
        await f.async_step_init()
        r = await f.async_step_schedule({
            "light_on": "09:30:00", "light_off": "21:00:00", "light_ramp": 45, "mister_day": "08:00:00",
            "mister_night": "22:00:00", "pump1_on": 10, "pump1_off": 50, "feed_1": "10:00:00",
            "water_change": "19:00:00",
        })
        assert r["type"] == "menu" and r["step_id"] == "confirm"
        return await f.async_step_confirm_create()

    asyncio.run(run())
    assert saved["light"]["on_time"] == "09:30:00" and saved["light"]["off_time"] == "21:00:00"
    assert saved["light"]["ramp_min"] == 45 and saved["light"]["entity"] == "light.l"
    assert saved["mister"]["night_start"] == "22:00:00" and saved["mister"]["entity"] == "switch.m"
    assert saved["pumps"][1]["on_min"] == 10 and saved["pumps"][1]["off_min"] == 50 and saved["pumps"][0]["pump_mode"] == "always"
    assert saved["feeding"]["feed_time_1"] == "10:00:00" and "feed_time_2" not in saved["feeding"]  # emptied
    assert saved["water_changes"]["reminder_time"] == "19:00:00"


def test_schedule_without_timed_modules_goes_back_to_menu():
    flow_mod = _load_flow()
    f = flow_mod.AquaterraPilotConfigFlow()
    f.hass = types.SimpleNamespace(config=types.SimpleNamespace(language="de"))
    f._data = {"name": "T", "modules": ["sensors"], "sensors": {}, "notifications": {}}
    r = asyncio.run(f.async_step_schedule())
    assert r["type"] == "menu"
