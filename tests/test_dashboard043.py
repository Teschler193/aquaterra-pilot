"""The Aquaterra page: an editable dashboard that builds itself until somebody changes it, and a fallback page."""
import asyncio
import importlib
import importlib.util
import json
import sys
import types

import pytest

from .test_glue import ROOT, _Vol, _setup


class ConfigNotFound(Exception):
    pass


class LovelaceStorage:
    """The part of Home Assistant's stored dashboard that the page builds on."""

    def __init__(self, hass, config):
        self.config, self.stored = config, None

    async def async_load(self, force):
        if self.stored is None:
            raise ConfigNotFound
        return self.stored

    async def async_json(self, force):
        return json.dumps(await self.async_load(force)).encode()


@pytest.fixture
def page():
    _setup()
    const = importlib.import_module("homeassistant.components.lovelace.const")
    const.ConfigNotFound = ConfigNotFound
    importlib.import_module("homeassistant.components.lovelace.dashboard").LovelaceStorage = LovelaceStorage
    helper = importlib.import_module("homeassistant.helpers.json")
    helper.json_bytes = lambda d: json.dumps(d).encode()
    helper.json_fragment = lambda b: b
    panels = []
    importlib.import_module("homeassistant.components.frontend").async_register_built_in_panel = (
        lambda hass, component, **kw: panels.append((component, kw)))
    return importlib.import_module("aquaterra_pilot.dashboard"), panels


@pytest.mark.parametrize("old", [False, True])
def test_editable_dashboard(page, old):
    mod, panels = page
    dashboards = {}
    # Home Assistant before 2025.2 keeps a plain dict
    data = {"dashboards": dashboards} if old else types.SimpleNamespace(dashboards=dashboards)
    mod.register_dashboard(types.SimpleNamespace(data={"lovelace": data}))
    assert panels[0][0] == "lovelace"
    assert panels[0][1]["config"] == {"mode": "storage"}  # storage mode = the pencil shows
    assert panels[0][1]["frontend_url_path"] == mod.URL_PATH
    d = dashboards[mod.URL_PATH]
    assert asyncio.run(d.async_load(False)) == mod.DEFAULT_CONFIG
    assert json.loads(asyncio.run(d.async_json(False))) == mod.DEFAULT_CONFIG
    d.stored = {"views": []}  # edited: the stored version wins
    assert asyncio.run(d.async_load(False)) == {"views": []}
    assert json.loads(asyncio.run(d.async_json(False))) == {"views": []}


def test_existing_dashboard_is_not_replaced(page):
    mod, panels = page
    mine = object()
    data = types.SimpleNamespace(dashboards={mod.URL_PATH: mine})
    with pytest.raises(ValueError):
        mod.register_dashboard(types.SimpleNamespace(data={"lovelace": data}))
    assert data.dashboards[mod.URL_PATH] is mine and not panels


def test_fallback_to_fixed_page(page, monkeypatch):
    _, panels = page
    monkeypatch.setitem(sys.modules, "voluptuous", _Vol("voluptuous"))
    init = _load_init()
    fixed = []

    async def register(hass, **kw):
        fixed.append(kw)

    importlib.import_module("homeassistant.components.panel_custom").async_register_panel = register
    asyncio.run(init._register_page(types.SimpleNamespace(data={}), "1"))  # no lovelace data at all
    assert not panels
    assert fixed[0]["frontend_url_path"] == "aquaterra-pilot"


def _load_init():
    spec = importlib.util.spec_from_file_location(
        "aquaterra_pilot", ROOT / "aquaterra_pilot" / "__init__.py",
        submodule_search_locations=[str(ROOT / "aquaterra_pilot")])
    module = importlib.util.module_from_spec(spec)
    sys.modules["aquaterra_pilot"] = module
    spec.loader.exec_module(module)
    return module
