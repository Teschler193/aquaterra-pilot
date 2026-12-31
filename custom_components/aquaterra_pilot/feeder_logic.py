"""Automatic feeder: when it should feed, and what it switches (pure Python, no Home Assistant imports).

Safety rules:
- each feeding time feeds at most once (the caller remembers the slot id, also over restarts),
- only within FEEDER_WINDOW_MIN after the time: after a long outage or a restart in the evening nothing is fed late,
- not when somebody already fed by hand shortly before (logbook), and not on a day of the plan without food.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Any

from .const import CONF_FEEDER, WEEKDAYS
from .i18n import pick

FEEDER_WINDOW_MIN = 15
FED_BEFORE_H = 1  # a hand feeding up to this long before the time counts as the feeding of that time

_PRESS = {"button": ("button", "press"), "input_button": ("input_button", "press"), "script": ("script", "turn_on")}

TEXT = {
    "log": ("Futterautomat: {foods}", "Automatic feeder: {foods}",
            "Distributeur automatique : {foods}", "Voerautomaat: {foods}"),
    "log_plain": ("Futterautomat", "Automatic feeder", "Distributeur automatique", "Voerautomaat"),
    "preview": ("Futterautomat {entity} würde jetzt füttern", "Automatic feeder {entity} would feed now",
                "Le distributeur automatique {entity} nourrirait maintenant", "Voerautomaat {entity} zou nu voeren"),
    "failed": ("Der Futterautomat {entity} hat nicht ausgelöst ({why}). Bitte von Hand füttern.",
               "The automatic feeder {entity} did not trigger ({why}). Please feed by hand.",
               "Le distributeur automatique {entity} ne s'est pas déclenché ({why}). Veuillez nourrir à la main.",
               "De voerautomaat {entity} is niet geactiveerd ({why}). Voer met de hand."),
    "unavailable": ("nicht erreichbar", "not reachable", "indisponible", "niet bereikbaar"),
    "error": ("Fehler beim Schalten", "switching failed", "erreur de commande", "schakelen mislukt"),
}


def text(key: str, lang: str, **kw: Any) -> str:
    return pick(TEXT[key], lang).format(**kw)


def _time(value: Any) -> time | None:
    try:
        h, m, *_ = str(value).split(":")
        return time(int(h), int(m))
    except (ValueError, TypeError):
        return None


def _entry_time(e: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(e["ts"])
    except (KeyError, ValueError, TypeError):
        return None


def due_slot(feeding: dict[str, Any], mods: list[str], now: datetime, entries: list[dict]) -> tuple[str, list[str]] | None:
    """The feeding time the feeder should serve now: (slot id, foods of today), or None."""
    if "feeding" not in (mods or []) or not feeding.get(CONF_FEEDER):
        return None
    plan = feeding.get("plan") or {}
    foods = list(plan.get(WEEKDAYS[now.weekday()]) or []) if plan else []
    if plan and not foods:
        return None  # a day of the plan without food (for example a fasting day)
    fed = [t for e in entries if e.get("kind") == "feeding" and (t := _entry_time(e))]
    for n in (1, 2, 3):
        t = _time(feeding.get(f"feed_time_{n}"))
        if t is None:
            continue
        slot = datetime.combine(now.date(), t, tzinfo=now.tzinfo)
        if not slot <= now < slot + timedelta(minutes=FEEDER_WINDOW_MIN):
            continue
        if any(slot - timedelta(hours=FED_BEFORE_H) <= f <= now for f in fed):
            continue
        return f"feeder:{now.date().isoformat()}:{n}", foods
    return None


def trigger_calls(entity_id: str) -> tuple[tuple[str, str], tuple[str, str] | None]:
    """Service that triggers the feeder, and the one that ends a pulse (switches only)."""
    domain = entity_id.split(".", 1)[0]
    if domain in _PRESS:
        return _PRESS[domain], None
    return (domain, "turn_on"), (domain, "turn_off")
