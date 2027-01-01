"""Logbook and reminders for feeding, water changes, additives and water values (pure Python)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any

from .const import WEEKDAYS
from .i18n import pick
from .messages import water_change_text

MAX_ENTRIES = 500  # feeding, water changes, additives, notes, self-test results
MAX_WATER_VALUES = 1000  # water value tests are kept apart: they are the long-term history of the tank
FEED_WINDOW_H = 3  # a feeding reminder is only sent within this time after its slot (not after a restart in the evening)
DEFAULT_REMINDER_TIME = time(18, 0)
EXTRA_REMINDER_TIME = time(10, 0)

MAX_TEXT = 2000  # characters of a note from the card
MAX_NAME = 200
MAX_VALUE = 100_000  # no water value is higher (conductivity of sea water: about 50,000 µS/cm)

KINDS = ("feeding", "water_change", "additive", "water_values", "filter", "uvb", "maintenance", "note")

_TEXT = {
    "feeding": ("Fütterungszeit: {foods}.", "Feeding time: {foods}.", "C'est l'heure de nourrir : {foods}.", "Voertijd: {foods}."),
    "feeding_plain": ("Fütterungszeit.", "Feeding time.", "C'est l'heure de nourrir.", "Voertijd."),
    "additive": ("{name} ist fällig ({dose}).", "{name} is due ({dose}).",
                 "{name} est à ajouter ({dose}).", "{name} is aan de beurt ({dose})."),
    "additive_plain": ("{name} ist fällig.", "{name} is due.", "{name} est à ajouter.", "{name} is aan de beurt."),
    "water_values": ("Wasserwerte messen ({values}).", "Time to test the water values ({values}).",
                     "Paramètres de l'eau à mesurer ({values}).", "Tijd om de waterwaarden te meten ({values})."),
    "filter": ("Filter »{name}« reinigen (alle {days} Tage).", "Clean the filter \"{name}\" (every {days} days).",
               "Nettoyer le filtre « {name} » (tous les {days} jours).", "Filter \"{name}\" schoonmaken (om de {days} dagen)."),
}
_TITLE = {"feeding": ("{tank}: Füttern", "{tank}: Feeding", "{tank} : nourrissage", "{tank}: voeren"),
          "water_change": ("{tank}: Wasserwechsel", "{tank}: Water change", "{tank} : changement d'eau", "{tank}: waterwissel"),
          "additive": ("{tank}: Zusatz", "{tank}: Additive", "{tank} : additif", "{tank}: toevoeging"),
          "water_values": ("{tank}: Wasserwerte", "{tank}: Water values", "{tank} : paramètres de l'eau", "{tank}: waterwaarden"),
          "filter": ("{tank}: Filter", "{tank}: Filter", "{tank} : filtre", "{tank}: filter")}
_KIND_LABEL = {"feeding": ("Gefüttert", "Fed", "Nourri", "Gevoerd"), "water_change": ("Wasserwechsel", "Water change", "Changement d'eau", "Waterwissel"),
               "additive": ("Zusatz", "Additive", "Additif", "Toevoeging"), "water_values": ("Wasserwerte", "Water values", "Paramètres de l'eau", "Waterwaarden"),
               "filter": ("Filter gereinigt", "Filter cleaned", "Filtre nettoyé", "Filter schoongemaakt"), "uvb": ("UVB-Lampe getauscht", "UVB lamp replaced", "Lampe UVB remplacée", "UVB-lamp vervangen"),
               "maintenance": ("Wartung", "Maintenance", "Maintenance", "Onderhoud"), "note": ("Notiz", "Note", "Note", "Notitie")}


def kind_label(kind: str, lang: str) -> str:
    return pick(_KIND_LABEL.get(kind, kind), lang)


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


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _trim(entries: list[dict]) -> None:
    """Drop the oldest entries beyond the limits. Water values have their own, larger limit, so many feedings
    never push the water value history out."""
    wv = [e for e in entries if e.get("kind") == "water_values"]
    other = [e for e in entries if e.get("kind") != "water_values"]
    drop = {id(e) for e in wv[:-MAX_WATER_VALUES]} | {id(e) for e in other[:-MAX_ENTRIES]}
    if drop:
        entries[:] = [e for e in entries if id(e) not in drop]


def add_entry(entries: list[dict], kind: str, now: datetime, text: str = "", name: str | None = None,
              data: dict | None = None) -> dict:
    """Append a logbook entry (newest last) and keep the list short."""
    entry: dict[str, Any] = {"id": _new_id(), "ts": now.isoformat(), "kind": kind, "text": text}
    if name:
        entry["name"] = name
    if data:
        entry["data"] = data
    entries.append(entry)
    _trim(entries)
    return entry


def ensure_ids(entries: list[dict]) -> bool:
    """Give entries from older versions an id, so they can be deleted. True if something changed."""
    changed = False
    for e in entries:
        if not e.get("id"):
            e["id"] = _new_id()
            changed = True
    return changed


def find_entry(entries: list[dict], entry_id: str) -> dict | None:
    return next((e for e in entries if e.get("id") == entry_id), None)


def delete_entry(entries: list[dict], entry_id: str) -> dict | None:
    """Remove one entry (entered by mistake). Returns the removed entry or None."""
    e = find_entry(entries, entry_id)
    if e is not None:
        entries.remove(e)
    return e


def clean_values(data: dict | None) -> dict[str, float]:
    """Keep only known water values with a possible number; empty fields are left out."""
    out: dict[str, float] = {}
    for k, v in (data or {}).items():
        if k not in VALUE_UNITS or v is None or v == "":
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            continue
        if 0 <= f <= MAX_VALUE:  # also false for "not a number"
            out[k] = f
    return out


def clean_input(kind: str, text: str, name: str | None, data: dict | None) -> tuple[str, str | None, dict | None]:
    """What somebody sends for a new logbook entry, cut down to what the logbook needs. Without limits a single entry
    could fill the disk, and data nested too deeply could not be saved, which would stop all saving for this tank."""
    return text[:MAX_TEXT], name[:MAX_NAME] if name else None, clean_values(data) if kind == "water_values" else None


def update_values(entries: list[dict], entry_id: str, data: dict) -> dict | None:
    """Correct the values of a water value entry. Time and id stay; a value left empty is removed.
    No value left = the whole entry is removed. Returns the entry (or None if it is not a water value entry)."""
    e = find_entry(entries, entry_id)
    if e is None or e.get("kind") != "water_values":
        return None
    vals = clean_values(data)
    if not vals:
        entries.remove(e)
        return e
    e["data"] = vals
    return e


def water_history(entries: list[dict]) -> list[dict]:
    """All water value tests, oldest first: [{"id", "ts", "data"}]."""
    out = [{"id": e.get("id"), "ts": e["ts"], "data": e.get("data") or {}}
           for e in entries if e.get("kind") == "water_values" and _ts(e)]
    out.sort(key=lambda x: _ts(x).timestamp())
    return out


def latest_values(entries: list[dict]) -> dict[str, tuple[float, str]]:
    """Newest value per water value key: {"gh": (8.0, "2026-12-01T18:00:00+01:00"), ...}."""
    out: dict[str, tuple[float, str]] = {}
    for e in water_history(entries):
        for k, v in (e["data"] or {}).items():
            if isinstance(v, (int, float)):
                out[k] = (float(v), e["ts"])
    return out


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
        return pick(_TITLE[kind], self.lang).format(tank=self.tank)

    def due(self, now: datetime, entries: list[dict], started: datetime) -> list[Reminder]:
        """Reminders that should be sent now. The caller remembers sent ids so each is sent once."""
        out: list[Reminder] = []
        mods = self.data.get("modules", [])
        day = now.date().isoformat()
        tr = lambda key: pick(_TEXT[key], self.lang)  # noqa: E731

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
                    text = tr("feeding").format(foods=", ".join(foods)) if foods else tr("feeding_plain")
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
                    text = (tr("additive").format(name=name, dose=dose) if dose
                            else tr("additive_plain").format(name=name))
                    out.append(Reminder(f"add:{name}:{day}", "additive", text))

        if "filters" in mods and now >= extra_at:
            for f in self.data.get("filters") or []:
                name = f.get("filter_name")
                if not name:
                    continue
                interval = float(f.get("filter_interval_days") or 28)
                last = last_entry(entries, "filter", name) or started
                if now >= last + timedelta(days=interval):
                    text = tr("filter").format(name=name, days=round(interval))
                    out.append(Reminder(f"filter:{name}:{day}", "filter", text))

        wv = self.data.get("water_values") or {}
        if "water_values" in mods and wv.get("reminder") and now >= extra_at:
            interval = float(wv.get("interval_days") or 7)
            last = last_entry(entries, "water_values") or started
            if now >= last + timedelta(days=interval):
                vals = ", ".join(v.upper() for v in wv.get("values") or [])
                out.append(Reminder(f"wv:{day}", "water_values", tr("water_values").format(values=vals)))
        return out


# Units of the water values (pH has none).
VALUE_UNITS: dict[str, str | None] = {
    "gh": "°dH", "kh": "°dH", "ph": None, "no2": "mg/L", "no3": "mg/L", "nh4": "mg/L",
    "po4": "mg/L", "fe": "mg/L", "co2": "mg/L", "conductivity": "µS/cm",
}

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
