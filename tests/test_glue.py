"""Import and run the Home Assistant glue (runtime, entities) against a stand-in for Home Assistant.

Only catches typos, wrong names and wiring mistakes, not real Home Assistant behaviour.
"""
import asyncio
import importlib
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent / "custom_components"


class Dummy:
    def __init__(self, *a, **k):
        self.args, self.kwargs = a, k

    def __call__(self, f=None, *a, **k):
        return f


SUBMODULES = {"dt", "event", "dispatcher", "device_registry", "entity_platform", "restore_state", "entity",
              "typing", "config_validation", "websocket_api", "frontend", "http", "sensor", "binary_sensor",
              "switch", "util", "helpers", "components"}


class Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        if name in SUBMODULES:
            return importlib.import_module(f"{self.__name__}.{name}")
        cls = type(name, (Dummy,), {})
        setattr(self, name, cls)
        return cls


class Finder:
    def find_spec(self, name, path=None, target=None):
        if name == "homeassistant" or name.startswith("homeassistant."):
            from importlib.machinery import ModuleSpec
            return ModuleSpec(name, self)
        return None

    def create_module(self, spec):
        m = Stub(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        n = module.__name__
        if n == "homeassistant.core":
            module.callback = lambda f: f
            module.Context = type("Context", (), {"__init__": lambda self: setattr(self, "id", f"ctx{id(self)}")})
        if n == "homeassistant.util.dt":
            module.now = lambda: datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
            module.utcnow = lambda: datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
            module.parse_datetime = lambda s: datetime.fromisoformat(s) if s else None
        if n == "homeassistant.helpers.event":
            module.async_track_state_change_event = lambda hass, ids, cb: (lambda: None)
            module.async_track_time_interval = lambda hass, cb, iv: (lambda: None)
            module.async_call_later = lambda hass, d, cb: (lambda: None)
        if n == "homeassistant.helpers.dispatcher":
            module.async_dispatcher_send = lambda hass, sig, *a: hass.sent.append(sig)
            module.async_dispatcher_connect = lambda hass, sig, cb: (lambda: None)
        if n == "homeassistant.helpers.storage":
            class Store:
                def __init__(self, *a, **k):
                    self.saved = None

                async def async_load(self):
                    return None

                async def async_save(self, data):
                    self.saved = data

            module.Store = Store
        if n == "homeassistant.components.websocket_api":
            module.async_response = lambda f: f
            module.websocket_command = lambda schema: (lambda f: f)
            module.async_register_command = lambda *a: None
        if n == "homeassistant.const":
            module.Platform = types.SimpleNamespace(SWITCH="switch", SENSOR="sensor", BINARY_SENSOR="binary_sensor")
            module.EntityCategory = types.SimpleNamespace(CONFIG="config", DIAGNOSTIC="diagnostic")
            module.UnitOfTemperature = types.SimpleNamespace(CELSIUS="°C")
        if n == "homeassistant.components.sensor":
            module.SensorDeviceClass = types.SimpleNamespace(ENUM="enum", TEMPERATURE="temperature")
            module.SensorStateClass = types.SimpleNamespace(MEASUREMENT="measurement")
        if n == "homeassistant.components.binary_sensor":
            module.BinarySensorDeviceClass = types.SimpleNamespace(PROBLEM="problem")


def _setup():
    for m in [m for m in sys.modules if m == "homeassistant" or m.startswith("homeassistant.")]:
        del sys.modules[m]  # other tests install smaller fakes
    if not any(isinstance(f, Finder) for f in sys.meta_path):
        sys.meta_path.insert(0, Finder())
    for m in [m for m in sys.modules if m.startswith("aquaterra_pilot")]:
        del sys.modules[m]
    pkg = types.ModuleType("aquaterra_pilot")
    pkg.__path__ = [str(ROOT / "aquaterra_pilot")]
    sys.modules["aquaterra_pilot"] = pkg
    try:
        import voluptuous  # noqa: F401
    except ImportError:
        v = types.ModuleType("voluptuous")
        v.Required = lambda k, *a, **kw: k
        sys.modules["voluptuous"] = v


class State:
    def __init__(self, state, attrs=None):
        self.state, self.attributes = state, attrs or {}


class Hass:
    def __init__(self):
        self.sent, self.calls = [], []
        self.config = types.SimpleNamespace(language="de")
        self._states = {}
        self.services = types.SimpleNamespace(async_call=self._call)

        class _States:
            get = staticmethod(lambda eid: self._states.get(eid))

        self.states = _States()

    async def _call(self, domain, service, data, blocking=False, context=None):
        self.calls.append((domain, service, dict(data)))
        if domain == "notify":
            return


def test_glue_imports_and_ticks():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    for mod in ("entity", "switch", "sensor", "binary_sensor", "__init__"):
        importlib.import_module(f"aquaterra_pilot.{mod}" if mod != "__init__" else "aquaterra_pilot")

    hass = Hass()
    hass._states.update({"sensor.t": State("18.0"), "switch.h": State("off")})
    entry = types.SimpleNamespace(
        entry_id="e1", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["heater", "sensors"],
              "heater": {"stage": "3", "entity": "switch.h", "temp_sensors": ["sensor.t"], "on_below": 22, "off_above": 23, "hard_off_above": 26, "alarm_below": 19},
              "sensors": {"water_temp_sensors": ["sensor.t"]},
              "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}},
    )
    rt = rt_mod.TankRuntime(hass, entry)
    assert rt.io.dry_run  # safe default: test mode until the test switch says otherwise
    rt.io.dry_run = False
    asyncio.run(rt.async_start())
    # control is off by default: no switching, but the warning goes out
    assert not [c for c in hass.calls if c[0] != "notify"]
    assert any(c[0] == "notify" and c[1] == "phone" and "unter" in c[2]["message"] for c in hass.calls)
    # switch it on: heater is switched on
    rt.controller.set_enabled(True)
    asyncio.run(rt.tick())
    assert ("homeassistant", "turn_on", {"entity_id": "switch.h"}) in hass.calls
    # foreign switching pauses
    ev = types.SimpleNamespace(data={"entity_id": "switch.h", "old_state": State("on"), "new_state": State("off")},
                               context=types.SimpleNamespace(id="foreign"))
    hass.async_create_task = lambda coro: coro.close()
    rt._state_changed(ev)
    assert "switch.h" not in rt.controller._override_until  # right after our own command: ignored (grace)
    rt.io._last_cmd.clear()
    rt._state_changed(ev)
    assert "switch.h" in rt.controller._override_until
    assert hass.sent  # entities were told to refresh
    # card mapping still works
    ce = importlib.import_module("aquaterra_pilot.card_entities")
    assert ce.card_entities(dict(entry.data))["heater"] == "switch.h"
    # logbook entry written from the card
    e = asyncio.run(rt.async_log("feeding", "Flocken"))
    assert e["kind"] == "feeding" and rt.log["entries"][-1]["text"] == "Flocken"
    assert rt.store.saved is rt.log
    # self-test: all fine, then one entity disappears
    res = asyncio.run(rt.async_self_test())
    assert res["ok"] and "alle" in res["message"]
    hass._states.pop("sensor.t")
    res = asyncio.run(rt.async_self_test())
    assert not res["ok"] and res["missing"] == ["sensor.t"]
    assert any(c[0] == "persistent_notification" for c in hass.calls)
    assert rt.log["entries"][-1]["kind"] == "note" and "sensor.t" in rt.log["entries"][-1]["text"]


def test_test_mode_touches_nothing_real():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    hass._states.update({"sensor.t": State("18.0"), "switch.h": State("off")})
    entry = types.SimpleNamespace(
        entry_id="e2", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["heater", "sensors"],
              "heater": {"stage": "3", "entity": "switch.h", "temp_sensors": ["sensor.t"], "on_below": 22, "off_above": 23, "hard_off_above": 26, "alarm_below": 19},
              "sensors": {"water_temp_sensors": ["sensor.t"]},
              "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 0}},
    )
    rt = rt_mod.TankRuntime(hass, entry)  # test mode is the default
    asyncio.run(rt.async_start())
    rt.controller.set_enabled(True)
    asyncio.run(rt.tick())
    assert hass.calls == []  # no device, no phone
    assert rt.io.virtual["switch.h"].state == "on"  # the simulated heater was switched on
    assert any("switch.h" in x["text"] for x in rt.io.sim_log)
    # a virtual temperature above the limit: simulated heater goes off, real sensor untouched
    asyncio.run(rt.async_set_virtual("sensor.t", "27.0"))
    asyncio.run(rt.tick())
    assert rt.io.virtual["switch.h"].state == "off" and hass._states["sensor.t"].state == "18.0"
    assert hass.calls == []
    # leaving test mode forgets everything virtual
    asyncio.run(rt.async_set_test_mode(False))
    assert not rt.io.virtual and not rt.io.sim_log


def test_fast_forward_moves_clock_and_sensors():
    from datetime import timedelta
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    hass._states.update({"sensor.t": State("18.0"), "switch.h": State("off")})
    entry = types.SimpleNamespace(
        entry_id="e3", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["heater", "sensors"],
              "heater": {"stage": "3", "entity": "switch.h", "temp_sensors": ["sensor.t"], "on_below": 22, "off_above": 23, "hard_off_above": 26, "alarm_below": 19},
              "sensors": {"water_temp_sensors": ["sensor.t"]},
              "notifications": {"notify_services": [], "alarm_delay_min": 15}},
    )
    rt = rt_mod.TankRuntime(hass, entry)
    asyncio.run(rt.async_start())
    rt.controller.set_enabled(True)
    asyncio.run(rt.async_set_speed(3600))
    t0 = rt.sim_now()
    rt._real0 -= timedelta(seconds=5)  # five real seconds later = five simulated hours
    assert (rt.sim_now() - t0).total_seconds() >= 5 * 3600 - 1
    asyncio.run(rt.tick())
    assert float(rt.io.virtual["sensor.t"].state) > 18.5  # the simulated heater warmed the simulated water
    assert hass._states["sensor.t"].state == "18.0" and hass.calls == []


def _reminder_entry(eid):
    return types.SimpleNamespace(
        entry_id=eid, title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["feeding"],
              "feeding": {"feed_time_1": "08:30:00", "feed_reminder": True},
              "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}},
    )


def test_reminder_due_in_test_mode_still_reaches_phone():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    rt = rt_mod.TankRuntime(hass, _reminder_entry("e4"))  # test mode is the default; now is 09:00, feeding at 08:30
    asyncio.run(rt.async_start())
    assert hass.calls == [] and any("notify.phone" in x["text"] for x in rt.io.sim_log)
    assert rt.log["sent"] == {}  # the test run does not count for the real tank
    asyncio.run(rt.async_set_test_mode(False))
    assert [c for c in hass.calls if c[0] == "notify"]  # same day, real mode: the reminder goes out
    n = len(hass.calls)
    asyncio.run(rt.tick())
    assert len(hass.calls) == n  # and only once
    # back to test mode and out again: the real reminder is not sent a second time
    asyncio.run(rt.async_set_test_mode(True))
    asyncio.run(rt.async_set_test_mode(False))
    assert len(hass.calls) == n


def test_automatic_self_test_writes_only_changes():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    hass._states.update({"sensor.t": State("18.0"), "switch.h": State("off")})
    entry = types.SimpleNamespace(
        entry_id="e5", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["heater"],
              "heater": {"stage": "3", "entity": "switch.h", "temp_sensors": ["sensor.t"], "on_below": 22, "off_above": 23, "hard_off_above": 26, "alarm_below": 19},
              "notifications": {"notify_services": [], "alarm_delay_min": 15}},
    )
    rt = rt_mod.TankRuntime(hass, entry)
    notes = lambda: [e for e in rt.log["entries"] if e["kind"] == "note"]
    asyncio.run(rt.async_self_test(auto=True))
    assert len(notes()) == 1  # first check: written once
    for _ in range(3):  # restarts / reloads with nothing changed
        asyncio.run(rt.async_self_test(auto=True))
    assert len(notes()) == 1
    hass._states.pop("sensor.t")
    asyncio.run(rt.async_self_test(auto=True))
    assert len(notes()) == 2 and "sensor.t" in notes()[-1]["text"]
    asyncio.run(rt.async_self_test(auto=True))
    assert len(notes()) == 2
    hass._states["sensor.t"] = State("18.0")
    asyncio.run(rt.async_self_test(auto=True))
    assert len(notes()) == 3  # back to fine: written, warning removed
    assert ("persistent_notification", "dismiss", {"notification_id": "aquaterra_pilot_selftest_e5"}) in hass.calls
    asyncio.run(rt.async_self_test())  # asked for by the user: always written
    assert len(notes()) == 4
