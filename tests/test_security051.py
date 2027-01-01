"""0.5.1: rights of users for the integration's own actions and commands, and limits for everything they send."""
import asyncio
import importlib.util
import json
import sys
from datetime import datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from tests._load import load
from tests.test_controller import make
from tests.test_glue import ROOT, _setup, _Vol

tr = load("tracking")
T = datetime(2026, 12, 14, 10, 0)


class Denied(Exception):
    def __init__(self, **k):
        super().__init__()


@pytest.fixture
def glue():
    _setup()
    spec = importlib.util.spec_from_file_location("aquaterra_pilot", ROOT / "aquaterra_pilot" / "__init__.py",
                                                  submodule_search_locations=[str(ROOT / "aquaterra_pilot")])
    integration = importlib.util.module_from_spec(spec)
    if not hasattr(sys.modules["voluptuous"], "In"):
        sys.modules["voluptuous"] = _Vol("voluptuous")
    sys.modules["aquaterra_pilot"] = integration
    spec.loader.exec_module(integration)
    perm = importlib.import_module("aquaterra_pilot.permissions")
    perm.Unauthorized = perm.UnknownUser = Denied
    perm.er = NS(async_get=lambda hass: NS(async_get_entity_id=lambda d, p, uid: f"switch.{uid}"))
    return integration, perm


def _user(perm, *policies, admin=False):
    return NS(is_admin=admin, permissions=NS(
        check_entity=lambda eid, policy: policy in policies, access_all_entities=lambda policy: policy in policies))


def _hass(user, calls):
    async def log(kind, text, name, data):
        calls.append((kind, text, name, data))
        return {}

    async def remove(log_id):
        calls.append(log_id)
        return {}

    async def update(log_id, data):
        calls.append(log_id)
        return {}

    async def get_user(uid):
        return user
    entry = NS(entry_id="e", domain="aquaterra_pilot", runtime_data=NS(
        async_log=log, async_log_delete=remove, async_log_update=update))
    return NS(auth=NS(async_get_user=get_user), config_entries=NS(
        async_get_entry=lambda i: entry, async_entries=lambda d: [entry]))


def _send(integration, hass, user, command, **msg):
    out = []
    conn = NS(user=user, send_result=lambda i, r=None: out.append("ok"), send_error=lambda i, code, m: out.append(code))
    res = getattr(integration, command)(hass, conn, {"id": 1, "entry_id": "e", **msg})
    if asyncio.iscoroutine(res):
        asyncio.run(res)
    return out


WRITES = [("ws_log_add", {"kind": "note", "text": "x"}), ("ws_log_delete", {"log_id": "1"}),
          ("ws_log_update", {"log_id": "1", "data": {"ph": 7}})]


@pytest.mark.parametrize("command, msg", WRITES)
def test_read_only_user_cannot_change_the_logbook(glue, command, msg):
    integration, perm = glue
    calls = []
    reader = _user(perm, perm.POLICY_READ)
    assert _send(integration, _hass(reader, calls), reader, command, **msg) == ["unauthorized"] and not calls
    normal = _user(perm, perm.POLICY_READ, perm.POLICY_CONTROL)
    assert _send(integration, _hass(normal, calls), normal, command, **msg) == ["ok"] and len(calls) == 1


@pytest.mark.parametrize("command", ["ws_overview", "ws_logbook", "ws_water_history"])
def test_user_without_any_right_sees_nothing(glue, command):
    integration, perm = glue
    nobody = _user(perm)
    assert _send(integration, _hass(nobody, []), nobody, command) == ["unauthorized"]


def test_actions_need_the_right_to_control(glue):
    _, perm = glue

    def check(user, user_id="u"):
        asyncio.run(perm.check_call(_hass(user, []), NS(user_id=user_id), ["e"]))
    check(None, user_id=None)  # an automation has no user
    check(_user(perm, admin=True))
    check(_user(perm, perm.POLICY_CONTROL))
    for user in (_user(perm, perm.POLICY_READ), None):  # read only, deleted
        with pytest.raises(Denied):
            check(user)


def test_every_action_checks_the_user():
    """A new action must not forget it: all of them get their tanks from _tanks(), which checks."""
    src = (ROOT / "aquaterra_pilot" / "__init__.py").read_text()
    body = src[src.index("async def async_setup("):src.index("async def _register_page")]
    assert body.count("await _tanks(call)") == 5
    assert body.count("async_entries(DOMAIN)") == 1


def test_logbook_input_is_limited():
    deep = {}
    for _ in range(400):
        deep = {"a": deep}
    text, name, data = tr.clean_input("note", "x" * 3_000_000, "n" * 5000, deep)
    assert len(text) == tr.MAX_TEXT and len(name) == tr.MAX_NAME and data is None
    _, _, data = tr.clean_input("water_values", "", None, {
        "ph": "7.2", "gh": deep, "kh": float("nan"), "no2": 1e308, "no3": -1, "fe": "<b>", "other": 5, "conductivity": 52000})
    assert data == {"ph": 7.2, "conductivity": 52000.0}
    json.dumps(data)


@pytest.mark.parametrize("asked, minutes", [(10, 10), (1e6, 120), (1e300, 120), (float("inf"), 120), (float("nan"), 120), (-5, 1)])
def test_feeding_mode_always_ends(asked, minutes):
    c, _ = make()
    c.start_feeding(T, asked)
    assert c.feeding_until == T + timedelta(minutes=minutes)
