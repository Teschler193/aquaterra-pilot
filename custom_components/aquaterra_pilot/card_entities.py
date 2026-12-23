"""Map the setup data of one tank to the entities the dashboard card shows (pure Python)."""
from __future__ import annotations

from typing import Any


def _first(value: Any) -> str | None:
    """First entity of a single value or a list."""
    if isinstance(value, (list, tuple)):
        return next((v for v in value if v), None)
    return value or None


def card_entities(data: dict[str, Any]) -> dict[str, str]:
    """Return card keys (light, light_socket, pump, air_pump, fan, heater, mister, water_temp, air_temp, humidity)."""
    out: dict[str, str | None] = {}

    light = data.get("light") or {}
    out["light"] = light.get("entity")
    out["light_socket"] = light.get("socket")

    pumps = data.get("pumps") or []
    # water flow (pipes + filter) comes from water/filter pumps; an air pump gets its own picture
    flow = [p for p in pumps if p.get("pump_type") != "air"]
    out["pump"] = next((p.get("pump_entity") for p in flow if p.get("pump_entity")), None)
    out["air_pump"] = next(
        (p.get("pump_entity") for p in pumps if p.get("pump_type") == "air" and p.get("pump_entity")), None
    )

    out["fan"] = (data.get("fan") or {}).get("entity")

    out["heater"] = (data.get("heater") or {}).get("entity")

    mister = data.get("mister") or {}
    out["mister"] = mister.get("entity")

    sensors = data.get("sensors") or {}
    out["water_temp"] = _first(sensors.get("water_temp_sensors")) or _first(
        (data.get("heater") or {}).get("temp_sensors")
    )
    out["air_temp"] = _first(sensors.get("air_temp_sensor"))
    out["humidity"] = _first(sensors.get("air_humidity_sensor")) or _first(mister.get("humidity_sensor"))

    return {k: v for k, v in out.items() if v}


def card_devices(data: dict[str, Any]) -> list[dict[str, str]]:
    """Every device that can be switched by hand in the card's maintenance dialog, also a second or third pump."""
    out: list[dict[str, str]] = []
    for p in data.get("pumps") or []:
        if p.get("pump_entity"):
            kind = "air_pump" if p.get("pump_type") == "air" else "pump"
            out.append({"key": kind, "entity": p["pump_entity"], "name": p.get("pump_name") or ""})
    for key in ("heater", "mister", "fan", "light"):
        eid = (data.get(key) or {}).get("entity")
        if eid:
            out.append({"key": key, "entity": eid, "name": ""})
    return out
