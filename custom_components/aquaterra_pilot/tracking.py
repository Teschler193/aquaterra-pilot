"""Logbook and reminders for feeding, water changes, additives and water values (pure Python)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any

from .const import WEEKDAYS
from .messages import water_change_text

MAX_ENTRIES = 500
FEED_WINDOW_H = 3  # a feeding reminder is only sent within this time after its slot (not after a restart in the evening)
DEFAULT_REMINDER_TIME = time(18, 0)
EXTRA_REMINDER_TIME = time(10, 0)

KINDS = ("feeding", "water_change", "additive", "water_values", "note")

_TEXT = {
    "feeding": ("Fütterungszeit: {foods}.", "Feeding time: {foods}."),
    "feeding_plain": ("Fütterungszeit.", "Feeding time."),
    "additive": ("{name} ist fällig ({dose}).", "{name} is due ({dose})."),
    "additive_plain": ("{name} ist fällig.", "{name} is due."),
    "water_values": ("Wasserwerte messen ({values}).", "Time to test the water values ({values})."),
}
_TITLE = {"feeding": ("{tank}: Füttern", "{tank}: Feeding"),
          "water_change": ("{tank}: Wasserwechsel", "{tank}: Water change"),
          "additive": ("{tank}: Zusatz", "{tank}: Additive"),
          "water_values": ("{tank}: Wasserwerte", "{tank}: Water values")}
_KIND_LABEL = {"feeding": ("Gefüttert", "Fed"), "water_change": ("Wasserwechsel", "Water change"),
               "additive": ("Zusatz", "Additive"), "water_values": ("Wasserwerte", "Water values"), "note": ("Notiz", "Note")}


def _i(lang: str) -> int:
    return 0 if (lang or "").lower().startswith("de") else 1


def kind_label(kind: str, lang: str) -> str:
    return _KIND_LABEL.get(kind, (kind, kind))[_i(lang)]


def _parse_time(value: Any, default: time) -> time:
    try:
        h, m, *_ = str(value).split(":")
        return time(int(h), int(m))
    except (ValueError, TypeError):
        return default


def _ts(entry: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(entry["ts"])
    except (KeyError, ValueError, TypeError):
        return None


def add_entry(entries: list[dict], kind: str, now: datetime, text: str = "", name: str | None = None,
              data: dict | None = None) -> dict:
    """Append a logbook entry (newest last) and keep the list short."""
    entry: dict[str, Any] = {"ts": now.isoformat(), "kind": kind, "text": text}
    if name:
        entry["name"] = name
    if data:
        entry["data"] = data
    entries.append(entry)
    del entries[:-MAX_ENTRIES]
    return entry


def last_entry(entries: list[dict], kind: str, name: str | None = None) -> datetime | None:
    best = None
    for e in entries:
        if e.get("kind") != kind or (name is not None and e.get("name") != name):
            continue
        t = _ts(e)
        if t and (best is None or t > best):
            best = t
    return best


@dataclass(frozen=True)
class Reminder:
    id: str  # unique per day, so one reminder is sent once a day
    kind: str
    text: str


class Tracker:
    def __init__(self, data: dict[str, Any], tank: str, lang: str) -> None:
        self.data = data
        self.tank = tank
        self.lang = lang

    def title(self, kind: str) -> str:
        return _TITLE[kind][_i(self.lang)].format(tank=self.tank)

    def due(self, now: datetime, entries: list[dict], started: datetime) -> list[Reminder]:
        """Reminders that should be sent now. The caller remembers sent ids so each is sent once."""
        out: list[Reminder] = []
        mods = self.data.get("modules", [])
        day = now.date().isoformat()
        L = _i(self.lang)

        feeding = self.data.get("feeding") or {}
        if "feeding" in mods and feeding.get("feed_reminder"):
            plan = feeding.get("plan") or {}
            foods = plan.get(WEEKDAYS[now.weekday()]) if plan else None
            if plan and not foods:
                pass  # a planned day without food: no reminder
            else:
                fed = [t for e in entries if e.get("kind") == "feeding" and (t := _ts(e)) and t.date() == now.date()]
                for n in (1, 2, 3):
                    raw = feeding.get(f"feed_time_{n}")
                    if not raw:
                        continue
                    slot = datetime.combine(now.date(), _parse_time(raw, time(9, 0)), tzinfo=now.tzinfo)
                    if not slot <= now < slot + timedelta(hours=FEED_WINDOW_H):
                        continue
                    if any(t >= slot - timedelta(hours=1) for t in fed):
                        continue
                    text = _TEXT["feeding"][L].format(foods=", ".join(foods)) if foods else _TEXT["feeding_plain"][L]
                    out.append(Reminder(f"feed:{day}:{n}", "feeding", text))

        wc = self.data.get("water_changes") or {}
        if "water_changes" in mods and wc.get("reminder"):
            interval = float(wc.get("interval_days") or 7)
            last = last_entry(entries, "water_change") or started
            at = datetime.combine(now.date(), _parse_time(wc.get("reminder_time"), DEFAULT_REMINDER_TIME), tzinfo=now.tzinfo)
            if now >= last + timedelta(days=interval) and now >= at:
                out.append(Reminder(f"wc:{day}", "water_change",
                                    water_change_text(float(wc.get("percent") or 30), wc.get("volume_l"), self.lang)))

        extra_at = datetime.combine(now.date(), EXTRA_REMINDER_TIME, tzinfo=now.tzinfo)
        if "additives" in mods and now >= extra_at:
            for a in self.data.get("additives") or []:
                name = a.get("additive_name")
                if not name:
                    continue
                interval = float(a.get("additive_interval_days") or 7)
                last = last_entry(entries, "additive", name) or started
                if now >= last + timedelta(days=interval):
                    dose = a.get("additive_dose")
                    text = (_TEXT["additive"][L].format(name=name, dose=dose) if dose
                            else _TEXT["additive_plain"][L].format(name=name))
                    out.append(Reminder(f"add:{name}:{day}", "additive", text))

        wv = self.data.get("water_values") or {}
        if "water_values" in mods and wv.get("reminder") and now >= extra_at:
            interval = float(wv.get("interval_days") or 7)
            last = last_entry(entries, "water_values") or started
            if now >= last + timedelta(days=interval):
                vals = ", ".join(v.upper() for v in wv.get("values") or [])
                out.append(Reminder(f"wv:{day}", "water_values", _TEXT["water_values"][L].format(values=vals)))
        return out


# GH/KH drop tests: with the usual 1 drop = 1 degree dH kits the count is the value in dH.
DROPS_TO_DH = 1.0


def drops_to_dh(drops: float) -> float:
    return round(float(drops) * DROPS_TO_DH, 1)


# Colour fields of a typical 6-in-1 test strip, lowest to highest field. Brands differ, so the card
# says "about" and the pack's own colour chart is the final word.
STRIP_SCALES: dict[str, list[float]] = {
    "gh": [0, 3, 7, 14, 21],  # degrees dH
    "kh": [0, 3, 6, 10, 15, 20],  # degrees dH
    "ph": [6.4, 6.8, 7.2, 7.6, 8.4],
    "no2": [0, 1, 5, 10, 20, 40],  # mg/l
    "no3": [0, 10, 25, 50, 100, 250],  # mg/l
}


def strip_value(kind: str, field: int) -> float | None:
    """Value for colour field number `field` (1 = lowest) of the strip scale of `kind`."""
    scale = STRIP_SCALES.get(kind)
    if not scale or not 1 <= int(field) <= len(scale):
        return None
    return scale[int(field) - 1]
