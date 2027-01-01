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


SUBMODULES = {"dt", "event", "dispatcher", "device_registry", "entity_registry", "entity_platform", "restore_state", "entity",
              "typing", "config_validation", "websocket_api", "frontend", "http", "sensor", "binary_sensor", "number", "time",
              "switch", "light", "util", "helpers", "components"}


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
            module.Platform = types.SimpleNamespace(SWITCH="switch", SENSOR="sensor", BINARY_SENSOR="binary_sensor", NUMBER="number", TIME="time", BUTTON="button", LIGHT="light")
            module.EntityCategory = types.SimpleNamespace(CONFIG="config", DIAGNOSTIC="diagnostic")
            module.UnitOfTemperature = types.SimpleNamespace(CELSIUS="°C")
            module.UnitOfTime = types.SimpleNamespace(HOURS="h")
        if n == "homeassistant.components.sensor":
            module.SensorDeviceClass = types.SimpleNamespace(ENUM="enum", TEMPERATURE="temperature", DURATION="duration")
            module.SensorStateClass = types.SimpleNamespace(MEASUREMENT="measurement", TOTAL_INCREASING="total_increasing")
        if n == "homeassistant.components.light":
            module.ColorMode = types.SimpleNamespace(BRIGHTNESS="brightness", RGB="rgb")
            module.ATTR_BRIGHTNESS = "brightness"
            module.ATTR_RGB_COLOR = "rgb_color"
        if n == "homeassistant.components.number":
            module.NumberMode = types.SimpleNamespace(SLIDER="slider", BOX="box")
        if n == "homeassistant.components.binary_sensor":
            module.BinarySensorDeviceClass = types.SimpleNamespace(PROBLEM="problem")


class _Vol(types.ModuleType):
    """Stand-in for voluptuous: Required, Optional, In, Schema, Coerce ... hand their first argument back."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **kw: a[0] if a else None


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
        sys.modules["voluptuous"] = _Vol("voluptuous")


class State:
    def __init__(self, state, attrs=None):
        self.state, self.attributes = state, attrs or {}


class Hass:
    def __init__(self):
        self.sent, self.calls = [], []
        self.config = types.SimpleNamespace(language="de", latitude=52.5, longitude=13.4)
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


def _heater_entry(eid, delay=15):
    return types.SimpleNamespace(
        entry_id=eid, title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["heater", "sensors"],
              "heater": {"stage": "3", "entity": "switch.h", "temp_sensors": ["sensor.t"], "on_below": 22, "off_above": 23, "hard_off_above": 26, "alarm_below": 19},
              "sensors": {"water_temp_sensors": ["sensor.t"]},
              "notifications": {"notify_services": [], "alarm_delay_min": delay}},
    )


def test_control_off_logs_what_would_be_switched():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    hass._states.update({"sensor.t": State("18.0"), "switch.h": State("off")})
    rt = rt_mod.TankRuntime(hass, _heater_entry("e2"))
    asyncio.run(rt.async_start())
    asyncio.run(rt.tick())
    asyncio.run(rt.tick())
    assert hass.calls == []  # control is off: nothing reaches the heater
    log = list(rt.controller.preview)
    assert len(log) == 1 and "turn_on switch.h" in log[0]["text"]  # written once, not on every tick
    # the old automation switched the heater on and the water gets too warm: the wish changes, that is written too
    hass._states["switch.h"] = State("on")
    hass._states["sensor.t"] = State("24.0")
    asyncio.run(rt.tick())
    assert "turn_off switch.h" in rt.controller.preview[-1]["text"]
    # control on: now the heater is really switched
    rt.controller.set_enabled(True)
    asyncio.run(rt.tick())
    assert ("homeassistant", "turn_off", {"entity_id": "switch.h"}) in hass.calls


async def _restore_only(sw, cs):
    base = sw.AquaterraEntity.async_added_to_hass

    async def nothing(self):
        return None

    sw.AquaterraEntity.async_added_to_hass = nothing
    try:
        await sw.ControlSwitch.async_added_to_hass(cs)
    finally:
        sw.AquaterraEntity.async_added_to_hass = base


def test_update_from_test_mode_starts_with_control_off():
    _setup()
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "aquaterra_pilot", ROOT / "aquaterra_pilot" / "__init__.py",
        submodule_search_locations=[str(ROOT / "aquaterra_pilot")])
    pkg = importlib.util.module_from_spec(spec)
    real_vol = sys.modules.get("voluptuous")
    if real_vol is None or not hasattr(real_vol, "In"):
        sys.modules["voluptuous"] = _Vol("voluptuous")
    sys.modules["aquaterra_pilot"] = pkg
    spec.loader.exec_module(pkg)  # the real __init__.py, against the stand-in for Home Assistant
    sw = importlib.import_module("aquaterra_pilot.switch")
    er = importlib.import_module("homeassistant.helpers.entity_registry")
    rs = importlib.import_module("homeassistant.helpers.restore_state")
    removed = []

    class Reg:
        def __init__(self, ids):
            self.ids = ids

        def async_get_entity_id(self, domain, platform, unique_id):
            return self.ids.get(unique_id)

        def async_remove(self, eid):
            removed.append(eid)

    stored = {}
    rs.async_get = lambda hass: types.SimpleNamespace(last_states=stored)
    hass = Hass()

    def control_after_update(test_state, control_state):
        er.async_get = lambda hass: Reg({"e9_test": "switch.palu_test_mode"})
        stored.clear()
        if test_state is not None:
            stored["switch.palu_test_mode"] = types.SimpleNamespace(state=State(test_state))
        rt = types.SimpleNamespace(force_control_off=False, controller=types.SimpleNamespace(enabled=None))
        rt.controller.set_enabled = lambda v: setattr(rt.controller, "enabled", v)
        rt.force_control_off = pkg._remove_test_switch(hass, types.SimpleNamespace(entry_id="e9"))
        cs = sw.ControlSwitch.__new__(sw.ControlSwitch)
        cs.runtime = rt

        async def last():
            return State(control_state)

        cs.async_get_last_state = last
        # only the switch's own restore step; the base classes belong to Home Assistant
        asyncio.run(_restore_only(sw, cs))
        return rt.controller.enabled

    assert control_after_update("on", "on") is False  # test mode was on: control must not start switching
    assert control_after_update(None, "on") is False  # unknown: safe side
    assert control_after_update("off", "on") is True  # test mode was off: control keeps its state
    assert removed == ["switch.palu_test_mode"] * 3
    # later starts: no test switch any more, control keeps its state
    er.async_get = lambda hass: Reg({})
    assert pkg._remove_test_switch(hass, types.SimpleNamespace(entry_id="e9")) is False


def _reminder_entry(eid):
    return types.SimpleNamespace(
        entry_id=eid, title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["feeding"],
              "feeding": {"feed_time_1": "08:30:00", "feed_reminder": True},
              "notifications": {"notify_services": ["notify.phone"], "alarm_delay_min": 15}},
    )


def test_reminder_goes_out_once():
    _setup()
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    rt = rt_mod.TankRuntime(hass, _reminder_entry("e4"))  # now is 09:00, feeding at 08:30
    asyncio.run(rt.async_start())
    assert [c for c in hass.calls if c[0] == "notify"]
    n = len(hass.calls)
    asyncio.run(rt.tick())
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


def test_light_values_from_entities_apply_without_restart():
    _setup()
    import importlib.util
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    tm = importlib.import_module("aquaterra_pilot.time")
    nm = importlib.import_module("aquaterra_pilot.number")
    spec = importlib.util.spec_from_file_location(
        "aquaterra_pilot", ROOT / "aquaterra_pilot" / "__init__.py",
        submodule_search_locations=[str(ROOT / "aquaterra_pilot")])
    pkg = importlib.util.module_from_spec(spec)
    real_vol = sys.modules.get("voluptuous")
    if real_vol is None or not hasattr(real_vol, "In"):
        sys.modules["voluptuous"] = _Vol("voluptuous")
    sys.modules["aquaterra_pilot"] = pkg
    spec.loader.exec_module(pkg)

    hass = Hass()
    reloads = []
    entry = types.SimpleNamespace(
        entry_id="e7", title="Palu",
        data={"name": "Palu", "tank_type": "paludarium", "modules": ["light"],
              "light": {"stage": "3", "entity": "light.l", "on_time": "08:00:00", "off_time": "16:00:00", "brightness_pct": 80},
              "notifications": {"notify_services": []}},
    )

    def update_entry(e, data):
        e.data = data
        listeners.append(data)

    listeners = []

    async def reload(entry_id):
        reloads.append(entry_id)

    hass.config_entries = types.SimpleNamespace(async_update_entry=update_entry, async_reload=reload)
    rt = rt_mod.TankRuntime(hass, entry)
    entry.runtime_data = rt
    from datetime import time as dtime
    on = tm.LightTime.__new__(tm.LightTime)
    on.runtime, on._field = rt, "on_time"
    on.async_write_ha_state = lambda: None
    asyncio.run(on.async_set_value(dtime(9, 30)))
    assert on.native_value == dtime(9, 30)
    assert entry.data["light"]["on_time"] == "09:30:00"
    br = nm.DayBrightness.__new__(nm.DayBrightness)
    br.runtime = rt
    br.async_write_ha_state = lambda: None
    asyncio.run(br.async_set_native_value(55))
    assert br.native_value == 55 and entry.data["light"]["brightness_pct"] == 55
    # the update listener sees our own change: no restart
    asyncio.run(pkg._reload_on_change(hass, entry))
    assert reloads == []
    # a change from the options dialog: restart
    entry.data = {**entry.data, "name": "Palu 2"}
    asyncio.run(pkg._reload_on_change(hass, entry))
    assert reloads == ["e7"]


def test_white_and_plant_light_entities():
    _setup()
    lm = importlib.import_module("aquaterra_pilot.light")
    calls = []
    ctl_state = {"white": 70, "plant": 50, "rgb": (255, 0, 255)}

    class Ctl:
        def has_channels(self):
            return True

        def channel_state(self):
            return dict(ctl_state)

    class Rt:
        entry = types.SimpleNamespace(entry_id="e9", title="Palu", data={"tank_type": "paludarium"})
        controller = Ctl()

        async def async_set_channels(self, white=None, plant=None, rgb=None):
            calls.append((white, plant, rgb))
            if white is not None:
                ctl_state["white"] = white
            if plant is not None:
                ctl_state["plant"] = plant

    added = []
    asyncio.run(lm.async_setup_entry(None, types.SimpleNamespace(runtime_data=Rt()), added.extend))
    white, plant = added
    assert white.is_on and white.brightness == round(0.7 * 255)
    assert plant.rgb_color == (255, 0, 255) and white.rgb_color is None
    asyncio.run(white.async_turn_off())
    assert calls[-1] == (0, None, None) and not white.is_on
    asyncio.run(white.async_turn_on())  # back to the brightness it had
    assert calls[-1] == (70, None, None)
    asyncio.run(plant.async_turn_on(brightness=255, rgb_color=(255, 0, 64)))
    assert calls[-1] == (None, 100.0, (255, 0, 64))


def test_overview_for_the_tank_page():
    _setup()
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "aquaterra_pilot", ROOT / "aquaterra_pilot" / "__init__.py",
        submodule_search_locations=[str(ROOT / "aquaterra_pilot")])
    pkg = importlib.util.module_from_spec(spec)
    real_vol = sys.modules.get("voluptuous")
    if real_vol is None or not hasattr(real_vol, "In"):
        sys.modules["voluptuous"] = _Vol("voluptuous")
    sys.modules["aquaterra_pilot"] = pkg
    spec.loader.exec_module(pkg)
    rt_mod = importlib.import_module("aquaterra_pilot.runtime")
    hass = Hass()
    entry = _reminder_entry("ov")
    rt = rt_mod.TankRuntime(hass, entry)
    asyncio.run(rt.async_start())
    asyncio.run(rt.async_log("feeding", "Flocken"))
    entry.runtime_data, entry.domain = rt, pkg.DOMAIN
    hass.config_entries = types.SimpleNamespace(async_get_entry=lambda eid: entry)
    out = {}
    conn = types.SimpleNamespace(user=types.SimpleNamespace(is_admin=True), send_result=lambda mid, data: out.update(data), send_error=lambda *a: out.update(error=a))
    pkg.ws_overview(hass, conn, {"id": 1, "entry_id": "ov"})
    assert out["entries"][0]["label"] == "Gefüttert" and out["entries"][0]["text"] == "Flocken"
    assert "Futterplan" in out["summary"] and out["control"] is False and out["warnings"] == []
