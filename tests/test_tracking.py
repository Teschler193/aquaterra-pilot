from datetime import datetime, timedelta, timezone

from tests._load import load

tr = load("tracking")
TZ = timezone.utc


def _data():
    return {
        "modules": ["feeding", "water_changes", "additives", "water_values"],
        "feeding": {"feed_time_1": "09:00:00", "feed_time_2": "18:00:00", "feed_reminder": True,
                    "plan": {"mon": ["Flocken"], "tue": [], "wed": ["Frost"], "thu": [], "fri": [], "sat": [], "sun": []}},
        "water_changes": {"volume_l": 120, "percent": 30, "interval_days": 7, "reminder": True, "reminder_time": "18:00:00"},
        "additives": [{"additive_name": "Dünger", "additive_interval_days": 7, "additive_dose": "5 ml"}],
        "water_values": {"values": ["gh", "kh"], "interval_days": 7, "reminder": True},
    }


def test_feeding_reminder_from_plan_once_and_skip_when_fed():
    t = tr.Tracker(_data(), "Palu", "de")
    mon = datetime(2026, 12, 14, 9, 5, tzinfo=TZ)  # a Monday
    started = mon - timedelta(days=1)
    due = t.due(mon, [], started)
    assert [r.id for r in due if r.kind == "feeding"] == ["feed:2026-12-14:1"]
    assert "Flocken" in due[0].text
    entries = []
    tr.add_entry(entries, "feeding", mon - timedelta(minutes=3))
    assert not [r for r in t.due(mon, entries, started) if r.kind == "feeding"]
    # Tuesday has no food planned
    tue = datetime(2026, 12, 15, 9, 5, tzinfo=TZ)
    assert not [r for r in t.due(tue, [], started) if r.kind == "feeding"]
    # long after the slot: nothing
    late = datetime(2026, 12, 14, 14, 0, tzinfo=TZ)
    assert not [r for r in t.due(late, [], started) if r.kind == "feeding"]


def test_water_change_due_after_interval_with_litres_and_resets_on_log():
    t = tr.Tracker(_data(), "Palu", "de")
    started = datetime(2026, 12, 1, 12, 0, tzinfo=TZ)
    now = datetime(2026, 12, 14, 18, 30, tzinfo=TZ)
    wc = [r for r in t.due(now, [], started) if r.kind == "water_change"]
    assert wc and "36 Liter" in wc[0].text
    entries = []
    tr.add_entry(entries, "water_change", now - timedelta(days=2))
    assert not [r for r in t.due(now, entries, started) if r.kind == "water_change"]
    # before the reminder time nothing is sent
    early = datetime(2026, 12, 14, 12, 0, tzinfo=TZ)
    assert not [r for r in t.due(early, [], started) if r.kind == "water_change"]


def test_additive_and_water_values_reminders_and_log_helpers():
    t = tr.Tracker(_data(), "Palu", "en")
    started = datetime(2026, 12, 1, 12, 0, tzinfo=TZ)
    now = datetime(2026, 12, 14, 11, 0, tzinfo=TZ)
    kinds = {r.kind for r in t.due(now, [], started)}
    assert {"additive", "water_values"} <= kinds
    entries = []
    tr.add_entry(entries, "additive", now - timedelta(days=1), name="Dünger")
    tr.add_entry(entries, "water_values", now - timedelta(days=1), data={"gh": 8})
    kinds = {r.kind for r in t.due(now, entries, started)}
    assert "additive" not in kinds and "water_values" not in kinds
    assert tr.last_entry(entries, "additive", "Dünger") is not None
    for i in range(600):
        tr.add_entry(entries, "note", now, text=str(i))
    assert len(entries) == tr.MAX_ENTRIES + 1  # the water value test is kept apart from the limit for other entries
    assert tr.drops_to_dh(7) == 7.0


def test_strip_scales():
    t = load("tracking")
    assert t.strip_value("gh", 3) == 7 and t.strip_value("ph", 1) == 6.4
    assert t.strip_value("gh", 9) is None and t.strip_value("po4", 1) is None
