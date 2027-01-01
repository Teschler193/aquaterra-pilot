"""0.3.6: delete logbook entries, correct water values, water value history."""
import asyncio
import importlib
import sys
import types
from datetime import datetime, timedelta, timezone

from tests import test_glue as g
from tests._load import load

TZ = timezone.utc
T0 = datetime(2026, 12, 1, 18, 0, tzinfo=TZ)


def _tr():
    for m in [m for m in sys.modules if m.startswith("aquaterra_pilot")]:
        del sys.modules[m]
    return load("tracking")


def test_entries_get_ids_and_old_entries_are_given_one():
    tr = _tr()
    entries = [{"ts": T0.isoformat(), "kind": "feeding", "text": ""}]
    assert tr.ensure_ids(entries) is True
    assert entries[0]["id"]
    assert tr.ensure_ids(entries) is False
    e = tr.add_entry(entries, "note", T0, "x")
    assert e["id"] and e["id"] != entries[0]["id"]


def test_delete_entry_and_reminder_counts_from_the_one_before():
    tr = _tr()
    entries = []
    a = tr.add_entry(entries, "water_change", T0)
    b = tr.add_entry(entries, "water_change", T0 + timedelta(days=3))
    assert tr.last_entry(entries, "water_change") == T0 + timedelta(days=3)
    assert tr.delete_entry(entries, b["id"]) is b
    assert tr.last_entry(entries, "water_change") == T0
    assert tr.delete_entry(entries, "nope") is None
    assert entries == [a]


def test_correct_water_values():
    tr = _tr()
    entries = []
    e = tr.add_entry(entries, "water_values", T0, data={"gh": 80.0, "kh": 5.0})
    note = tr.add_entry(entries, "note", T0, "x")
    # typo 80 -> 8; an empty field removes that value
    assert tr.update_values(entries, e["id"], {"gh": "8", "kh": ""}) is e
    assert e["data"] == {"gh": 8.0} and e["ts"] == T0.isoformat()
    # only water value entries can be corrected
    assert tr.update_values(entries, note["id"], {"gh": 1}) is None
    # nothing left: the entry is removed
    tr.update_values(entries, e["id"], {"gh": None})
    assert entries == [note]


def test_clean_values_drops_junk():
    tr = _tr()
    assert tr.clean_values({"gh": "7.5", "kh": "abc", "ph": float("nan"), "no2": None, "no3": 0}) == {"gh": 7.5, "no3": 0.0}


def test_history_and_latest_values():
    tr = _tr()
    entries = []
    tr.add_entry(entries, "water_values", T0 + timedelta(days=7), data={"gh": 9.0})
    tr.add_entry(entries, "water_values", T0, data={"gh": 8.0, "kh": 5.0})  # entered later for an earlier day
    tr.add_entry(entries, "feeding", T0)
    hist = tr.water_history(entries)
    assert [h["data"] for h in hist] == [{"gh": 8.0, "kh": 5.0}, {"gh": 9.0}]
    latest = tr.latest_values(entries)
    assert latest["gh"][0] == 9.0 and latest["kh"][0] == 5.0


def test_feedings_never_push_water_values_out():
    tr = _tr()
    entries = []
    tr.add_entry(entries, "water_values", T0, data={"gh": 8.0})
    for i in range(tr.MAX_ENTRIES + 50):
        tr.add_entry(entries, "feeding", T0 + timedelta(hours=i))
    assert len([e for e in entries if e["kind"] == "feeding"]) == tr.MAX_ENTRIES
    assert tr.water_history(entries)[0]["data"] == {"gh": 8.0}
    for i in range(tr.MAX_WATER_VALUES + 5):
        tr.add_entry(entries, "water_values", T0 + timedelta(days=i), data={"gh": float(i)})
    assert len(tr.water_history(entries)) == tr.MAX_WATER_VALUES


class Reg:
    def __init__(self, ids):
        self.ids = ids

    def async_get_entity_id(self, domain, platform, unique_id):
        return self.ids.get(unique_id)


def _wv_entry():
    return types.SimpleNamespace(
        entry_id="w1", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["water_values"],
              "water_values": {"values": ["gh", "kh"], "interval_days": 7, "reminder": False},
              "notifications": {"notify_services": []}},
    )


def test_runtime_delete_and_correct_clear_the_sensor_history():
    g._setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    er = importlib.import_module("homeassistant.helpers.entity_registry")
    er.async_get = lambda hass: Reg({"w1_wv_gh": "sensor.palu_gh", "w1_wv_kh": "sensor.palu_kh"})
    hass = g.Hass()
    hass.services.has_service = lambda d, s: (d, s) == ("recorder", "purge_entities")
    rt = rt_mod.TankRuntime(hass, _wv_entry())
    # an entry from an older version, without id
    rt.store.async_load = lambda: _ret({"entries": [{"ts": "2026-12-01T18:00:00+00:00", "kind": "feeding", "text": ""}],
                                        "sent": {}, "started": "2026-12-01T00:00:00+00:00"})
    asyncio.run(rt.async_start())
    assert rt.log["entries"][0]["id"] and rt.store.saved is rt.log

    fed = rt.log["entries"][0]
    asyncio.run(rt.async_log_delete(fed["id"]))
    assert rt.log["entries"] == []
    assert not [c for c in hass.calls if c[0] == "recorder"]  # a feeding has nothing to do with the sensors

    e = asyncio.run(rt.async_log("water_values", data={"gh": 80.0, "kh": 5.0}))
    n = len(hass.sent)
    asyncio.run(rt.async_log_update(e["id"], {"gh": 8, "kh": 5}))
    assert rt.log["entries"][-1]["data"] == {"gh": 8.0, "kh": 5.0}
    assert len(hass.sent) > n  # sensors and card refresh
    purge = [c for c in hass.calls if c[:2] == ("recorder", "purge_entities")]
    assert purge and purge[-1][2] == {"entity_id": ["sensor.palu_gh", "sensor.palu_kh"], "keep_days": 0}
    asyncio.run(rt.async_log_delete(e["id"]))
    assert len([c for c in hass.calls if c[:2] == ("recorder", "purge_entities")]) == 2
    assert asyncio.run(rt.async_log_delete("missing")) is None

    # the water value sensors read the newest value from the logbook
    sensor = importlib.import_module("aquaterra_pilot.sensor")
    asyncio.run(rt.async_log("water_values", data={"gh": 7.0}))
    s = sensor.WaterValueSensor.__new__(sensor.WaterValueSensor)
    s.runtime, s._value = rt, "gh"
    assert s.native_value == 7.0 and "measured_at" in s.extra_state_attributes
    s._value = "kh"
    assert s.native_value is None and s.extra_state_attributes == {}
    assert not hasattr(sensor.WaterValueSensor, "_attr_state_class")  # no long-term statistics on purpose


def test_sensor_platform_adds_one_sensor_per_value():
    g._setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    sensor = importlib.import_module("aquaterra_pilot.sensor")
    hass = g.Hass()
    entry = _wv_entry()
    entry.runtime_data = rt_mod.TankRuntime(hass, entry)
    added = []
    asyncio.run(sensor.async_setup_entry(hass, entry, added.extend))
    wv = [e for e in added if isinstance(e, sensor.WaterValueSensor)]
    assert [e._value for e in wv] == ["gh", "kh"]
    assert wv[0]._attr_native_unit_of_measurement == "°dH"


async def _ret(v):
    return v


def test_websocket_commands():
    g._setup()
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "aquaterra_pilot", g.ROOT / "aquaterra_pilot" / "__init__.py",
        submodule_search_locations=[str(g.ROOT / "aquaterra_pilot")])
    pkg = importlib.util.module_from_spec(spec)
    real_vol = sys.modules.get("voluptuous")
    if real_vol is None or not hasattr(real_vol, "In"):
        sys.modules["voluptuous"] = g._Vol("voluptuous")
    sys.modules["aquaterra_pilot"] = pkg
    spec.loader.exec_module(pkg)
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    er = importlib.import_module("homeassistant.helpers.entity_registry")
    er.async_get = lambda hass: Reg({"w1_wv_gh": "sensor.palu_gh"})
    hass = g.Hass()
    hass.services.has_service = lambda d, s: False
    entry = _wv_entry()
    entry.domain = "aquaterra_pilot"
    entry.runtime_data = rt = rt_mod.TankRuntime(hass, entry)
    hass.config_entries = types.SimpleNamespace(async_get_entry=lambda eid: entry if eid == "w1" else None,
                                                async_entries=lambda domain: [entry])
    out = []
    conn = types.SimpleNamespace(user=types.SimpleNamespace(is_admin=True), send_result=lambda i, r: out.append(("ok", r)),
                                 send_error=lambda i, code, m: out.append(("err", code)))
    e = asyncio.run(rt.async_log("water_values", data={"gh": 80.0}))
    asyncio.run(pkg.ws_log_update(hass, conn, {"id": 1, "entry_id": "w1", "log_id": e["id"], "data": {"gh": 8}}))
    assert out[-1][0] == "ok" and rt.log["entries"][-1]["data"] == {"gh": 8.0}
    pkg.ws_water_history(hass, conn, {"id": 2, "entry_id": "w1"})
    assert out[-1][1]["tests"][0]["data"] == {"gh": 8.0} and out[-1][1]["units"]["gh"] == "°dH"
    pkg.ws_tanks(hass, conn, {"id": 3})
    assert out[-1][1][0]["entities"]["wv_gh"] == "sensor.palu_gh"
    asyncio.run(pkg.ws_log_delete(hass, conn, {"id": 4, "entry_id": "w1", "log_id": e["id"]}))
    assert out[-1][0] == "ok" and rt.log["entries"] == []
    asyncio.run(pkg.ws_log_delete(hass, conn, {"id": 5, "entry_id": "w1", "log_id": "gone"}))
    assert out[-1] == ("err", "not_found")
