"""Setup self-test: do all entities the tank uses exist and answer? (pure Python)"""
from __future__ import annotations

from typing import Any, Callable

from .i18n import pick

UNAVAILABLE = ("unavailable", "unknown", None)
_BUTTONS = {"button", "input_button"}  # "unknown" only means that nobody has pressed it yet


def check(entity_ids: list[str], get_state: Callable[[str], Any]) -> dict[str, list[str]]:
    """Sort the entities into ok / missing (not in HA) / unavailable (exists, but does not answer)."""
    res: dict[str, list[str]] = {"ok": [], "missing": [], "unavailable": []}
    for eid in sorted(set(entity_ids)):
        st = get_state(eid)
        if st is None:
            res["missing"].append(eid)
        elif (value := getattr(st, "state", st)) in UNAVAILABLE and not (value == "unknown" and eid.split(".")[0] in _BUTTONS):
            res["unavailable"].append(eid)
        else:
            res["ok"].append(eid)
    return res


_ALL_FINE = (
    "Selbsttest: alle {n} Entitäten gefunden und erreichbar.",
    "Self-test: all {n} entities found and reachable.",
    "Autotest : les {n} entités ont été trouvées et sont disponibles.",
    "Zelftest: alle {n} entiteiten gevonden en bereikbaar.",
)
_HEAD = (
    "Selbsttest: {ok} von {n} in Ordnung. ",
    "Self-test: {ok} of {n} fine. ",
    "Autotest : {ok} sur {n} en ordre. ",
    "Zelftest: {ok} van {n} in orde. ",
)
_MISSING = ("Nicht vorhanden: ", "Not found: ", "Introuvable : ", "Niet gevonden: ")
_STARTING = (
    " (Home Assistant ist gerade erst gestartet, manche Geräte melden sich erst nach einigen Minuten. Die Prüfung wird automatisch wiederholt.)",
    " (Home Assistant has only just started, some devices need a few minutes to report. The check is repeated automatically.)",
    " (Home Assistant vient de démarrer, certains appareils ne répondent qu'après quelques minutes. Le test est répété automatiquement.)",
    " (Home Assistant is net gestart, sommige apparaten melden zich pas na een paar minuten. De test wordt automatisch herhaald.)",
)
_UNREACHABLE = ("Nicht erreichbar: ", "Not reachable: ", "Indisponible : ", "Niet bereikbaar: ")


def text(res: dict[str, list[str]], lang: str, starting: bool = False) -> str:
    """The result in words. `starting`: Home Assistant just started, so a device that is missing may still come."""
    n = sum(len(v) for v in res.values())
    if healthy(res):
        return pick(_ALL_FINE, lang).format(n=n)
    parts = []
    if res["missing"]:
        parts.append(pick(_MISSING, lang) + ", ".join(res["missing"]))
    if res["unavailable"]:
        parts.append(pick(_UNREACHABLE, lang) + ", ".join(res["unavailable"]))
    return pick(_HEAD, lang).format(ok=len(res["ok"]), n=n) + " ".join(parts) + (pick(_STARTING, lang) if starting else "")


def healthy(res: dict[str, list[str]]) -> bool:
    return not res["missing"] and not res["unavailable"]


def signature(res: dict[str, list[str]]) -> list[str]:
    """What makes two results the same: the entities with a problem (the order is fixed by check())."""
    return [f"missing:{e}" for e in res["missing"]] + [f"unavailable:{e}" for e in res["unavailable"]]
