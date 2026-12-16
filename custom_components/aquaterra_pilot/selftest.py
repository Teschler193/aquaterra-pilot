"""Setup self-test: do all entities the tank uses exist and answer? (pure Python)"""
from __future__ import annotations

from typing import Any, Callable

UNAVAILABLE = ("unavailable", "unknown", None)


def check(entity_ids: list[str], get_state: Callable[[str], Any]) -> dict[str, list[str]]:
    """Sort the entities into ok / missing (not in HA) / unavailable (exists, but does not answer)."""
    res: dict[str, list[str]] = {"ok": [], "missing": [], "unavailable": []}
    for eid in sorted(set(entity_ids)):
        st = get_state(eid)
        if st is None:
            res["missing"].append(eid)
        elif getattr(st, "state", st) in UNAVAILABLE:
            res["unavailable"].append(eid)
        else:
            res["ok"].append(eid)
    return res


def text(res: dict[str, list[str]], lang: str) -> str:
    de = (lang or "").lower().startswith("de")
    n = sum(len(v) for v in res.values())
    if not res["missing"] and not res["unavailable"]:
        return f"Selbsttest: alle {n} Entitäten gefunden und erreichbar." if de else f"Self-test: all {n} entities found and reachable."
    parts = []
    if res["missing"]:
        parts.append(("Nicht vorhanden: " if de else "Not found: ") + ", ".join(res["missing"]))
    if res["unavailable"]:
        parts.append(("Nicht erreichbar: " if de else "Not reachable: ") + ", ".join(res["unavailable"]))
    head = f"Selbsttest: {len(res['ok'])} von {n} in Ordnung. " if de else f"Self-test: {len(res['ok'])} of {n} fine. "
    return head + " ".join(parts)


def healthy(res: dict[str, list[str]]) -> bool:
    return not res["missing"] and not res["unavailable"]


def signature(res: dict[str, list[str]]) -> list[str]:
    """What makes two results the same: the entities with a problem (the order is fixed by check())."""
    return [f"missing:{e}" for e in res["missing"]] + [f"unavailable:{e}" for e in res["unavailable"]]
