"""0.3.11: filter care (reminders and logbook entries per filter)."""
import asyncio
import types
from datetime import datetime, timedelta

from tests._load import load
from tests.test_flow_chain import _load_flow

tr = load("tracking")


def tracker():
    data = {"modules": ["filters"], "filters": [{"filter_name": "Außenfilter", "filter_interval_days": 28},
                                                {"filter_name": "Bachlauf", "filter_interval_days": 14}]}
    return tr.Tracker(data, "Palu", "de")


def test_filter_reminder_after_interval_and_reset_by_logbook():
    t = tracker()
    start = datetime(2026, 12, 1, 9, 0)
    entries = []
    assert not t.due(start + timedelta(days=13, hours=2), entries, start)
    due = t.due(start + timedelta(days=14, hours=2), entries, start)
    assert [r.text for r in due] == ["Filter »Bachlauf« reinigen (alle 14 Tage)."]
    assert t.title("filter") == "Palu: Filter"
    tr.add_entry(entries, "filter", start + timedelta(days=14, hours=3), name="Bachlauf")
    assert not t.due(start + timedelta(days=15, hours=2), entries, start)
    due = t.due(start + timedelta(days=28, hours=4), entries, start)
    assert [r.id.split(":")[1] for r in due] == ["Außenfilter", "Bachlauf"]
    assert tr.kind_label("filter", "de") == "Filter gereinigt"


def test_filter_reminder_not_before_ten():
    t = tracker()
    start = datetime(2026, 12, 1, 9, 0)
    assert not t.due(datetime(2026, 12, 20, 9, 30), [], start)


def test_flow_asks_for_filters_and_summary_lists_them():
    flow_mod = _load_flow()
    f = flow_mod.AquaterraPilotConfigFlow()
    f.hass = types.SimpleNamespace(config=types.SimpleNamespace(language="de"),
                                   services=types.SimpleNamespace(async_services=lambda: {"notify": {}}))

    async def run():
        await f.async_step_user({"name": "T", "tank_type": "aquarium"})
        r = await f.async_step_modules({"modules": ["filters"]})
        assert r["step_id"] == "filters"
        r = await f.async_step_filters({"filter_name": "Außenfilter", "filter_interval_days": 28, "add_another": True})
        assert r["step_id"] == "filters"
        r = await f.async_step_filters({"filter_name": "Innenfilter", "filter_interval_days": 14, "add_another": False})
        assert r["step_id"] == "notifications"
        return await f.async_step_notifications({"notify_services": [], "alarm_delay_min": 15})

    r = asyncio.run(run())
    assert r["type"] == "menu"
    assert [x["filter_name"] for x in f._data["filters"]] == ["Außenfilter", "Innenfilter"]
    s = f._summary()
    assert "Filterpflege" in s and "Außenfilter alle 28 Tage" in s
